"""Separate measured visibility, diagnostic near-clip probes and analytical limits."""
import argparse
import json
import math
from pathlib import Path

# [H] Measurement comparison tolerance: 10 mm exceeds primitive-rendering error
# and floating-point translation error, while robot returns are ~3.8 m nearer.
RANGE_TOLERANCE_M = .01


def number(v):
    return float(v)


def sectors(mask, scan):
    n = len(mask)
    # Full-circle Gazebo scans duplicate the -pi/+pi direction. Count it once
    # for angular coverage, while keeping all 360 raw samples in sample metrics.
    if abs(scan['angle_max']-scan['angle_min']-2*math.pi) < 1e-5:
        mask = mask[:-1]
        n -= 1
    step = math.degrees(scan['angle_step'])
    if not any(mask):
        return []
    if all(mask):
        return [{'start_deg':-180,'end_deg':180,'width_deg':360,'wraps':False}]
    starts = [i for i in range(n) if mask[i] and not mask[(i-1)%n]]
    rows = []
    for i in starts:
        size = 1
        while mask[(i+size)%n]:
            size += 1
        start = math.degrees(scan['angle_min'])+(i-.5)*step
        start = (start+180)%360-180
        end = (start+size*step+180)%360-180
        rows.append({'start_deg':start,'end_deg':end,'width_deg':size*step,'wraps':end<start})
    return rows


def compare(scan, reference):
    values = list(map(number,scan['ranges']))
    refs = list(map(number,reference['ranges']))
    assert len(values)==len(refs)==360
    assert all(math.isfinite(v) and scan['range_min']<=v<12 for v in refs), 'Invalid reference: cannot infer visibility'
    invalid = [not math.isfinite(v) or v<scan['range_min'] or v>scan['range_max'] for v in values]
    blocked = [bad or abs(v-r)>RANGE_TOLERANCE_M for v,r,bad in zip(values,refs,invalid)]
    sec = sectors(blocked,scan)
    return {'blocked_samples':sum(blocked),'sample_percent':sum(blocked)/len(values)*100,
            'invalid_samples':sum(invalid),'sectors':sec,'sector_count':len(sec),
            'angular_percent':sum(s['width_deg'] for s in sec)/360*100,
            'minimum_finite_range_m':min((v for v in values if math.isfinite(v)),default=None),
            'blocked_indices':[i for i,b in enumerate(blocked) if b]}


def analyze(out):
    data = {}
    for folder in sorted((out/'scans').glob('batch*')):
        raw = json.loads((folder/'raw-scans.json').read_text())
        for case in json.loads((folder/'cases.json').read_text()):
            frames = raw[case['name']]
            assert len(frames)>=6
            data[case['name']] = (case, frames)
    rows = []
    for name,(case,frames) in data.items():
        if 'narrow_pose' in case:
            refname = f"narrow_{case['pose_name']}_reference"
        else:
            refname = f"reference{round(case['config']['optical_height_m']*1000)}"
        reference = data[refname][1][-1]
        comparisons = [compare(frame,reference) for frame in frames[1:]]
        row = {**case, **comparisons[-1], 'frames_analyzed':len(comparisons),
               'frame_blocked_samples':[c['blocked_samples'] for c in comparisons],
               'stable_indices':all(c['blocked_indices']==comparisons[-1]['blocked_indices'] for c in comparisons)}
        if case['kind']=='obstacles':
            for target in row['obstacles']:
                indices = [i for i in range(360) if abs(math.remainder(math.degrees(reference['angle_min']+i*reference['angle_step'])-target['bearing_deg'],360))<2]
                target['central_beams']=indices
                target['detected_beams']=sum(i in row['blocked_indices'] for i in indices)
                target['analytical_intersection']=target['height_m']>=case['config']['optical_height_m']
        rows.append(row)
    summary = {'measurement_tolerance_m_H':RANGE_TOLERANCE_M,'rows':rows,
        'analytical_head_lowest_m_at_20deg':.224-.004*math.cos(math.radians(20))-.060*math.sin(math.radians(20)),
        'warning':'The closed h150 control is optically impossible despite apparent Gazebo visibility. Inside-solid/backface and near-clip rendering are not hardware optics.'}
    (out/'scan-summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    for height in (150,190,195,200,210):
        sample = [r for r in rows if r.get('base_case','').startswith(f'h{height}_t') and not r['probe']]
        print(height,[(r['config']['head_tilt_deg'],r['blocked_samples'],round(r['angular_percent'],3),r['sector_count'],r['invalid_samples']) for r in sample])
    for row in rows:
        if row.get('base_case','').startswith(('h190_','h150_solid','retained')) and '_t' not in row.get('base_case',''):
            print(row['name'],row['blocked_samples'],row['sectors'])
    return summary


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('results',type=Path)
    analyze(parser.parse_args().results)
