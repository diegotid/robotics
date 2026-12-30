"""Repeated real executor teardown with already selected concurrent callbacks."""
import json
import threading
import time
from ros_roundtrip import guard
from lab.ros_lifecycle import quiesce


def run():
    guard()
    import rclpy
    from rclpy.callback_groups import ReentrantCallbackGroup
    from rclpy.executors import MultiThreadedExecutor
    from rclpy.signals import SignalHandlerOptions
    rclpy.init(signal_handler_options=SignalHandlerOptions.NO)
    try:
        for repeat in range(30):
            node=rclpy.create_node('lifecycle_probe_'+str(repeat),namespace='/quillo/contract_lab_r1')
            executor=MultiThreadedExecutor(num_threads=3)
            group=ReentrantCallbackGroup();executor.add_node(node)
            completed=[];timers=[]
            def callback():
                # Deliberately keep selected worker tasks alive at shutdown entry.
                time.sleep(.015)
                node.get_clock().now()
                completed.append(True)
            for _ in range(3):
                timers.append(node.create_timer(.001,callback,callback_group=group))
            for _ in range(3):executor.spin_once(timeout_sec=.1)
            for timer in timers:timer.cancel()
            quiesce(node,executor)
            assert len(completed)==3,(repeat,len(completed))
            node.destroy_node()
        print(json.dumps({'test':'executor_teardown_stress','pass':True,'repeats':30,
                          'completed_callbacks':90,'unretrieved_exceptions':0}),flush=True)
    finally:rclpy.try_shutdown()


if __name__=='__main__':run()
