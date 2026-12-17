#!/usr/bin/env python3
"""Write a variant of the throwaway spike world to stdout.

  make_world.py empty                    no sensors system, no sensors (physics only)
  make_world.py lidar [--engine ogre2]   one gpu_lidar, 360 samples, 10 Hz (LD19-like)
  make_world.py lidar_camera             the lidar plus a 320x240 camera at 10 Hz (to get an image)

The render engine is ogre2 by default; `ogre` is the fallback tried by gz-headless.sh.
"""

import argparse
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def drop(text: str, block: str) -> str:
    return re.sub(rf"\s*<!--{block}_BEGIN-->.*?<!--{block}_END-->", "", text, flags=re.S)


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("variant", choices=["empty", "lidar", "lidar_camera"])
    p.add_argument("--engine", default="ogre2", choices=["ogre2", "ogre"])
    p.add_argument("--samples", type=int, default=360)
    p.add_argument("--rtf", type=float, default=1.0,
                   help="target real-time factor (1 = real time; 10 = run as fast as possible up to 10x, "
                        "to measure the headroom)")
    args = p.parse_args()

    with open(os.path.join(HERE, "spike_world.sdf.in")) as f:
        text = f.read()
    if args.variant == "empty":
        text = drop(drop(drop(text, "SENSORS"), "LIDAR"), "CAMERA")
    elif args.variant == "lidar":
        text = drop(text, "CAMERA")
    text = re.sub(r"<!--(SENSORS|LIDAR|CAMERA)_(BEGIN|END)-->\s*", "", text)
    text = (text.replace("@RENDER_ENGINE@", args.engine).replace("@LIDAR_SAMPLES@", str(args.samples))
            .replace("@RTF@", str(args.rtf)))
    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
