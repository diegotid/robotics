"""Recompute narrow-fixture clearances from the actual experimental URDF.

Legacy narrow-test bounds contain a hard-coded 210 mm sensor pose. This separate
conservative projected-AABB audit uses every configured collision primitive and
sampled 3D attitude, preserving the original test and its report unchanged.
"""
import argparse
import json
import math
from pathlib import Path
import xml.etree.ElementTree as ET


def mul(a,b):
    return [[sum(a[i][k]*b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def rotate(a,v):
    return [sum(x*y for x,y in zip(row,v)) for row in a]


def rotation(roll,pitch,yaw):
    c,s=math.cos,math.sin
    return mul(mul([[c(yaw),-s(yaw),0],[s(yaw),c(yaw),0],[0,0,1]],
                   [[c(pitch),0,s(pitch)],[0,1,0],[-s(pitch),0,c(pitch)]]),
               [[1,0,0],[0,c(roll),-s(roll)],[0,s(roll),c(roll)]])


def origin(element):
    if element is None:
        return [0,0,0],rotation(0,0,0)
    return list(map(float,element.get('xyz','0 0 0').split())),rotation(*map(float,element.get('rpy','0 0 0').split()))


def shapes(path):
    root=ET.parse(path).getroot()
    poses={'base_footprint':([0,0,0],rotation(0,0,0))}
    pending=list(root.findall('joint'))
    while pending:
        before=len(pending)
        for joint in list(pending):
            parent=joint.find('parent').get('link')
            if parent not in poses:
                continue
            p,r=poses[parent]
            xyz,rot=origin(joint.find('origin'))
            poses[joint.find('child').get('link')]=([a+b for a,b in zip(p,rotate(r,xyz))],mul(r,rot))
            pending.remove(joint)
        assert len(pending)<before,'Disconnected model'
    result=[]
    for link in root.findall('link'):
        p,r=poses[link.get('name')]
        for item in link.findall('collision'):
            xyz,rot=origin(item.find('origin'))
            center=[a+b for a,b in zip(p,rotate(r,xyz))]
            rr=mul(r,rot)
            axis=rotate(rr,[0,0,1])
            geo=item.find('geometry')[0]
            assert geo.tag in ('cylinder','sphere'),geo.tag
            result.append((center,axis,float(geo.get('radius')),
                           float(geo.get('length'))/2 if geo.tag=='cylinder' else None))
    return result


def bounds(row,primitives):
    x,y,z,w=row['quaternion']
    rows=((1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)),
          (2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)))
    limits=[]
    for index,r in enumerate(rows):
        endpoints=[]
        for center,axis,rad,half in primitives:
            middle=sum(a*b for a,b in zip(r,center))
            dot=sum(a*b for a,b in zip(r,axis))
            extent=rad if half is None else half*abs(dot)+rad*math.sqrt(max(0,1-dot*dot))
            endpoints.extend((middle-extent,middle+extent))
        limits.append((row['truth'][index]+min(endpoints),row['truth'][index]+max(endpoints)))
    return limits


def audit(folder):
    report=json.loads((folder/'narrow.json').read_text())
    trace=json.loads((folder/'trace.json').read_text())
    primitive=shapes(folder/'base.urdf')
    boxes=[bounds(row,primitive) for row in trace if 'quaternion' in row]
    margin=min(math.hypot(max(wall[0]-box[0][1],0,box[0][0]-wall[2]),
                          max(wall[1]-box[1][1],0,box[1][0]-wall[3]))
               for box in boxes for wall in report['world']['walls'])
    result={'collision_primitives':len(primitive),'attitude_samples':len(boxes),
            'conservative_sampled_aabb_margin_m':margin,'positive_clearance':margin>0,
            'limitation':'Sampled projected AABBs; not continuous-time contact or structural proof.'}
    path=folder/'mount-clearance.json'
    with path.open('x') as out:
        out.write(json.dumps(result,indent=2)+'\n')
    print(folder.name,json.dumps(result))
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folders',type=Path,nargs='+')
    for folder in parser.parse_args().folders:
        audit(folder)
