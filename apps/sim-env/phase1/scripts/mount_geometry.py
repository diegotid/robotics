"""Opt-in optical envelope, in metres in base_footprint coordinates.

Mass allocations are retained, including supports/cables in the chassis budget.
This is not a sensor CAD model or a structural analysis. The optical-centre
position cannot be inferred from the candidate's external dimensions.
"""
import argparse
import copy
import json
import math
from pathlib import Path
import xml.etree.ElementTree as ET


def primitive(link, name, xyz, radius, length):
    for kind in ('visual', 'collision'):
        item = ET.SubElement(link, kind, name=f'{name}_{kind}')
        ET.SubElement(item, 'origin', xyz=' '.join(map(str, xyz)))
        ET.SubElement(ET.SubElement(item, 'geometry'), 'cylinder',
                      radius=str(radius), length=str(length))


def apply(root, config):
    """Modify an expanded URDF only; the original xacro remains untouched."""
    h = config['optical_height_m']
    low, high = config['open_band_m']
    assert 0.06 < low < h < high < .224
    assert abs(config['head_tilt_deg']) <= 20
    assert 0 < config['minimum_range_m'] <= .08
    base = root.find("link[@name='base_link']")
    # A low-band option explicitly removes chassis material; no silent clearance.
    if low < .18:
        for kind in ('visual', 'collision'):
            base.remove(base.find(kind))
        for name, a, b in (('lower_body', .06, min(low, .18)),
                           ('upper_body', max(high, .06), .18)):
            if b > a:
                primitive(base, name, (0, 0, (a+b)/2-.12), .125, b-a)
    root.find("joint[@name='lidar_joint']/origin").set('xyz', f'.09 0 {h-.12}')
    tilt = math.radians(config['head_tilt_deg'])
    px, py, pz = config['head_pivot_m']
    # The retained placeholder spans 220--400 mm at zero tilt, pivot at 224 mm.
    offset = .310-pz
    joint = root.find("joint[@name='head_joint']/origin")
    joint.set('xyz', f'{px+math.sin(tilt)*offset} {py} {pz+math.cos(tilt)*offset-.12}')
    joint.set('rpy', f'0 {tilt} 0')
    for group in ('pillars', 'cables'):
        for i, item in enumerate(config[group]):
            x, y = item['xy_m']
            assert item['width_m'] > 0 and math.hypot(x, y)+item['width_m']/2 < .125
            primitive(base, f'{group}_{i}', (x, y, (.18+pz)/2-.12),
                      item['width_m']/2, pz-.18)
    root.find('.//sensor/lidar/range/min').text = str(config['minimum_range_m'])
    root.find(".//sensor[@name='lidar']/topic").text = '/mount/raw_scan'
    return root


def variants():
    """Discrete tilt sweep plus cable/width/near-field controls."""
    config = json.loads((Path(__file__).resolve().parents[1]/'config/lidar-mount-study.json').read_text())
    rows = []
    for height in (.150, .190, .195, .200, .210):
        for tilt in range(-20, 21, 5):
            c = copy.deepcopy(config)
            c.update(optical_height_m=height, open_band_m=[height-.005, height+.005], head_tilt_deg=tilt)
            rows.append((f'h{round(height*1000)}_t{tilt:+d}', c))
    for name, changes in (
        ('retained210', {'optical_height_m':.210, 'open_band_m':[.205,.215],
                         'pillars':[], 'cables':[], 'minimum_range_m':.08}),
        ('h190_no_cables', {'cables':[]}),
        ('h190_w14', {'cables':[{'xy_m':p['xy_m'], 'width_m':.014} for p in config['pillars']]}),
        ('h190_loose_bundle', {'cables':[{'xy_m':[-.025,0], 'width_m':.020}]}),
        ('h190_near20', {'cables':[{'xy_m':[.065,0], 'width_m':.010}]}),
        ('h190_near20_min1', {'minimum_range_m':.001,
                            'cables':[{'xy_m':[.065,0], 'width_m':.010}]}),
        ('h150_solid', {'optical_height_m':.150, 'open_band_m':[.185,.195]}),
    ):
        c = copy.deepcopy(config)
        c.update(changes)
        rows.append((name, c))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('config', type=Path)
    parser.add_argument('urdf', type=Path)
    args = parser.parse_args()
    root = apply(ET.parse(args.urdf).getroot(), json.loads(args.config.read_text()))
    ET.indent(root)
    args.urdf.write_text(ET.tostring(root, encoding='unicode')+'\n')


if __name__ == '__main__':
    main()
