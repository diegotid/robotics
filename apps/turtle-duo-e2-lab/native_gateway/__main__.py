"""Finite E2-only entry points. Live Pi activation remains contract-blocked.

Only private synthetic temporary configuration is accepted. Current runnable
scope is loopback/internal network-none ROS. No production trust installation.
"""
import argparse
import ipaddress
import json
import os
from pathlib import Path
import socket
import stat
import tempfile
import time

from .portable import CredentialStore, Context, MS
from .gateway import Gateway
from .ingress import Ingress, STOP_CONFLICT
from .transport import Channel, RPC, context, authenticate, strict_json
from .typed import TYPES


def config(path):
    p = Path(path); info = p.lstat(); parent = p.parent.lstat()
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_nlink != 1
            or stat.S_IMODE(info.st_mode) != 0o600 or info.st_size > 8192
            or not stat.S_ISDIR(parent.st_mode) or parent.st_uid != os.getuid()
            or stat.S_IMODE(parent.st_mode) != 0o700):
        raise PermissionError('owner-only synthetic config required')
    root = p.parent.resolve()
    if Path(tempfile.gettempdir()).resolve() not in root.parents or not root.name.startswith('quillo-native-e2-'):
        raise PermissionError('new synthetic temporary tree required')
    marker = root/'E2_NATIVE_SYNTHETIC'
    if marker.is_symlink() or marker.read_bytes() != b'QUILLO-E2-NATIVE-SYNTHETIC-ONLY\n':
        raise PermissionError('synthetic tree marker missing')
    with p.open('rb') as stream: value = strict_json(stream.read(8193))
    if set(value) != {'binding', 'challenge', 'host', 'port', 'mac_pin', 'pi_pin', 'interface_hash'}:
        raise ValueError('config fields')
    b = value['binding']
    if set(b) != {'epoch', 'session', 'pi_boot', 'edge_boot', 'map_id'} or b['epoch'] != 1:
        raise ValueError('synthetic epoch/binding')
    for key in ('session', 'pi_boot', 'edge_boot', 'map_id'):
        b[key] = TYPES.scalar('uint8[16]', b[key], 'decode')
        if not any(b[key]): raise ValueError('zero synthetic identity')
    value['challenge'] = TYPES.scalar('uint8[16]', value['challenge'], 'decode')
    if not any(value['challenge']): raise ValueError('zero challenge')
    if not ipaddress.ip_address(value['host']).is_loopback:
        raise PermissionError('live Pi activation blocked: '+STOP_CONFLICT)
    if type(value['port']) is not int or not 1024 <= value['port'] <= 65535: raise ValueError('port')
    for key in ('pi_pin', 'mac_pin'):
        TYPES.scalar('uint8[32]', value[key], 'decode')
    value['root'] = root
    return value


