"""Direction, field, canonical transcript and finite action lifecycle checks."""
from .portable import signed_bytes, motion_value
from .typed import TYPES, METHODS, shape


class Endpoint:
    def __init__(self, rpc, binding):
        self.rpc, self.binding = rpc, binding
        self.action_id = None; self.goal_id = None; self.terminal = None

    def encode(self, method, kind, body):
        name = shape(method, kind)
        mirror = TYPES.convert(name, body, 'encode')
        transcript = ''
        if kind in ('request', 'notify') and method in ('execute', 'permit'):
            transcript = signed_bytes(method, body['goal'] if method == 'execute' else body, self.binding).hex()
        return mirror, transcript

    def decode(self, row, incoming=True):
        method, kind = row['method'], row['kind']
        name = shape(method, kind)
        source = METHODS[method][0]
        if kind in ('response', 'terminal', 'feedback'): source = 'pi' if source == 'mac' else 'mac'
        wrong_direction = source == self.rpc.channel.role if incoming else source != self.rpc.channel.role
        if wrong_direction:
            raise ValueError('method role/direction')
        body = TYPES.convert(name, row['body'], 'decode')
        _, transcript = self.encode(method, kind, body)
        if type(row['canonical']) is not str or row['canonical'] != transcript:
            raise ValueError('canonical MAC bytes changed in adaptation')
        if kind in ('request', 'notify') and method in ('execute', 'permit'):
            value = motion_value(method, body['goal'] if method == 'execute' else body)
            if (value.context.robot_boot, value.context.edge_boot, value.context.authority_session, value.clock_map_id) != (
                    self.binding['pi_boot'], self.binding['edge_boot'], self.binding['session'], self.binding['map_id']):
                raise ValueError('motion context binding')
        return body

    def send(self, method, body, kind='request', timeout_ns=500_000_000):
        mirror, transcript = self.encode(method, kind, body)
        if method not in METHODS or METHODS[method][0] != self.rpc.channel.role:
            # Action notifications travel from Pi, unlike execute requests.
            if not (method == 'execute' and kind in ('feedback', 'terminal') and self.rpc.channel.role == 'pi'):
                raise ValueError('outbound method role')
        return self.rpc.send(method, mirror, canonical=transcript, kind=kind, timeout_ns=timeout_ns)

    def respond(self, row, body):
        mirror, transcript = self.encode(row['method'], 'response', body)
        self.rpc.respond(row, mirror, canonical=transcript)

    def take(self, rid):
        row = self.rpc.responses.pop(rid, None)
        return self.decode(row) if row is not None else None

    def observe_action(self, row):
        value = self.decode(row)
        if value['action_id'] != self.action_id or self.terminal is not None:
            raise ValueError('unbound or duplicate/late action event')
        if row['kind'] == 'terminal' and value['status'] not in (4, 5, 6):
            raise ValueError('nonterminal ROS action status')
        if row['kind'] == 'terminal': self.terminal = value
        return value
