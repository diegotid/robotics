"""Map the established timed teleoperation route through the watchdog."""
import subprocess
import math
import time
from pathlib import Path
import experiment_support as e
import rclpy
from nav_msgs.msg import OccupancyGrid
from rclpy.qos import QoSProfile, DurabilityPolicy
from test_support import snapshot, truth, sim_time

maps = []
sub = e.node.create_subscription(OccupancyGrid, '/map', lambda m: maps.append(m),
    QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL))
report = {'pass': True, 'segments': []}
try:
    e.begin()
    deadline = time.monotonic()+30
    while not maps:
        assert time.monotonic() < deadline, 'No SLAM map'
        e.pump(.1, 0.)
    for name, duration, v, w in (
        ('corridor straight', 10.6, .2, 0.), ('stop before turn', 1., 0., 0.),
        ('left into corner', 3.141592653589793, 0., .5), ('stop after turn', 1., 0., 0.),
        ('corner straight', 5., .2, 0.), ('final stop', 2., 0., 0.)):
        # Same route and simulation durations as the established test; source is
        # still scheduled every 50 ms of wall time, now through the watchdog.
        start = sim_time()
        while sim_time()-start < duration:
            e.pump(.05, v, w)
        report['segments'].append({'name': name, 'after': snapshot()})
        print(name, snapshot(), flush=True)
    pose = truth()
    assert math.dist(pose[:2], (2.12, 1.0)) < .20, 'Physical mapping route failed'
    e.pump(2, 0.)
    process = subprocess.Popen(['ros2', 'run', 'nav2_map_server', 'map_saver_cli', '-f', '/results/map',
        '--ros-args', '-p', 'use_sim_time:=true', '-p', 'save_map_timeout:=10.0'],
        stdout=open('/results/map-save.log', 'w'), stderr=subprocess.STDOUT)
    deadline = time.monotonic()+20
    while process.poll() is None:
        assert time.monotonic() < deadline, 'Map saving timeout'
        e.pump(.1, 0.)
    assert process.returncode == 0, 'Map saving failed'
    assert Path('/results/map.yaml').exists()
    grid = maps[-1]
    report['map'] = {'width': grid.info.width, 'height': grid.info.height,
        'resolution_m': grid.info.resolution, 'known_cells': sum(v >= 0 for v in grid.data)}
except Exception as exc:
    report['pass'] = False
    report['error'] = str(exc)
    print('FAIL '+str(exc), flush=True)
finally:
    e.finish(report, 'mapping')
raise SystemExit(0 if report['pass'] else 1)
