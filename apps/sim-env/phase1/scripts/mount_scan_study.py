"""Capture real Gazebo gpu_lidar scans in controlled optical fixtures.

Each room has four opaque reference walls, 4 m from the optical origin. Robot
geometry comes from the expanded URDF, with only the opaque lidar placeholder
removed: its real optical aperture is unknown. Matched 1 mm near-clip probes
expose rendering/minimum-range blind spots; they are not usable STL-06N scans.
No sector masking is applied. Static fixtures make no real-time performance claim.
"""
import argparse
import copy
import json
import math
import os
from pathlib import Path
import subprocess
import threading
import time
import xml.etree.ElementTree as ET

from mount_geometry import apply, variants


def value(parent, tag, text):
    child = ET.SubElement(parent, tag)
    child.text = str(text)
    return child


def add_box(world, name, xyz, size):
    model = ET.SubElement(world, 'model', name=name)
    value(model, 'static', 'true')
    value(model, 'pose', ' '.join(map(str, (*xyz, 0, 0, 0))))
    link = ET.SubElement(model, 'link', name='link')
    for kind in ('visual', 'collision'):
        item = ET.SubElement(link, kind, name=kind)
        value(ET.SubElement(ET.SubElement(item, 'geometry'), 'box'), 'size', ' '.join(map(str, size)))


def model_for(urdf, config, folder, name):
    root = copy.deepcopy(urdf)
    if not config.get('retained'):
        # The closed-chassis negative control deliberately leaves the nominal body.
        closed = config.get('closed_control')
        c = copy.deepcopy(config)
        if closed:
            c['open_band_m'] = [c['optical_height_m']-.005, c['optical_height_m']+.005]
        apply(root, c)
        if closed:
            base = root.find("link[@name='base_link']")
            for tag in ('visual', 'collision'):
                for item in list(base.findall(tag)):
                    if item.get('name', '').startswith(('lower_body', 'upper_body')):
                        base.remove(item)
                base.append(copy.deepcopy(urdf.find(f"link[@name='base_link']/{tag}")))
    path = folder/(name+'.urdf')
    path.write_text(ET.tostring(root, encoding='unicode'))
    output = subprocess.run(['gz','sdf','-p',str(path)], check=True, capture_output=True, text=True)
    (folder/(name+'-conversion.log')).write_text(output.stderr)
    model = ET.fromstring(output.stdout).find('model')
    model.set('name', name)
    for plugin in list(model.findall('plugin')):
        model.remove(plugin)
    for link in model.findall('link'):
        for item in list(link):
            if item.tag == 'sensor' and item.get('type') != 'gpu_lidar':
                link.remove(item)
            if item.tag in ('visual','collision') and 'lidar_link' in item.get('name',''):
                link.remove(item)
    value(model, 'static', 'true')
    return model


def narrow_template(out):
    import runpy
    (out/'bridge.yaml').write_text(Path('/phase1/config/bridge.yaml').read_text())
    namespace = runpy.run_path('/phase1/worlds/make_narrow.py')
    namespace['generate']('narrow-nav')
    root = ET.parse(out/'narrow.sdf').getroot()
    return [m for m in root.find('world').findall('model')]


def make_cases():
    cases = []
    for name, config in variants():
        if name == 'h150_solid':
            config['closed_control'] = True
        if name == 'retained210':
            config['retained'] = True
        for probe in (False, True):
            c = copy.deepcopy(config)
            if probe:
                c['minimum_range_m'] = .001
                c.pop('retained', None)
            cases.append({'name':name+('_probe' if probe else ''), 'config':c,
                          'base_case':name, 'probe':probe, 'kind':'robot'})
    config = variants()[9][1]
    for height in (.150,.190,.195,.200,.210):
        c = copy.deepcopy(config)
        c.update(optical_height_m=height, open_band_m=[height-.005,height+.005])
        cases.append({'name':f'reference{round(height*1000)}', 'config':c,'kind':'reference'})
        cases.append({'name':f'obstacles{round(height*1000)}', 'config':c,'kind':'obstacles'})
    # Exact retained synthetic fixture, sampled statically; no navigation claim.
    positions = [('bay',0,0,0), ('turn',-.85,0,90)]
    import runpy
    data = runpy.run_path('/phase1/worlds/make_narrow.py')
    y = .4
    for i, (width, length) in enumerate(zip(data['WIDTHS'][2:], data['LENGTHS']), 2):
        positions.append((f'passage{i}',-.85,y+length/2,90))
        y += length
    for pose, x, y, yaw in positions:
        for variant in ('reference', 'retained210', 'selected0', 'selectedm20', 'selectedp20'):
            c = copy.deepcopy(config)
            if variant == 'retained210':
                c.update(optical_height_m=.21, open_band_m=[.205,.215], pillars=[], cables=[], minimum_range_m=.08, retained=True)
            else:
                c.update(optical_height_m=.19,open_band_m=[.185,.195], head_tilt_deg={'selectedm20':-20,'selectedp20':20}.get(variant,0))
            cases.append({'name':f'narrow_{pose}_{variant}', 'config':c,
                          'kind':'reference' if variant=='reference' else 'robot',
                          'narrow_pose':[x,y,yaw], 'pose_name':pose, 'variant':variant})
    return cases


