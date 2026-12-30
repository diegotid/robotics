"""Orderly teardown adapter for the pinned Jazzy MultiThreadedExecutor.

The installed executor destroys its guard before joining selected worker tasks.
Those tasks can still call take/trigger on destroyed handles. Stop selecting,
keep entities/guard alive, join already submitted callbacks, retrieve their real
results, then destroy executor and entities. No exception is suppressed.
"""
import time


def quiesce(node, executor, timeout=2.0):
    node.executor = None
    # Pinned-rclpy integration seam: fail visibly if the implementation changes.
    submitted = tuple(executor._futures)
    until = time.monotonic() + timeout
    while any(not (f.done() or f.cancelled()) for f in submitted):
        if time.monotonic() >= until:
            raise TimeoutError("ROS callbacks did not quiesce; entities kept alive")
        time.sleep(.001)
    errors=[]
    for future in submitted:
        if not future.cancelled():
            try:future.result()
            except Exception as error:errors.append(error)
            # Retrieve every failure before shutting down the live guard.
    if not executor.shutdown(timeout_sec=timeout):
        raise TimeoutError("ROS executor shutdown")
    if errors:
        raise ExceptionGroup("ROS callback failures during quiescence",errors)
