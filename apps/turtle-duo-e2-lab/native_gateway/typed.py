"""Strict complete mirrors derived from the unchanged original IDL sources.

JSON transports fields, never MAC bytes. Integers are canonical decimal strings;
octet arrays are lowercase hex; float32 values are exact little-endian bit hex.
No generated ROS module is needed by this module or by the native gateway.
"""
import math
from pathlib import Path
import re
import struct

ROOT = Path(__file__).resolve().parents[2] / 'turtle-duo-contract-lab/ros/quillo_interfaces_v1'
UINT = re.compile(r'uint(8|16|32|64)$')
HEX = re.compile(r'[0-9a-f]*$')
DECIMAL = re.compile(r'0|[1-9][0-9]*$')


class Types:
    def __init__(self):
        self.schemas = {}
        for path in sorted((ROOT / 'msg').glob('*.msg')):
            self.schemas[path.stem] = self.parse(path.read_text())
        for directory, suffix, labels in [('srv', '*.srv', ['Request', 'Response']),
                                          ('action', '*.action', ['Goal', 'Result', 'Feedback'])]:
            for path in sorted((ROOT / directory).glob(suffix)):
                for label, part in zip(labels, path.read_text().split('---')):
                    self.schemas[path.stem + '.' + label] = self.parse(part)

    @staticmethod
    def parse(text):
        result = []
        for line in text.splitlines():
            line = line.split('#')[0].strip()
            if line and '=' not in line.split()[-1]:
                typ, name = line.split()
                result.append((name, typ))
        return result

    def default(self, name):
        return {key: self.scalar(typ, None, 'default') for key, typ in self.schemas[name]}

    def convert(self, name, value, mode):
        if mode == 'default':
            return self.default(name)
        schema = self.schemas[name]
        if not isinstance(value, dict) or set(value) != {key for key, _ in schema}:
            raise ValueError('missing or unknown typed fields: ' + name)
        return {key: self.scalar(typ, value[key], mode) for key, typ in schema}

    def scalar(self, typ, value, mode):
        array = re.fullmatch(r'(.+)\[(<=)?([0-9]+)\]', typ)
        if array:
            base, bounded, size = array.groups(); size = int(size)
            if mode == 'default':
                return bytes(0 if bounded else size) if base == 'uint8' else [self.scalar(base, None, mode) for _ in range(0 if bounded else size)]
            if base == 'uint8':
                if mode == 'decode':
                    if type(value) is not str or len(value) % 2 or not HEX.fullmatch(value):
                        raise ValueError('octet hex')
                    value = bytes.fromhex(value)
                if type(value) is not bytes or (len(value) > size if bounded else len(value) != size):
                    raise ValueError('octet array width')
                return value.hex() if mode == 'encode' else value
            if type(value) is not list or (len(value) > size if bounded else len(value) != size):
                raise ValueError('array width')
            return [self.scalar(base, x, mode) for x in value]
        if typ in self.schemas:
            return self.convert(typ, value, mode)
        unsigned = UINT.fullmatch(typ)
        if unsigned:
            if mode == 'default': return 0
            if mode == 'decode':
                if type(value) is not str or len(value) > len(str(2**int(unsigned[1])-1)) or not DECIMAL.fullmatch(value): raise ValueError('integer encoding')
                value = int(value)
            if type(value) is not int or not 0 <= value < 2 ** int(unsigned[1]): raise ValueError('integer width')
            return str(value) if mode == 'encode' else value
        if typ == 'bool':
            if mode == 'default': return False
            if type(value) is not bool: raise ValueError('boolean encoding')
            return value
        if typ == 'float32':
            if mode == 'default': return 0.0
            if mode == 'decode':
                if type(value) is not str or len(value) != 8 or not HEX.fullmatch(value): raise ValueError('float bits')
                value = struct.unpack('<f', bytes.fromhex(value))[0]
            if type(value) is not float or not math.isfinite(value): raise ValueError('finite float32')
            bits = struct.pack('<f', value)
            normalized = struct.unpack('<f', bits)[0]
            if not math.isfinite(normalized) or normalized != value: raise ValueError('normalize float32 before signing')
            return bits.hex() if mode == 'encode' else value
        if typ.startswith('string<='):
            if mode == 'default': return ''
            size = int(typ.split('<=')[1])
            if type(value) is not str or len(value.encode('utf-8')) > size: raise ValueError('bounded UTF-8 string')
            return value
        raise ValueError('unsupported IDL type: ' + typ)

    def from_ros(self, name, obj):
        result = {}
        for key, typ in self.schemas[name]:
            value = getattr(obj, key)
            if typ in self.schemas:
                value = self.from_ros(typ, value)
            elif typ.startswith('uint8['):
                value = bytes(value)
            elif '[' in typ:
                base = typ.split('[')[0]
                value = [self.from_ros(base, x) if base in self.schemas else x for x in value]
            result[key] = value
        self.convert(name, result, 'encode')
        return result

    def to_ros(self, name, value, obj):
        self.convert(name, value, 'encode')
        for key, typ in self.schemas[name]:
            v = value[key]
            if typ in self.schemas:
                self.to_ros(typ, v, getattr(obj, key))
            else:
                setattr(obj, key, list(v) if type(v) is bytes else v)
        if self.convert(name, self.from_ros(name, obj), 'encode') != self.convert(name, value, 'encode'):
            raise ValueError('generated ROS adaptation changed field bits')
        return obj


TYPES = Types()
TYPES.schemas.update({
    'GoalRequest': [('action_id', 'uint8[16]'), ('goal', 'ExecutePrimitive.Goal')],
    'Admission': [('action_id', 'uint8[16]'), ('accepted', 'bool')],
    'CancelRequest': [('action_id', 'uint8[16]'), ('goal_id', 'uint8[16]')],
    'CancelResponse': [('action_id', 'uint8[16]'), ('accepted', 'bool')],
    'ActionTerminal': [('action_id', 'uint8[16]'), ('status', 'uint8'), ('result', 'ExecutePrimitive.Result')],
    'ActionFeedback': [('action_id', 'uint8[16]'), ('feedback', 'ExecutePrimitive.Feedback')],
})
# Method, direction and exact request/result shape are a closed allowlist.
METHODS = {
    'pair': ('pi', 'PairSession.Request', 'PairSession.Response'),
    'clock': ('pi', 'AuthenticatedClockExchange.Request', 'AuthenticatedClockExchange.Response'),
    'capabilities': ('mac', 'GetCapabilities.Request', 'GetCapabilities.Response'),
    'query': ('mac', 'GetMotionState.Request', 'GetMotionState.Response'),
    'execute': ('mac', 'GoalRequest', 'Admission'),
    'permit': ('mac', 'MotionPermit', None),
    'stop_topic': ('mac', 'StopRequest', None),
    'stop': ('mac', 'RequestStop.Request', 'RequestStop.Response'),
    'cancel': ('mac', 'CancelRequest', 'CancelResponse'),
}


def shape(method, kind):
    if kind == 'terminal' and method == 'execute': return 'ActionTerminal'
    if kind == 'feedback' and method == 'execute': return 'ActionFeedback'
    if method not in METHODS: raise ValueError('method allowlist')
    if kind == 'response':
        value = METHODS[method][2]
        if value is None: raise ValueError('unexpected response')
        return value
    if kind == ('notify' if method in ('permit', 'stop_topic') else 'request'):
        return METHODS[method][1]
    raise ValueError('method/kind combination')
