"""Generate opt-in runtime variants; never edit the nominal URDF/world or traces."""
import json
import hashlib
import os
from pathlib import Path
import xml.etree.ElementTree as ET
import yaml

name = os.environ.get('PHASE1_PROFILE', 'clean')
profile = json.loads(Path('/phase1/config/experiments.json').read_text())[name]
profile.update({'name': name, 'seed': int(os.environ.get('PHASE1_SEED', '1'))})
profile['gate'] = os.environ.get('PHASE1_GATE', 'off')
profile['clock_offset_s'] = float(os.environ.get('PHASE1_CLOCK_OFFSET_S', '0'))
profile['imperfection_parameters'] = json.loads(Path('/phase1/config/imperfections.json').read_text())
if profile['imperfections']:
    tree = ET.parse('/results/base.sdf')
    plugin = ET.SubElement(tree.find('model'), 'plugin', filename='gz-sim-wheel-slip-system', name='gz::sim::systems::WheelSlip')
    for side in ('left','right'):
        wheel = ET.SubElement(plugin, 'wheel', link_name=side+'_wheel')
        for tag,key in (('slip_compliance_longitudinal','slip_longitudinal'), ('slip_compliance_lateral','slip_lateral'), ('wheel_normal_force','wheel_normal_force_n')):
            ET.SubElement(wheel, tag).text = str(profile['imperfection_parameters'][key])
        ET.SubElement(wheel, 'wheel_radius').text = '.05'
    tree.write('/results/base.sdf')
bridge = yaml.safe_load(Path('/phase1/config/bridge.yaml').read_text())
if profile['imperfections'] or profile['link']:
    prefix = '/robot/raw' if profile['link'] else '/sim_raw'
    for entry in bridge:
        if entry['ros_topic_name'] in ('/scan', '/odom', '/tf'):
            entry['ros_topic_name'] = prefix+entry['ros_topic_name']
Path('/results/bridge.yaml').write_text(yaml.safe_dump(bridge, sort_keys=False))
profile['source_sha256'] = {name:hashlib.sha256(Path(path).read_bytes()).hexdigest() for name,path in [('nominal_urdf','/phase1/urdf/base.urdf.xacro'),('nav2_parameters','/phase1/config/nav2.yaml'),('replay_tool','/opt/replay/link_replay.py')]}
if profile.get('trace'):
    profile['trace_sha256'] = hashlib.sha256(Path('/traces/'+profile['trace']).read_bytes()).hexdigest()
Path('/results/experiment.json').write_text(json.dumps(profile, indent=2)+'\n')

if profile['link']:
    nav=yaml.safe_load(Path('/phase1/config/nav2.yaml').read_text())
    monitor=nav['collision_monitor']['ros__parameters']
    monitor.update({'cmd_vel_in_topic':'/robot/cmd_vel_remote', 'cmd_vel_out_topic':'/cmd_vel_nav',
                    'state_topic':'/collision_monitor_state'})
    monitor['scan']['topic']='/robot/scan'
    Path('/results/robot-monitor.json').write_text(json.dumps(monitor))