def fixture(urdf, cases, folder, narrow_models):
    root = ET.Element('sdf', version='1.9')
    world = ET.SubElement(root, 'world', name='mount_study')
    physics = ET.SubElement(world, 'physics', name='realtime', type='ignored')
    value(physics, 'max_step_size', .001)
    value(physics, 'real_time_factor', 1)
    value(world, 'gravity', '0 0 0')
    for system, filename in (('Physics','physics'),('Sensors','sensors'),('SceneBroadcaster','scene-broadcaster')):
        plugin = ET.SubElement(world, 'plugin', filename=f'gz-sim-{filename}-system', name=f'gz::sim::systems::{system}')
        if system == 'Sensors':
            value(plugin, 'render_engine', 'ogre2')
    for index, case in enumerate(cases):
        name = case['name'].replace('+','p').replace('-','m')
        case['topic'] = '/mount/'+name
        model = model_for(urdf, case['config'], folder, name)
        for link in model.findall('link'):
            for item in list(link):
                if case['kind'] != 'robot' and item.tag in ('visual','collision'):
                    link.remove(item)
        sensor = model.find('.//sensor')
        sensor.find('topic').text = case['topic']
        sensor.find('lidar/range/min').text = str(case['config']['minimum_range_m'])
        if 'narrow_pose' in case:
            x, y, yaw = case['narrow_pose']
            # Static optical pose follows the local raised floor, without pitch.
            floor_z = sum(height for start,height in ((.8,.007),(4,.005)) if y>start)
            value(model, 'pose', f'{index*100+x} {y} {floor_z} 0 0 {math.radians(yaw)}')
            world.append(model)
            for source in narrow_models:
                wall = copy.deepcopy(source)
                wall.set('name',name+'_'+wall.get('name'))
                pose = list(map(float,wall.findtext('pose').split()))
                pose[0] += index*100
                wall.find('pose').text = ' '.join(map(str,pose))
                world.append(wall)
            continue
        value(model, 'pose', f'{index*100} 0 0 0 0 0')
        world.append(model)
        cx = index*100+.09
        for suffix, xyz, size in (
            ('west',(cx-4.05,0,.5),(.1,8.2,1)),
            ('east',(cx+4.05,0,.5),(.1,8.2,1)),
            ('north',(cx,4.05,.5),(8.2,.1,1)),
            ('south',(cx,-4.05,.5),(8.2,.1,1)),
        ):
            add_box(world, name+'_'+suffix, xyz, size)
        if case['kind'] == 'obstacles':
            heights = [.007,.015,.05,.10,.15,.18,.185,.19,.195,.20,.21,.23]
            case['obstacles'] = []
            for i, height in enumerate(heights):
                angle = math.radians(-165+i*30)
                add_box(world, name+f'_target{i}', (cx+math.cos(angle),math.sin(angle),height/2),(.12,.12,height))
                case['obstacles'].append({'height_m':height,'bearing_deg':math.degrees(angle)})
    ET.indent(root)
    path = folder/'fixture.sdf'
    path.write_text(ET.tostring(root, encoding='unicode'))
    return path


def capture(cases, path, folder):
    from gz.transport13 import Node
    from gz.msgs10.laserscan_pb2 import LaserScan
    node = Node()
    scans = {c['name']:[] for c in cases}
    lock = threading.Lock()

    def callback(name, msg):
        with lock:
            if len(scans[name]) < 6:
                def finite(v):
                    return float(v) if math.isfinite(v) else ('nan' if math.isnan(v) else ('inf' if v>0 else '-inf'))
                scans[name].append({'stamp_s':msg.header.stamp.sec+msg.header.stamp.nsec/1e9,
                    'angle_min':msg.angle_min,'angle_max':msg.angle_max,'angle_step':msg.angle_step,
                    'range_min':msg.range_min,'range_max':msg.range_max,'count':msg.count,
                    'ranges':[finite(v) for v in msg.ranges]})
    for case in cases:
        assert node.subscribe(LaserScan,case['topic'],lambda msg,n=case['name']:callback(n,msg))
    env = {**os.environ,'LIBGL_ALWAYS_SOFTWARE':'1','EGL_PLATFORM':'surfaceless'}
    with (folder/'gazebo.log').open('x') as log:
        process = subprocess.Popen(['gz','sim','-s','-r','--headless-rendering',str(path)],env=env,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
        try:
            deadline = time.monotonic()+120
            while min(map(len,scans.values())) < 6:
                assert process.poll() is None, 'Gazebo exited'
                assert time.monotonic()<deadline, 'Missing scans: '+str({n:len(s) for n,s in scans.items()})
                time.sleep(.1)
        finally:
            import signal
            os.killpg(process.pid, signal.SIGINT)
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid,signal.SIGKILL)
                process.wait()
            (folder/'raw-scans.json').write_text(json.dumps(scans,indent=2,allow_nan=False)+'\n')
    (folder/'cases.json').write_text(json.dumps(cases,indent=2)+'\n')
    print(json.dumps({'batch':folder.name,'cases':len(cases),'frames_each':min(map(len,scans.values()))}),flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pilot', action='store_true')
    args = parser.parse_args()
    out = Path('/results')
    subprocess.run(['xacro','/phase1/urdf/base.urdf.xacro'],stdout=(out/'source.urdf').open('w'),check=True)
    urdf = ET.parse(out/'source.urdf').getroot()
    cases = make_cases()
    narrow_models = narrow_template(out)
    if args.pilot:
        cases = [c for c in cases if c['name'] in ('retained210','h150_solid','h150_solid_probe','h190_t+0','h190_t+0_probe','h190_near20','h190_near20_min1','reference190')]
    for i in range(0,len(cases),8):
        batch = cases[i:i+8]
        folder = out/f'batch{i//8:02}'
        folder.mkdir()
        path = fixture(urdf,batch,folder,narrow_models)
        capture(batch,path,folder)


if __name__ == '__main__':
    main()
