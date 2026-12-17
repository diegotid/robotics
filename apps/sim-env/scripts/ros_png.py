#!/usr/bin/env python3
"""Save one ROS 2 message as a PNG, to look at what a simulated sensor produces. No image libraries.

  ros_png.py image /camera /results/camera.png     sensor_msgs/Image (rgb8 or mono8)
  ros_png.py scan  /lidar  /results/scan.png       sensor_msgs/LaserScan as a top-down plot (40 px per metre)

Prints one line of statistics. Exit 0 if a message arrived and (for images) the picture is not blank
and holds both a reddish and a bluish area (the two walls of the spike world), 1 otherwise.
"""

import argparse
import math
import struct
import sys
import zlib


def write_png(path, width, height, rgb):
    raw = b"".join(b"\x00" + bytes(rgb[y * width * 3:(y + 1) * width * 3]) for y in range(height))

    def chunk(tag, data):
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def image_to_rgb(msg):
    data = bytes(msg.data)
    if msg.encoding == "rgb8":
        return data
    if msg.encoding in ("mono8", "8UC1"):
        return b"".join(bytes((v, v, v)) for v in data)
    raise ValueError(f"unsupported encoding {msg.encoding!r}")


def scan_to_rgb(msg, size=400, px_per_m=40):
    canvas = bytearray(b"\xff" * (size * size * 3))
    cx = cy = size // 2

    def put(x, y, color, r=1):
        for dx in range(-r, r + 1):
            for dy in range(-r, r + 1):
                if 0 <= x + dx < size and 0 <= y + dy < size:
                    i = ((y + dy) * size + x + dx) * 3
                    canvas[i:i + 3] = bytes(color)

    for i, rng in enumerate(msg.ranges):
        if not math.isfinite(rng) or rng < msg.range_min or rng > msg.range_max:
            continue
        a = msg.angle_min + i * msg.angle_increment
        put(cx + int(rng * math.cos(a) * px_per_m), cy - int(rng * math.sin(a) * px_per_m), (0, 0, 0))
    put(cx, cy, (220, 0, 0), 3)  # the sensor; +x points right, +y points up
    return bytes(canvas), size, size


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("kind", choices=["image", "scan"])
    p.add_argument("topic")
    p.add_argument("out")
    p.add_argument("--timeout", type=float, default=30.0)
    a = p.parse_args()

    import rclpy
    from rclpy.qos import QoSProfile, ReliabilityPolicy
    from rosidl_runtime_py.utilities import get_message

    rclpy.init()
    node = rclpy.create_node("ros_png")
    cls = get_message("sensor_msgs/msg/Image" if a.kind == "image" else "sensor_msgs/msg/LaserScan")
    box = []
    node.create_subscription(cls, a.topic, box.append, QoSProfile(depth=1, reliability=ReliabilityPolicy.BEST_EFFORT))
    end = node.get_clock().now().nanoseconds + int(a.timeout * 1e9)
    while rclpy.ok() and not box and node.get_clock().now().nanoseconds < end:
        rclpy.spin_once(node, timeout_sec=0.2)
    rclpy.try_shutdown()
    if not box:
        print(f"no message on {a.topic} within {a.timeout:g} s")
        return 1

    msg = box[0]
    if a.kind == "image":
        rgb, w, h = image_to_rgb(msg), msg.width, msg.height
        px = [rgb[i:i + 3] for i in range(0, len(rgb), 3)]
        colors = len(set(px))
        red = sum(1 for r, g, b in px if r > g + 40 and r > b + 40)
        blue = sum(1 for r, g, b in px if b > r + 40 and b > g + 20)
        write_png(a.out, w, h, rgb)
        print(f"{w}x{h} {msg.encoding}  distinct colours {colors}  reddish px {red}  bluish px {blue}  -> {a.out}")
        return 0 if colors > 3 and red > 0 and blue > 0 else 1
    rgb, w, h = scan_to_rgb(msg)
    write_png(a.out, w, h, rgb)
    finite = sum(math.isfinite(r) for r in msg.ranges)
    print(f"{len(msg.ranges)} beams, {finite} finite  -> {a.out}")
    return 0 if finite else 1


if __name__ == "__main__":
    sys.exit(main())
