"""Isolated diagnostic QoS probes; middleware events never authorize motion."""
import json
import time


def profile_spec(profile):
    return {'reliability':profile.reliability.name,'durability':profile.durability.name,
            'liveliness':profile.liveliness.name,'deadline_ns':profile.deadline.nanoseconds,
            'lease_ns':profile.liveliness_lease_duration.nanoseconds}


def run(node):
    import rclpy
    from rclpy.duration import Duration
    from rclpy.event_handler import PublisherEventCallbacks, SubscriptionEventCallbacks
    from rclpy.qos import QoSProfile, ReliabilityPolicy as R, DurabilityPolicy as D, LivelinessPolicy as L
    from rclpy.event_handler import UnsupportedEventTypeError
    from rosidl_runtime_py.utilities import get_message
    from quillo_interfaces_v1.msg import MotionPermit
    from lab.contracts import MS
    from pathlib import Path
    report={'test':'qos','events':{}}
    resources=[]

    def spin(seconds):
        until=time.monotonic()+seconds
        while time.monotonic()<until:
            rclpy.spin_once(node,timeout_sec=.01)

    def wait(predicate,seconds=3):
        until=time.monotonic()+seconds
        while not predicate() and time.monotonic()<until:
            rclpy.spin_once(node,timeout_sec=.02)
        assert predicate(),'QoS diagnostic discovery/delivery timed out'

    def profile(**kwargs):
        return QoSProfile(depth=1,reliability=kwargs.pop('reliability',R.BEST_EFFORT),
                          durability=kwargs.pop('durability',D.VOLATILE),liveliness=kwargs.pop('liveliness',L.AUTOMATIC),**kwargs)

    def publisher(topic,qos,events=None):
        item=node.create_publisher(MotionPermit,'test/'+topic,qos,event_callbacks=events)
        resources.append(('publisher',item))
        return item

    def subscriber(topic,qos,callback,events=None):
        item=node.create_subscription(MotionPermit,'test/'+topic,callback,qos,event_callbacks=events)
        resources.append(('subscription',item))
        return item

    try:
        qos=profile(deadline=Duration(nanoseconds=100*MS),lifespan=Duration(nanoseconds=250*MS),
                    liveliness=L.AUTOMATIC,liveliness_lease_duration=Duration(nanoseconds=150*MS))
        pub=publisher('compatibility',qos)
        sample=MotionPermit();sample.envelope.seq=1
        pub.publish(sample)
        spin(.1)
        actual=[]; denied=[]; incompatible_admitted=[]
        from lab.qos_contract import compatible
        sub=subscriber('compatibility',qos,lambda msg:actual.append(msg.envelope.seq))
        requested_reliable=profile(reliability=R.RELIABLE,deadline=Duration(nanoseconds=100*MS))
        def reliable_receive(msg):
            denied.append(msg.envelope.seq)
            if compatible(profile_spec(qos),profile_spec(requested_reliable)):
                incompatible_admitted.append(msg.envelope.seq)
        subscriber('compatibility',requested_reliable,reliable_receive)
        wait(lambda:pub.get_subscription_count()>=1)
        spin(.2)
        assert not actual,'volatile late join replayed authorization'
        sample.envelope.seq=2
        for _ in range(5):
            pub.publish(sample);spin(.05)
        assert actual and set(actual)=={2}
        assert not incompatible_admitted,'explicit guard admitted incompatible data'
        info=next(i for i in node.get_publishers_info_by_topic(node.get_namespace()+'/test/compatibility') if i.node_name==node.get_name())
        assert info.qos_profile.depth==1 and info.qos_profile.durability==D.VOLATILE
        assert info.qos_profile.deadline.nanoseconds==100*MS
        assert info.qos_profile.lifespan.nanoseconds==250*MS
        assert info.qos_profile.liveliness_lease_duration.nanoseconds==150*MS
        report.update(best_effort_match=True,reliable_incompatible_raw_receipts=len(denied),explicit_guard_incompatible_admissions=len(incompatible_admitted),volatile_late_join_no_replay=True,
                      offered_profile_reflected=True)

        # Query actual runtime endpoint hashes as well as generated descriptors.
        expected=json.loads(Path('/tmp/pi-types.json').read_text())['generated_hashes']
        checked=0
        for name,value in expected.items():
            if not name.startswith('quillo_interfaces_v1/msg/'):
                continue
            cls=get_message(name)
            topic='test/types/'+name.rsplit('/',1)[1]
            item=node.create_publisher(cls,topic,profile())
            resources.append(('publisher',item))
            full=node.get_namespace()+'/'+topic
            wait(lambda:bool(node.get_publishers_info_by_topic(full)))
            actual_hash=str(node.get_publishers_info_by_topic(full)[0].topic_type_hash)
            assert actual_hash==value,(name,actual_hash,value)
            checked+=1
        report['runtime_message_hashes']=checked
        assert checked==17

        # Delay application dispatch beyond lifespan, then compare raw receipt
        # with an independent steady-clock TTL guard. No real motion subscriber.
        received=[]; admitted=[]
        life_pub=publisher('lifespan',profile(lifespan=Duration(nanoseconds=50*MS)))
        def life(msg):
            age=time.monotonic_ns()-msg.envelope.created_edge_ns
            received.append(age//MS)
            if 0<=age<msg.envelope.ttl_ms*MS:
                admitted.append(msg.envelope.seq)
        subscriber('lifespan',profile(),life)
        wait(lambda:life_pub.get_subscription_count()>=1)
        expired=MotionPermit();expired.envelope.seq=1
        expired.envelope.created_edge_ns=time.monotonic_ns();expired.envelope.ttl_ms=50
        life_pub.publish(expired)
        time.sleep(.2)
        spin(.15)
        assert not admitted,'application admitted expired diagnostic data'
        fresh=MotionPermit();fresh.envelope.seq=2
        fresh.envelope.created_edge_ns=time.monotonic_ns();fresh.envelope.ttl_ms=250
        life_pub.publish(fresh)
        wait(lambda:2 in admitted)
        report['lifespan']={'expired_received':any(age>=50 for age in received[:-1]),
                            'expired_age_ms':received[:-1], 'application_expired_admissions':0,
                            'fresh_delivered':True}

        # Request actual event handlers. Unsupported APIs are evidence, not
        # fabricated passes. Polling absence is reported as unobserved, not proof
        # of permanent non-support. Data delivery is independently required.
        for kind in ('deadline','liveliness'):
            events=[];data=[]
            q=profile(deadline=Duration(nanoseconds=100*MS)) if kind=='deadline' else profile(
                liveliness=L.MANUAL_BY_TOPIC,liveliness_lease_duration=Duration(nanoseconds=150*MS))
            try:
                pub_events=PublisherEventCallbacks(**{kind:lambda event:events.append('publisher')},use_default_callbacks=False)
                sub_events=SubscriptionEventCallbacks(**{kind:lambda event:events.append('subscription')},use_default_callbacks=False)
                writer=publisher(kind,q,pub_events)
                reader=subscriber(kind,q,lambda msg:data.append(msg.envelope.seq),sub_events)
            except UnsupportedEventTypeError as error:
                report['events'][kind]={'support':'unsupported_event_api','error':type(error).__name__}
                continue
            wait(lambda:writer.get_subscription_count()>=1)
            writer.publish(sample)
            if kind=='liveliness':
                writer.assert_liveliness()
            wait(lambda:bool(data))
            spin(.6)
            report['events'][kind]={'support':'observed' if events else 'not_observed_in_600ms',
                                    'callbacks':events,'data_delivered':True}
        print(json.dumps(report,sort_keys=True),flush=True)
    finally:
        for kind,item in reversed(resources):
            getattr(node,'destroy_'+kind)(item)
