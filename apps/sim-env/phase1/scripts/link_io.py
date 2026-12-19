"""One bundle per link direction; timestamps remain original across replay."""
import base64
import json
from pathlib import Path
import sys
import time
import rclpy
from rclpy.node import Node
from rclpy.serialization import serialize_message, deserialize_message
from rclpy.qos import QoSProfile, DurabilityPolicy, qos_profile_sensor_data
from std_msgs.msg import String
from geometry_msgs.msg import Twist
from sensor_msgs.msg import LaserScan
from nav_msgs.msg import Odometry
from tf2_msgs.msg import TFMessage


class LinkIO(Node):
    def __init__(self, side):
        super().__init__('link_'+side+'_io')
        self.side = side
        self.log = Path('/results/'+side+'-link-receipts.jsonl').open('w', buffering=1)
        self.subs = []
        self.seq = 0
        if side == 'host':
            self.tx = self.create_publisher(String, '/link/commands_tx', 10)
            self.subs.append(self.create_subscription(Twist, '/host/cmd_vel', self.command, 10))
            self.pubs = {
                'scan': self.create_publisher(LaserScan, '/scan', qos_profile_sensor_data),
                'odom': self.create_publisher(Odometry, '/odom', 10),
                'tf': self.create_publisher(TFMessage, '/tf', 100),
                'tf_static': self.create_publisher(TFMessage, '/tf_static', QoSProfile(depth=1,durability=DurabilityPolicy.TRANSIENT_LOCAL))}
            self.subs.append(self.create_subscription(String, '/link/sensors_rx', self.sensors, 1000))
        else:
            self.remote = self.create_publisher(Twist, '/robot/cmd_vel_remote', 1)
            self.subs.append(self.create_subscription(String, '/link/commands_rx', self.remote_command, 1000))

    def command(self, msg):
        self.seq += 1
        self.tx.publish(String(data=json.dumps({'sent_wall_s':time.monotonic(), 'seq':self.seq,
            'data':base64.b64encode(serialize_message(msg)).decode('ascii')})))

    def remote_command(self, msg):
        value = json.loads(msg.data)
        now = time.monotonic()
        self.log.write(json.dumps({'wall_s':now, 'age_s':now-value['sent_wall_s'], 'seq':value['seq']})+'\n')
        self.remote.publish(deserialize_message(base64.b64decode(value['data']), Twist))

    def sensors(self, msg):
        value = json.loads(msg.data)
        now = time.monotonic()
        self.log.write(json.dumps({'wall_s':now, 'age_s':now-value['sent_wall_s'], 'keys':list(value['data'])})+'\n')
        types = {'scan':LaserScan, 'odom':Odometry, 'tf':TFMessage, 'tf_static':TFMessage}
        for name,data in value['data'].items():
            self.pubs[name].publish(deserialize_message(base64.b64decode(data), types[name]))


rclpy.init()
node=LinkIO(sys.argv[1])
try:
    rclpy.spin(node)
except KeyboardInterrupt:
    pass
finally:
    node.log.close()
    node.destroy_node()
    rclpy.try_shutdown()
