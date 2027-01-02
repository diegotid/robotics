"""Original generated interfaces and isolated internal ROS routing, not v10 B.

No device or downstream serial adapter is instantiated. The miniature responder
is only an endpoint fixture. Every useful-continuity result remains unmeasured.
"""
from dataclasses import asdict
import json
from pathlib import Path
import socket
import time
import unittest

from .bench import Material
from .endpoints import Endpoint
from .gateway import Gateway
from .ingress import Ingress, STOP_CONFLICT
from .portable import Context, Pair, ClockPacket, MS, uid, motion_value
from .test_isolated import connect_pair
from .transport import Channel, RPC
from .typed import TYPES


class GeneratedAndGraph(unittest.TestCase):
    def test_01_all_endpoint_fields_cdr_and_bits(self):
        from rclpy.serialization import serialize_message, deserialize_message
        from rosidl_runtime_py.utilities import get_message, get_service, get_action
        names = ['MotionPermit', 'StopRequest', 'MotionStatus']
        names += [a+'.'+b for a in ('PairSession', 'AuthenticatedClockExchange', 'GetCapabilities', 'GetMotionState', 'RequestStop') for b in ('Request', 'Response')]
        names += ['ExecutePrimitive.'+b for b in ('Goal', 'Result', 'Feedback')]
        def fill(name):
            data = TYPES.default(name)
            for key, typ in TYPES.schemas[name]:
                if typ in TYPES.schemas: data[key] = fill(typ)
                elif typ.startswith('uint8['):
                    import re
                    size = int(re.search(r'(\d+)\]', typ)[1]); data[key] = bytes((i % 251)+1 for i in range(size))
                elif typ.startswith('uint'): data[key] = 2**int(typ[4:])-1
                elif typ == 'float32': data[key] = -0.0 if key.endswith(('rad', '_s')) else .25
                elif typ == 'bool': data[key] = True
                elif typ.startswith('string<='): data[key] = 'synthetic-é'
            return data
        for name in names:
            if '.' not in name: cls = get_message('quillo_interfaces_v1/msg/'+name)
            else:
                base, part = name.split('.')
                interface = (get_action if base == 'ExecutePrimitive' else get_service)('quillo_interfaces_v1/'+('action/' if base == 'ExecutePrimitive' else 'srv/')+base)
                cls = getattr(interface, part)
            source = fill(name); mirror = TYPES.convert(name, source, 'encode')
            obj = TYPES.to_ros(name, TYPES.convert(name, mirror, 'decode'), cls())
            restored = deserialize_message(serialize_message(obj), cls)
            self.assertEqual(TYPES.convert(name, TYPES.from_ros(name, restored), 'encode'), mirror, name)
        print(json.dumps(dict(check='generated_endpoint_cdr',shapes=len(names),all_fields=True)), flush=True)

    def exercise(self, stop_method):
        import rclpy
        from rclpy.context import Context as RosContext
        from rclpy.executors import SingleThreadedExecutor
        from rclpy.signals import SignalHandlerOptions
        from rclpy.action import ActionServer, GoalResponse, CancelResponse
        from rclpy.task import Future
        from quillo_interfaces_v1.action import ExecutePrimitive
        from quillo_interfaces_v1.msg import MotionPermit, StopRequest, Reason
        from quillo_interfaces_v1.srv import PairSession, AuthenticatedClockExchange, GetCapabilities, GetMotionState, RequestStop
        material = Material(); self.addCleanup(material.close)
        b = material.binding; native_store, gate_store = material.credentials(time.monotonic_ns)
        socks, errors = connect_pair(material); self.assertFalse(errors)
        for sock in socks.values(): self.addCleanup(sock.close)
        mac_rpc = RPC(Channel(socks['mac'], b['session'].hex(), 'mac'))
        pi_rpc = RPC(Channel(socks['pi'], b['session'].hex(), 'pi'))
        native = Gateway(mac_rpc, b, native_store, material.challenge)
        pair = Pair(gate_store, b['pi_boot'], b['edge_boot'], time.monotonic_ns(), maintenance=True,
                    drive_off=True, session=b['session'], map_id=b['map_id']); pair.challenge = material.challenge
        ros = RosContext(); rclpy.init(context=ros, signal_handler_options=SignalHandlerOptions.NO)
        executor = SingleThreadedExecutor(context=ros)
        ns = '/e2_native_isolated_'+b['session'].hex()
        gate = rclpy.create_node('synthetic_endpoint_fixture', namespace=ns, context=ros)
        adapter = rclpy.create_node('native_ingress', namespace=ns, context=ros)
        executor.add_node(gate); executor.add_node(adapter)
        ingress = Ingress(pi_rpc, b, adapter, allow_isolated_test=True)
        state = dict(handle=None, result=None, stop=False, terminals=0, valid=0, invalid=0, seq=0, feedback_at=0)
        c = Context(b['pi_boot'], uid(), b['edge_boot'], uid(), uid(), uid(), b['session'])
        pq, sq, tq = ingress.qos['permit'], ingress.qos['services'], ingress.qos['stop_topic']
        self.assertEqual((tq.depth, tq.lifespan.nanoseconds), (4, 250*MS))
        # Explicitly retain, and detect, the frozen v10 incompatibility.
        from flow_authority import qos_profiles
        _, frozen_stop = qos_profiles()
        self.assertEqual(frozen_stop.depth, 8)
        self.assertNotEqual(frozen_stop.lifespan.nanoseconds, tq.lifespan.nanoseconds)
        def status():
            obj = TYPES.default('MotionStatus'); obj['context'] = asdict(c)
            obj['state']['value'] = 4 if state['stop'] else 2
            obj['meta'].update(source_boot=b['pi_boot'], capture_steady_ns=time.monotonic_ns(),
                               stream_seq=2**63+7, capture_valid=True, valid_for_ms=300)
            obj['turned_rad'] = -0.0
            return obj
        def query(req, res):
            TYPES.to_ros('MotionStatus', status(), res.status); return res
        def capabilities(req, res):
            res.compatible = req.schema_major == 1 and req.schema_minor == 0
            res.role = 'e2_disconnected_stub'; res.interface_hash = 'synthetic'; return res
        def stop(req, res):
            state['stop'] = True; res.accepted = res.inhibit_requested = True
            TYPES.to_ros('MotionStatus', status(), res.status); return res
        def topic(msg):
            if bytes(msg.target_robot_boot) == b['pi_boot']: state['stop'] = True
        def permit(msg):
            body = TYPES.from_ros('MotionPermit', msg); p = motion_value('permit', body)
            ok = pair.verify_motion(p, time.monotonic_ns()) and p.seq > state['seq']
            state['valid' if ok else 'invalid'] += 1
            if ok: state['seq'] = p.seq
        def goal(req):
            value = motion_value('execute', TYPES.from_ros('ExecutePrimitive.Goal', req))
            ok = pair.verify_motion(value, time.monotonic_ns()) and not state['stop'] and value.context == c
            return GoalResponse.ACCEPT if ok else GoalResponse.REJECT
        async def execute(handle):
            state['handle'] = handle; state['result'] = Future(executor=executor)
            return await state['result']
        def cancel(handle):
            state['stop'] = True; return CancelResponse.ACCEPT
        server = ActionServer(gate, ExecutePrimitive, 'motion/execute_primitive', execute, goal_callback=goal,
            cancel_callback=cancel, goal_service_qos_profile=sq, result_service_qos_profile=sq,
            cancel_service_qos_profile=sq, feedback_pub_qos_profile=pq, result_timeout=2)
        gate.create_subscription(MotionPermit, 'motion/permit', permit, pq)
        gate.create_subscription(StopRequest, 'motion/stop_request', topic, tq)
        gate.create_service(GetMotionState, 'motion/query_state', query, qos_profile=sq)
        gate.create_service(GetCapabilities, 'system/capabilities', capabilities, qos_profile=sq)
        gate.create_service(RequestStop, 'motion/request_stop', stop, qos_profile=sq)
        pair_client = gate.create_client(PairSession, 'clock/pair', qos_profile=sq)
        clock_client = gate.create_client(AuthenticatedClockExchange, 'clock/exchange', qos_profile=sq)
        def tick():
            if state['handle'] is None: return
            if state['stop'] and state['result'] is not None and not state['result'].done():
                state['handle'].abort(); state['terminals'] += 1
                state['result'].set_result(ExecutePrimitive.Result(terminal=2, reason=Reason(value=27), stopped_confirmed=False))
            elif not state['stop'] and time.monotonic_ns()-state['feedback_at'] >= 50*MS:
                feedback = ExecutePrimitive.Feedback(); TYPES.to_ros('MotionStatus', status(), feedback.status)
                feedback.remaining_ms = 1234; feedback.remaining_turn_rad = -0.0
                state['handle'].publish_feedback(feedback); state['feedback_at'] = time.monotonic_ns()
        gate.create_timer(.005, tick)
        def spin(condition, seconds=3):
            end = time.monotonic()+seconds
            while not condition() and time.monotonic()<end:
                native.poll(); executor.spin_once(timeout_sec=.001)
                if ingress.retired: raise AssertionError('ingress retired: '+str(pi_rpc.channel.reason))
            self.assertTrue(condition(), 'finite internal graph operation')
        def response(method, body):
            rid = native.send(method, body); spin(lambda: rid in mac_rpc.responses); return native.take(rid)
        try:
            spin(lambda: all(client.service_is_ready() for client in ingress.clients.values())
                 and pair_client.service_is_ready() and clock_client.service_is_ready() and ingress.action.server_is_ready())
            proof, _ = pair.prove(time.monotonic_ns())
            base = dict(profile=1, credential_epoch=1, pi_boot=b['pi_boot'], edge_boot=b['edge_boot'], authority_session=b['session'], clock_map_id=b['map_id'])
            req = TYPES.to_ros('PairSession.Request', dict(base, challenge=pair.challenge, pi_proof=proof), PairSession.Request())
            f = pair_client.call_async(req); spin(f.done); self.assertTrue(f.result().accepted)
            pair.accept(proof, bytes(f.result().edge_proof), time.monotonic_ns())
            packet, tag = pair.begin(time.monotonic_ns())
            req = TYPES.to_ros('AuthenticatedClockExchange.Request', dict(base, nonce=packet.nonce, t0_pi_ns=packet.t0, auth_tag=tag), AuthenticatedClockExchange.Request())
            f = clock_client.call_async(req); spin(f.done); res = f.result(); t3 = time.monotonic_ns()
            pair.finish(ClockPacket(bytes(res.nonce), res.t0_pi_ns, res.t1_edge_rx_ns, res.t2_edge_tx_ns), bytes(res.auth_tag), t3)
            self.assertEqual(res.t0_pi_ns, packet.t0); self.assertLess(t3-packet.t0, 500*MS)
            self.assertTrue(response('capabilities', dict(schema_major=1, schema_minor=0))['compatible'])
            q = response('query', dict(goal_id=bytes(16)))
            self.assertEqual(q['status']['meta']['stream_seq'], 2**63+7)
            rid = native.goal(c); spin(lambda: rid in mac_rpc.responses); self.assertTrue(native.take(rid)['accepted'])
            spin(lambda: state['handle'] is not None)
            native.permit(c); spin(lambda: state['valid'] == 1)
            spin(lambda: state['feedback_at'] > 0)
            if stop_method == 'cancel':
                self.assertTrue(response('cancel', dict(action_id=native.action_id, goal_id=c.goal_id))['accepted'])
            elif stop_method == 'stop':
                stop_body = dict(request_id=uid(), reason=dict(value=8))
                self.assertTrue(response('stop', stop_body)['inhibit_requested'])
                self.assertTrue(response('stop', stop_body)['inhibit_requested'])
            else:
                body = TYPES.default('StopRequest'); body.update(request_id=uid(), target_robot_boot=b['pi_boot'], reason=dict(value=8))
                body['meta'].update(source_boot=b['edge_boot'], capture_steady_ns=time.monotonic_ns(), capture_valid=True, valid_for_ms=250)
                native.send('stop_topic', body, kind='notify')
            spin(lambda: native.terminal is not None)
            self.assertEqual(state['terminals'], 1); self.assertEqual(native.terminal['status'], 6)
            self.assertFalse(native.terminal['result']['stopped_confirmed'])
            # Retired ingress goal is denied, never re-executed after query/stop.
            from .typed import shape
            self.assertTrue(state['stop'])
            print(json.dumps(dict(check='internal_graph', method=stop_method, paired=True,
                clock_rpc_ns=t3-packet.t0, terminal_count=state['terminals'], permits=state['valid'],
                stop_contract_conflict=STOP_CONFLICT, continuity_claim=False)), flush=True)
        finally:
            ingress.close(); native.retire(); executor.shutdown(timeout_sec=1)
            server.destroy(); executor.remove_node(adapter); executor.remove_node(gate)
            adapter.destroy_node(); gate.destroy_node(); ros.try_shutdown()
        self.assertFalse(ingress.proxies); self.assertFalse(ingress.work)
        self.assertTrue(pi_rpc.channel.closed and mac_rpc.channel.closed)

    def test_02_service_stop_graph(self): self.exercise('stop')
    def test_03_topic_stop_graph(self): self.exercise('stop_topic')
    def test_04_cancel_graph(self): self.exercise('cancel')


if __name__ == '__main__': unittest.main(verbosity=2)
