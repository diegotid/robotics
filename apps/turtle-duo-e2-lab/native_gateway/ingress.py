"""Pi-only typed ROS ingress; no signing store, device, enrollment or ARM API.

The QoS compatibility blocker is explicit: frozen v10 stop reader R8/infinite
does not match the canonical R4/L250 profile. Activation is disabled. The
isolated graph may instantiate this adapter with allow_isolated_test=True.
"""
import sys
import time

from .endpoints import Endpoint
from .portable import signed_bytes
from .typed import TYPES, shape


STOP_CONFLICT = 'canonical motion/stop_request R4/L250 versus frozen v10 R8/no lifespan'


class Ingress(Endpoint):
    def __init__(self, rpc, binding, node, *, allow_isolated_test=False):
        if sys.platform != 'linux': raise PermissionError('Pi ROS ingress requires Linux')
        if not allow_isolated_test: raise PermissionError(STOP_CONFLICT)
        # Test override is accepted only with no network interfaces except lo.
        from pathlib import Path
        import os
        if (set(p.name for p in Path('/sys/class/net').iterdir()) != {'lo'} or
                os.environ.get('QUILLO_E2_PHYSICALLY_ISOLATED') != '1' or
                os.environ.get('ROS_DOMAIN_ID') != '188'):
            raise PermissionError('isolated no-network graph only')
        super().__init__(rpc, binding)
        self.node = node; self.work = {}; self.proxies = {}; self.handles = None
        self.admitted = False; self.retired = False; self.proxy_next = 0
        import rclpy
        from rclpy.action import ActionClient
        from rclpy.duration import Duration
        from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy, LivelinessPolicy
        from rclpy.callback_groups import ReentrantCallbackGroup
        from quillo_interfaces_v1.action import ExecutePrimitive
        from quillo_interfaces_v1.msg import MotionPermit, StopRequest
        from quillo_interfaces_v1.srv import PairSession, AuthenticatedClockExchange, GetMotionState, GetCapabilities, RequestStop
        self.Action = ExecutePrimitive; self.Permit = MotionPermit; self.Stop = StopRequest
        self.services = dict(query=GetMotionState, capabilities=GetCapabilities, stop=RequestStop)
        pq = QoSProfile(depth=1, reliability=ReliabilityPolicy.BEST_EFFORT, durability=DurabilityPolicy.VOLATILE,
                        liveliness=LivelinessPolicy.AUTOMATIC, deadline=Duration(nanoseconds=100_000_000),
                        lifespan=Duration(nanoseconds=250_000_000), liveliness_lease_duration=Duration(nanoseconds=150_000_000))
        sq = QoSProfile(depth=8, reliability=ReliabilityPolicy.RELIABLE, durability=DurabilityPolicy.VOLATILE)
        stop_qos = QoSProfile(depth=4, reliability=ReliabilityPolicy.RELIABLE, durability=DurabilityPolicy.VOLATILE,
                              lifespan=Duration(nanoseconds=250_000_000))
        self.qos = dict(permit=pq, services=sq, stop_topic=stop_qos)
        self.clients = {method: node.create_client(cls, name, qos_profile=sq) for method, cls, name in
                        [('query', GetMotionState, 'motion/query_state'), ('capabilities', GetCapabilities, 'system/capabilities'),
                         ('stop', RequestStop, 'motion/request_stop')]}
        self.permits = node.create_publisher(MotionPermit, 'motion/permit', pq)
        self.stops = node.create_publisher(StopRequest, 'motion/stop_request', stop_qos)
        self.action = ActionClient(node, ExecutePrimitive, 'motion/execute_primitive',
            goal_service_qos_profile=sq, result_service_qos_profile=sq,
            cancel_service_qos_profile=sq, feedback_sub_qos_profile=pq)
        self.servers = []
        self.proxy_group = ReentrantCallbackGroup()
        for method, cls, name in [('pair', PairSession, 'clock/pair'), ('clock', AuthenticatedClockExchange, 'clock/exchange')]:
            async def proxy(req, res, method=method, cls=cls):
                from rclpy.task import Future
                if self.retired or self.proxies: return res
                body = TYPES.from_ros(cls.__name__+'.Request', req)
                rid = self.send(method, body); f = Future(executor=node.executor)
                self.proxies[rid] = (f, res, cls.__name__+'.Response')
                # The original Pi request's t0 is untouched. Both ROS proxy legs,
                # TLS/authentication and scheduling remain inside t0..t3.
                return await f
            self.servers.append(node.create_service(cls, name, proxy, qos_profile=sq, callback_group=self.proxy_group))
        self.timer = node.create_timer(.001, self.poll)

    def adapted(self, method, body, cls):
        name = shape(method, 'notify' if method in ('permit', 'stop_topic') else 'request')
        if method == 'execute': name = 'ExecutePrimitive.Goal'; body = body['goal']
        obj = TYPES.to_ros(name, body, cls())
        if method in ('execute', 'permit'):
            after = TYPES.from_ros(name, obj)
            if signed_bytes(method, body, self.binding) != signed_bytes(method, after, self.binding):
                raise ValueError('canonical bytes changed after ROS adaptation')
        return obj

    def request(self, row):
        if self.retired: raise ConnectionError('ingress retired')
        body = self.decode(row); method = row['method']
        if len(self.work) >= 8: raise BufferError('ROS work bound')
        if method == 'permit':
            self.permits.publish(self.adapted(method, body, self.Permit))
        elif method == 'stop_topic':
            if body['target_robot_boot'] != self.binding['pi_boot']: raise ValueError('stop boot binding')
            self.stops.publish(self.adapted(method, body, self.Stop))
        elif method in self.clients:
            cls = self.services[method]
            future = self.clients[method].call_async(self.adapted(method, body, cls.Request))
            self.work[row['id']] = (row, future, time.monotonic_ns()+500_000_000, 'response')
        elif method == 'execute':
            if self.action_id is not None:
                self.respond(row, dict(action_id=body['action_id'], accepted=False)); return
            if not any(body['action_id']): raise ValueError('zero action ID')
            from unique_identifier_msgs.msg import UUID
            self.action_id = body['action_id']; self.goal_id = body['goal']['context']['goal_id']
            future = self.action.send_goal_async(self.adapted(method, body, self.Action.Goal),
                feedback_callback=self.feedback, goal_uuid=UUID(uuid=list(self.action_id)))
            self.work[row['id']] = (row, future, time.monotonic_ns()+5_000_000_000, 'admission')
        elif method == 'cancel':
            if self.handles is None or body != dict(action_id=self.action_id, goal_id=self.goal_id) or self.terminal is not None:
                self.respond(row, dict(action_id=body['action_id'], accepted=False)); return
            future = self.handles.cancel_goal_async()
            self.work[row['id']] = (row, future, time.monotonic_ns()+500_000_000, 'cancel')
        else: raise PermissionError('no generic ROS proxy')

    def feedback(self, envelope):
        if self.retired or self.terminal is not None: return
        if bytes(envelope.goal_id.uuid) != self.action_id: raise ValueError('ROS feedback action identity')
        self.send('execute', dict(action_id=self.action_id,
            feedback=TYPES.from_ros('ExecutePrimitive.Feedback', envelope.feedback)), kind='feedback')

    def poll(self):
        if self.retired: return
        try:
            self.rpc.pump(self.request)
            for rid, (future, obj, name) in list(self.proxies.items()):
                value = self.take(rid)
                if value is not None:
                    TYPES.to_ros(name, value, obj); future.set_result(obj); del self.proxies[rid]
            for rid, (row, future, deadline, stage) in list(self.work.items()):
                if time.monotonic_ns() >= deadline: raise TimeoutError('ROS operation expired')
                if not future.done(): continue
                result = future.result(); del self.work[rid]
                if stage == 'response': self.respond(row, TYPES.from_ros(shape(row['method'], 'response'), result))
                elif stage == 'cancel': self.respond(row, dict(action_id=self.action_id, accepted=bool(result.goals_canceling)))
                elif stage == 'admission':
                    if bytes(result.goal_id.uuid) != self.action_id: raise ValueError('ROS admission action identity')
                    self.respond(row, dict(action_id=self.action_id, accepted=result.accepted))
                    if result.accepted:
                        self.handles = result; self.admitted = True
                        self.work['terminal'] = (row, result.get_result_async(), time.monotonic_ns()+15_000_000_000, 'terminal')
                elif stage == 'terminal':
                    if self.terminal is not None: raise ValueError('duplicate ROS terminal')
                    self.terminal = dict(action_id=self.action_id, status=result.status,
                                         result=TYPES.from_ros('ExecutePrimitive.Result', result.result))
                    self.send('execute', self.terminal, kind='terminal')
        except Exception as exc:
            self.close(type(exc).__name__)

    def close(self, reason='explicit close'):
        if self.retired: return
        self.retired = True; self.rpc.channel.close(reason)
        self.rpc.pending.clear(); self.rpc.responses.clear(); self.rpc.notifications.clear()
        for future, obj, _ in self.proxies.values():
            if not future.done(): future.set_result(obj)  # Default unauthenticated/denied; no new timestamp.
        self.proxies.clear()
        for _, future, _, _ in self.work.values():
            if not future.done(): future.cancel()
        self.work.clear()
        self.timer.cancel()
        self.action.destroy()
        for client in self.clients.values(): self.node.destroy_client(client)
        for server in self.servers: self.node.destroy_service(server)
        self.node.destroy_publisher(self.permits); self.node.destroy_publisher(self.stops)