def native_case(gateway, cfg, scenario, duration):
    """One offer, stop at two seconds, >=1.5 s observation; no retry/rearm.

    Not an A/B campaign runner. The caller must separately register/qualify all
    observers and v10 downstream evidence before a continuity verdict exists.
    """
    until = time.monotonic()+duration
    def pump():
        gateway.poll()
        if time.monotonic() >= until: raise TimeoutError('finite native case expired')
        time.sleep(.0005)
    def result(rid):
        while rid not in gateway.rpc.responses: pump()
        return gateway.take(rid)
    while not gateway.pair.paired or gateway.last_clock_reply is None: pump()
    cap = result(gateway.send('capabilities', dict(schema_major=1, schema_minor=0)))
    if not cap['compatible'] or cap['role'] != 'e2_disconnected_stub' or cap['interface_hash'] != cfg['interface_hash']:
        raise ValueError('original capability manifest mismatch')
    c = None
    while c is None:
        q = result(gateway.send('query', dict(goal_id=bytes(16))))
        if q['status']['state']['value'] == 2: c = Context(**q['status']['context'])
        else: pump()
    admitted = result(gateway.goal(c))['accepted']
    if not admitted: raise PermissionError('original gate denied goal')
    gateway.permit(c)
    first = gateway.last_permit; stop_at = first+2000*MS; stop_sent = False; observed_stop = None
    while observed_stop is None or time.monotonic_ns() < observed_stop+1500*MS:
        pump(); stamp = time.monotonic_ns()
        if stamp < stop_at:
            if gateway.terminal is None: gateway.permit(c)
        elif not stop_sent:
            stop_sent = True; observed_stop = stamp
            if scenario == 'cancel':
                result(gateway.send('cancel', dict(action_id=gateway.action_id, goal_id=c.goal_id)))
            elif scenario == 'stop_service':
                from .portable import uid
                body = dict(request_id=uid(), reason=dict(value=8))
                result(gateway.send('stop', body)); result(gateway.send('stop', body))
            else:
                from .portable import uid
                body = TYPES.default('StopRequest'); body.update(request_id=uid(), target_robot_boot=c.robot_boot, reason=dict(value=8))
                body['meta'].update(source_boot=c.edge_boot, capture_steady_ns=stamp,
                                    capture_valid=True, valid_for_ms=250, clock_map_id=cfg['binding']['map_id'])
                gateway.send('stop_topic', body, kind='notify')
    if gateway.terminal is None: raise TimeoutError('single action terminal absent')
    return dict(scope='endpoint prototype only; no continuity verdict', admitted=admitted,
                terminal=gateway.terminal['status'], emitted=gateway.sequence, skipped=gateway.skipped)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('role', choices=('mac', 'ingress'))
    parser.add_argument('--config', required=True)
    parser.add_argument('--scenario', choices=('stop_service', 'stop_topic', 'cancel'), default='stop_service')
    parser.add_argument('--duration', type=float, default=12)
    args = parser.parse_args()
    if not 5 <= args.duration <= 20: parser.error('finite 5..20 seconds only')
    cfg = config(args.config); role = 'pi' if args.role == 'ingress' else 'mac'
    root = cfg['root']; channel = endpoint = listener = node = ros = executor = None
    try:
        ctx = context(role == 'pi', root/'ca.crt', root/(role+'.crt'), root/(role+'.key'))
        if role == 'mac':
            raw = socket.create_connection((cfg['host'], cfg['port']), timeout=.5)
        else:
            # The isolated guard is checked before listening or creating ROS.
            if not Path('/sys/class/net').is_dir() or set(p.name for p in Path('/sys/class/net').iterdir()) != {'lo'}:
                raise PermissionError(STOP_CONFLICT)
            listener = socket.socket(); listener.bind((cfg['host'], cfg['port'])); listener.listen(1); listener.settimeout(.5)
            raw, _ = listener.accept(); listener.close(); listener = None
        sock = authenticate(raw, ctx, role == 'pi', cfg['mac_pin' if role == 'pi' else 'pi_pin'])
        channel = Channel(sock, cfg['binding']['session'].hex(), role); rpc = RPC(channel)
        if role == 'mac':
            endpoint = Gateway(rpc, cfg['binding'], CredentialStore(root/'native-keys'), cfg['challenge'])
            print(json.dumps(native_case(endpoint, cfg, args.scenario, args.duration)), flush=True)
        else:
            import rclpy
            from rclpy.context import Context as RosContext
            from rclpy.executors import SingleThreadedExecutor
            from rclpy.signals import SignalHandlerOptions
            ros = RosContext(); rclpy.init(context=ros, signal_handler_options=SignalHandlerOptions.NO)
            node = rclpy.create_node('e2_native_ingress', namespace='/e2_flow_'+cfg['binding']['session'].hex(), context=ros)
            executor = SingleThreadedExecutor(context=ros); executor.add_node(node)
            endpoint = Ingress(rpc, cfg['binding'], node, allow_isolated_test=True)
            end = time.monotonic()+args.duration
            while time.monotonic()<end and not endpoint.retired: executor.spin_once(timeout_sec=.001)
            if endpoint.retired and endpoint.terminal is None: raise ConnectionError('ingress closed without an action terminal')
    finally:
        if isinstance(endpoint, Gateway): endpoint.retire()
        elif endpoint is not None: endpoint.close()
        if channel is not None:
            channel.close(); print(json.dumps(dict(role=role, events=channel.events, lost=channel.lost,
                application_peak_frames=channel.peak_frames, application_peak_bytes=channel.peak_bytes)), flush=True)
        if listener is not None: listener.close()
        if executor is not None: executor.shutdown(timeout_sec=1); executor.remove_node(node)
        if node is not None: node.destroy_node()
        if ros is not None: ros.try_shutdown()


if __name__ == '__main__': main()
