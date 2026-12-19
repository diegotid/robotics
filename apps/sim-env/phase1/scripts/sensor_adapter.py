"""Optional range noise/encoder scale error, consistent odom TF, and sensor bundling."""
import base64
import copy
import json
import math
from pathlib import Path
import random
import time
import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, DurabilityPolicy, qos_profile_sensor_data
from rclpy.serialization import serialize_message
from sensor_msgs.msg import LaserScan
from nav_msgs.msg import Odometry
from geometry_msgs.msg import TransformStamped
from tf2_msgs.msg import TFMessage
from std_msgs.msg import String


def yaw(q):
    return math.atan2(2*(q.w*q.z+q.x*q.y), 1-2*(q.y*q.y+q.z*q.z))


def encode(m):
    return base64.b64encode(serialize_message(m)).decode('ascii')


class SensorAdapter(Node):
    def __init__(self):
        super().__init__('robot_sensor_adapter')
        self.profile = json.loads(Path('/results/experiment.json').read_text())
        self.robot = self.profile['link']
        self.params = self.profile['imperfection_parameters']
        self.rng = random.Random(self.profile['seed'])
        self.pending = {}
        self.tf_pending = {}
        self.static = None
        self.last_static = -10.
        self.previous = None
        self.x = self.y = self.a = 0.
        source = '/robot/raw' if self.robot else '/sim_raw'
        target = '/robot' if self.robot else ''
        self.scan = self.create_publisher(LaserScan, target+'/scan', qos_profile_sensor_data)
        self.odom = self.create_publisher(Odometry, target+'/odom', 10)
        self.tf = self.create_publisher(TFMessage, target+'/tf', 100)
        self.subs = [self.create_subscription(LaserScan, source+'/scan', self.on_scan, qos_profile_sensor_data),
                     self.create_subscription(Odometry, source+'/odom', self.on_odom, qos_profile_sensor_data)]
        if self.robot:
            static_qos = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
            self.tf_static = self.create_publisher(TFMessage, '/robot/tf_static', static_qos)
            self.subs += [self.create_subscription(TFMessage, '/robot/raw/tf', self.on_tf, 100),
                          self.create_subscription(TFMessage, '/robot/raw/tf_static', self.on_static, static_qos)]
            self.bundle = self.create_publisher(String, '/link/sensors_tx', 10)
            self.timer = self.create_timer(.02, self.flush)

    def on_scan(self, msg):
        if self.profile['imperfections']:
            msg.ranges = [max(msg.range_min, min(msg.range_max, v+self.rng.gauss(0, self.params['lidar_stddev_m']))) if math.isfinite(v) else v for v in msg.ranges]
        self.scan.publish(msg)
        if self.robot:
            self.pending['scan'] = encode(msg)

    def on_odom(self, msg):
        p = msg.pose.pose
        raw = (p.position.x, p.position.y, yaw(p.orientation))
        if self.previous is None:
            self.x,self.y,self.a = raw
        else:
            dx,dy = raw[0]-self.previous[0], raw[1]-self.previous[1]
            local_x = math.cos(self.previous[2])*dx+math.sin(self.previous[2])*dy
            local_y = -math.sin(self.previous[2])*dx+math.cos(self.previous[2])*dy
            linear = self.params['odom_linear_scale'] if self.profile['imperfections'] else 1.
            angular = self.params['odom_yaw_scale'] if self.profile['imperfections'] else 1.
            self.x += linear*(math.cos(self.a)*local_x-math.sin(self.a)*local_y)
            self.y += linear*(math.sin(self.a)*local_x+math.cos(self.a)*local_y)
            self.a += angular*math.remainder(raw[2]-self.previous[2], 2*math.pi)
        self.previous = raw
        p.position.x,p.position.y = self.x,self.y
        p.orientation.x=p.orientation.y=0.
        p.orientation.z,p.orientation.w=math.sin(self.a/2),math.cos(self.a/2)
        if self.profile['imperfections']:
            msg.twist.twist.linear.x *= self.params['odom_linear_scale']
            msg.twist.twist.angular.z *= self.params['odom_yaw_scale']
        self.odom.publish(msg)
        t = TransformStamped()
        t.header = copy.deepcopy(msg.header)
        t.child_frame_id = msg.child_frame_id
        t.transform.translation.x,t.transform.translation.y,t.transform.translation.z=p.position.x,p.position.y,p.position.z
        t.transform.rotation = copy.deepcopy(p.orientation)
        self.tf.publish(TFMessage(transforms=[t]))
        if self.robot:
            self.pending['odom'] = encode(msg)
            self.tf_pending[t.child_frame_id] = t

    def on_tf(self, msg):
        transforms = [t for t in msg.transforms if t.child_frame_id != 'base_footprint']
        if transforms:
            self.tf.publish(TFMessage(transforms=transforms))
            self.tf_pending.update({t.child_frame_id: t for t in transforms})

    def on_static(self, msg):
        self.static = msg
        self.tf_static.publish(msg)

    def flush(self):
        if self.tf_pending:
            self.pending['tf'] = encode(TFMessage(transforms=list(self.tf_pending.values())))
            self.tf_pending.clear()
        if self.static is not None and time.monotonic()-self.last_static > 1:
            self.pending['tf_static'] = encode(self.static)
            self.last_static = time.monotonic()
        if self.pending:
            self.bundle.publish(String(data=json.dumps({'sent_wall_s': time.monotonic(), 'data': self.pending})))
            self.pending = {}


rclpy.init()
node=SensorAdapter()
try:
    rclpy.spin(node)
except KeyboardInterrupt:
    pass
finally:
    node.destroy_node()
    rclpy.try_shutdown()
