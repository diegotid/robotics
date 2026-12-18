"""Generate synthetic corridor -> play corner, using only local primitives."""
from pathlib import Path
import xml.etree.ElementTree as ET

root = ET.Element('sdf', version='1.9')
world = ET.SubElement(root, 'world', name='corridor')
ET.SubElement(world, 'physics', name='realtime', type='ignored').append(ET.fromstring(
    '<max_step_size>0.001</max_step_size>'))
ET.SubElement(world.find('physics'), 'real_time_factor').text = '1'
for system in ('Physics', 'UserCommands', 'SceneBroadcaster', 'Sensors', 'Contact'):
    filename = {'SceneBroadcaster': 'scene-broadcaster', 'UserCommands': 'user-commands'}.get(system, system.lower())
    plugin = ET.SubElement(world, 'plugin', filename=f'gz-sim-{filename}-system', name=f'gz::sim::systems::{system}')
    if system == 'Sensors':
        ET.SubElement(plugin, 'render_engine').text = 'ogre2'
ET.SubElement(world, 'gravity').text = '0 0 -9.81'

def box(name, pose, size, color):
    model = ET.SubElement(world, 'model', name=name)
    ET.SubElement(model, 'static').text = 'true'
    ET.SubElement(model, 'pose').text = pose
    link = ET.SubElement(model, 'link', name='link')
    for kind in ('collision', 'visual'):
        element = ET.SubElement(link, kind, name=kind)
        ET.SubElement(ET.SubElement(ET.SubElement(element, 'geometry'), 'box'), 'size').text = size
        if kind == 'visual':
            mat = ET.SubElement(element, 'material')
            ET.SubElement(mat, 'ambient').text = color
            ET.SubElement(mat, 'diffuse').text = color

box('floor', '1 1 -0.05 0 0 0', '8 8 0.1', '0.6 0.6 0.6 1')
# Clear corridor x=-1..1.5, y=-0.6..0.6; corner x=1.5..3, y=-0.6..2.5.
for name, pose, size in (
    ('south', '1 -0.65 0.4 0 0 0', '4.2 0.1 0.8'),
    ('north_corridor', '0.2 0.65 0.4 0 0 0', '2.6 0.1 0.8'),
    ('west', '-1.05 0 0.4 0 0 0', '0.1 1.2 0.8'),
    ('east', '3.05 0.95 0.4 0 0 0', '0.1 3.1 0.8'),
    ('corner_west', '1.45 1.6 0.4 0 0 0', '0.1 1.8 0.8'),
    ('corner_north', '2.25 2.55 0.4 0 0 0', '1.6 0.1 0.8'),
):
    box(name, pose, size, '0.4 0.5 0.7 1')
box('obstacle', '2.1 2.0 0.2 0 0 0', '0.35 0.35 0.4', '0.8 0.2 0.1 1')
box('threshold', '0.8 0 0.0075 0 0 0', '0.08 1.2 0.015', '0.7 0.6 0.1 1')
# The 20 mm caster cannot climb the square 15 mm curb in the measured run.
# custom-base.md allows ramps; retain the threshold and add 150 mm approaches.
box('threshold_approach', '0.685 0 0.0065 0 -0.09966865 0', '0.15075 1.2 0.002', '0.7 0.6 0.1 1')
box('threshold_departure', '0.915 0 0.0065 0 0.09966865 0', '0.15075 1.2 0.002', '0.7 0.6 0.1 1')
ET.SubElement(world, 'include').extend([
    ET.fromstring('<uri>file:///results/base.sdf</uri>'),
    ET.fromstring('<pose>0 0 0.003 0 0 0</pose>'),
])
ET.indent(root)
Path('/results/corridor.sdf').write_text(ET.tostring(root, encoding='unicode'))
