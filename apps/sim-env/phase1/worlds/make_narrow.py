"""Synthetic primitives and an analytic occupancy map; no household layout.

Only passage widths and upward edge heights constrain this arbitrary fixture.
The map rasterizes wall collisions at lidar height; it is not a SLAM result.
"""
import json
import math
import os
import sys
from pathlib import Path
import xml.etree.ElementTree as ET
import yaml

WIDTHS = (.40, .65, .75, .65, .95, .95, 1.20, 1.40, 1.40)
LENGTHS = (.8, .6, .6, .7, .6, .8, .8)
EDGES = ((.8, .007), (4.0, .005))
CENTER = -.85
GOAL = (CENTER, 4.9, math.pi/2)


def generate(mode):
    root = ET.Element('sdf', version='1.9')
    world = ET.SubElement(root, 'world', name='narrow')
    physics = ET.SubElement(world, 'physics', name='realtime', type='ignored')
    ET.SubElement(physics, 'max_step_size').text = '.001'
    ET.SubElement(physics, 'real_time_factor').text = '1'
    ET.SubElement(world, 'gravity').text = '0 0 -9.81'
    for system in ('Physics', 'UserCommands', 'SceneBroadcaster', 'Sensors', 'Contact'):
        filename = {'SceneBroadcaster':'scene-broadcaster', 'UserCommands':'user-commands'}.get(system, system.lower())
        plugin = ET.SubElement(world, 'plugin', filename=f'gz-sim-{filename}-system', name=f'gz::sim::systems::{system}')
        if system == 'Sensors':
            ET.SubElement(plugin, 'render_engine').text = 'ogre2'
    walls = []

    def box(name, x, y, z, dx, dy, dz, wall=False):
        model = ET.SubElement(world, 'model', name=name)
        ET.SubElement(model, 'static').text = 'true'
        ET.SubElement(model, 'pose').text = f'{x} {y} {z} 0 0 0'
        link = ET.SubElement(model, 'link', name='link')
        for kind in ('collision', 'visual'):
            element = ET.SubElement(link, kind, name=kind)
            ET.SubElement(ET.SubElement(ET.SubElement(element, 'geometry'), 'box'), 'size').text = f'{dx} {dy} {dz}'
        if wall:
            walls.append([x-dx/2, y-dy/2, x+dx/2, y+dy/2])

    def wall(name, x0, y0, x1, y1):
        box(name, (x0+x1)/2, (y0+y1)/2, .4, x1-x0, y1-y0, .8, True)

    box('floor', 0, 2, -.05, 8, 10, .1)
    half = WIDTHS[0]/2
    for sign in (-1, 1):
        y = sign*(half+.05)
        box(f'bay_side_{sign}', .0875, y, .4, 1.225, .1, .8, True)
    wall('bay_end', .7, -.3, .8, .3)
    turn_half = WIDTHS[1]/2
    wall('turn_outer', CENTER-turn_half-.1, -.4, CENTER-turn_half, .4)
    wall('turn_end', CENTER-turn_half-.1, -.5, CENTER+turn_half+.1, -.4)
    wall('turn_inner_lower', CENTER+turn_half, -.4, CENTER+turn_half+.1, -half)
    wall('turn_inner_upper', CENTER+turn_half, half, CENTER+turn_half+.1, .4)
    y = .4
    sections = []
    for index, (width, length) in enumerate(zip(WIDTHS[2:], LENGTHS), 2):
        sections.append({'index':index,'y0':y,'y1':y+length,'width':width})
        for side in (-1, 1):
            x = CENTER+side*(width/2+.05)
            box(f'passage_{index}_side_{side}', x, y+length/2, .4, .1, length, .8, True)
        if index > 2:
            # Close width transitions outside the smaller clear opening.
            previous = WIDTHS[index-1]
            for side in (-1, 1):
                lo, hi = sorted((previous/2, width/2))
                if hi > lo:
                    box(f'joint_{index}_{side}', CENTER+side*(lo+hi)/2, y, .4, hi-lo, .1, .8, True)
        y += length
    wall('route_end', CENTER-WIDTHS[-1]/2-.1, y, CENTER+WIDTHS[-1]/2+.1, y+.1)
    # Flat raised rigid surfaces after each square edge, no downward transitions.
    for i, (start, height) in enumerate(EDGES):
        box(f'edge_surface_{i}', CENTER, (start+y)/2, height/2+sum(h for _,h in EDGES[:i]),
            2., y-start, height)
    spawn = (CENTER, .45, math.pi/2) if mode == 'narrow-edge' else (0.,0.,0.)
    include = ET.SubElement(world, 'include')
    ET.SubElement(include, 'uri').text = 'file:///results/base.sdf'
    ET.SubElement(include, 'pose').text = f'{spawn[0]} {spawn[1]} .003 0 0 {spawn[2]}'
    ET.indent(root)
    Path('/results/narrow.sdf').write_text(ET.tostring(root, encoding='unicode'))
    metadata = {'sections':sections, 'edges':EDGES, 'walls':walls,'spawn':spawn,'goal':GOAL,
                'support_radius':float(os.environ.get('PHASE1_SUPPORT_RADIUS','.02')),
                'bay':{'exit_x':-.525,'half_width':half},
                'turn':{'center_x':CENTER,'left_x':CENTER-turn_half,'right_x':CENTER+turn_half},
                'tuning':os.environ.get('PHASE1_NARROW_TUNING','nominal')}
    Path('/results/narrow-world.json').write_text(json.dumps(metadata,indent=2)+'\n')
    bridge = yaml.safe_load(Path('/results/bridge.yaml').read_text())
    for entry in bridge:
        entry['gz_topic_name'] = entry['gz_topic_name'].replace('/world/corridor/', '/world/narrow/')
    Path('/results/bridge.yaml').write_text(yaml.safe_dump(bridge,sort_keys=False))
    nav = yaml.safe_load(Path('/phase1/config/nav2.yaml').read_text())
    tuning = metadata['tuning']
    variants = {
        'nominal': {},
        'front28': {'front':.28},
        'front27-radius16': {'front':.27,'radius':.16},
        'front27-inflation39': {'front':.27,'inflation':.39},
        'front28-grid25': {'front':.28,'grid':.025},
        'front28-grid10': {'front':.28,'grid':.01},
        'front28-grid15': {'front':.28,'grid':.015},
        'front28-grid20-padding0': {'front':.28,'grid':.02,'padding':0.},
        'front28-grid20-padding0-range35': {'front':.28,'grid':.02,'padding':0.,'range':3.5},
        'front25-grid15-range35': {'front':.25,'grid':.015,'range':3.5},
        'front35-grid15': {'front':.35,'grid':.015},
        'front34-grid15': {'front':.34,'grid':.015},
    }
    if tuning not in variants:raise ValueError('Unknown narrow tuning: '+tuning)
    selected=variants[tuning]
    if 'front' in selected:
        front=selected['front']
        nav['collision_monitor']['ros__parameters']['StopFront']['points']=str([[-.18,-.19],[front,-.19],[front,.19],[-.18,.19]])
    for name in ('local_costmap','global_costmap'):
        params=nav[name][name]['ros__parameters']
        for key,target in (('radius','robot_radius'),('grid','resolution'),('padding','footprint_padding')):
            if key in selected:params[target]=selected[key]
        if 'inflation' in selected:params['inflation_layer']['inflation_radius']=selected['inflation']
    if 'range' in selected:
        nav['global_costmap']['global_costmap']['ros__parameters']['obstacle_layer']['scan']['obstacle_max_range']=selected['range']
    Path('/results/nav2.yaml').write_text(yaml.safe_dump(nav,sort_keys=False))
    # Same resolution as the nominal costmaps; conservative occupied-cell overlap.
    resolution=selected.get('grid',.05)
    x0,y0=-2.,-1.
    nx,ny=round(3.5/resolution),round(7/resolution)
    pixels=[]
    for row in reversed(range(ny)):
        for col in range(nx):
            xl,yl=x0+col*resolution,y0+row*resolution
            occupied=any(xl < b[2]-1e-9 and xl+resolution > b[0]+1e-9 and yl < b[3]-1e-9 and yl+resolution > b[1]+1e-9 for b in walls)
            pixels.append(0 if occupied else 254)
    Path('/results/map.pgm').write_bytes(f'P5\n{nx} {ny}\n255\n'.encode()+bytes(pixels))
    Path('/results/map.yaml').write_text(yaml.safe_dump({'image':'map.pgm','resolution':resolution,'origin':[x0,y0,0.],
        'negate':0,'occupied_thresh':.65,'free_thresh':.25}))


if __name__ == '__main__':
    generate(sys.argv[1])
