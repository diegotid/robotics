"""Summarize saved synthetic trials without ROS or simulator dependencies."""
import argparse
import json
import math
import statistics
import xml.etree.ElementTree as ET
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument('--landmarks', action='store_true', help='Print detailed route contact/pose landmarks')
parser.add_argument('runs', nargs='+', type=Path)
args = parser.parse_args()
rows = []
for directory in args.runs:
    for kind in ('yaw', 'route'):
        path = directory / (kind+'.json')
        if path.exists():
            data = json.loads(path.read_text())
            print(directory.name, kind, 'pass=', data['pass'], 'RTF=', data.get('rtf'), 'error=', data.get('error'))
            track = float(ET.parse(directory/'base.sdf').find(".//plugin[@name='gz::sim::systems::DiffDrive']/wheel_separation").text)
            support_z = float(ET.parse(directory/'base.urdf').find("joint[@name='front_caster_joint']/origin").get('xyz').split()[2])
            for row in data.get('yaw', []):
                row['configuration'] = (track, support_z)
                row['inferred_track'] = track/row['physical_to_odom']
                rows.append(row)
    trace = json.loads((directory/'trace.json').read_text())
    if not trace:
        continue
    for side in ('left', 'right'):
        lateral = []
        for row in trace:
            x, y, angle = row['truth']
            for contact in row.get('contacts', {}).get(side, []):
                for px, py, _ in contact['positions']:
                    lateral.append(-(px-x)*math.sin(angle)+(py-y)*math.cos(angle))
        if lateral:
            print(side, 'contact lateral m (min/mean/max)', min(lateral), statistics.mean(lateral), max(lateral))
    if args.landmarks and (directory/'route.json').exists():
        # One nearest sample per landmark, plus first physical yaw > 0.05 rad.
        for target in (0.50, 0.55, 0.60, 0.65, 0.70, 0.75, 0.80, 0.85, 0.90, 1.0, 1.1, 1.5, 2.1):
            row = min(trace, key=lambda r: abs(r['truth'][0]-target))
            roll, pitch = row['roll'], row['pitch']
            axle_z = math.sin(roll)*math.cos(pitch)
            body_up_z = math.cos(roll)*math.cos(pitch)
            lower_z = [row['z']+y*axle_z+.05*body_up_z-.05*math.sqrt(1-axle_z**2)-.01*abs(axle_z) for y in (.135, -.135)]
            print('landmark', target, 'wheel lower world z (left/right)', lower_z, json.dumps(row))
        veer = next((r for r in trace if abs(r['truth'][2]) > 0.05), None)
        print('first yaw > 0.05', json.dumps(veer))
if rows:
    for config, speed in sorted({(r['configuration'], abs(r['speed'])) for r in rows}):
        selected = [r for r in rows if abs(r['speed']) == speed and r['configuration'] == config]
        e = [r['error_percent'] for r in selected]
        print('yaw config (track/support joint z)', config, 'speed', speed, 'n=', len(e), 'mean %=', statistics.mean(e), 'SD pp=', statistics.stdev(e),
              'range %=', (min(e), max(e)), 'max absolute %=', max(map(abs,e)),
              'inferred track mean m=', statistics.mean(r['inferred_track'] for r in selected))
