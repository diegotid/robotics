"""Derive reviewable matrix tables from completed ground-truth reports only."""
import json
import statistics as st
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT/'results'
CLEAN = ['startup-1','startup-repeat-1','startup-repeat-2','startup-repeat-3','startup-confirm']
CASES = ['link50','link100','link200','baseline','bad','stall','outage1','outage2','outage5']

def load(label):
    folder = RESULTS/label
    source = next((folder/(s+'.json') for s in ('navigate','obstacle') if (folder/(s+'.json')).exists()),None)
    if source is None:
        return None
    r = json.loads(source.read_text())
    out = {'run':label,'pass':r['pass'],'error':r.get('error'), 'accepted':r.get('goal_accepted'),
           'goal_m':r.get('goal_distance_m'),'heading_rad':r.get('goal_heading_error_rad'),
           'time_s':r.get('navigation_wall_end_s',0)-r.get('navigation_wall_start_s',0),
           'rtf':r.get('rtf'),'min_window_rtf':min((x['rtf'] for x in r.get('rtf_windows',[])),default=r.get('rtf')),
           'timing_valid':r.get('timing_valid',not r.get('rtf_stop',False)),
           'wd':r.get('watchdog_expirations'),'moving_wd':r.get('watchdog_moving_expirations'),
           'physical_stops':r.get('physical_stops'),'minimum_clearance_m':r.get('minimum_obstacle_clearance_m'),
           'obstacle_clearance_m':r.get('obstacle',{}).get('conservative_body_clearance_m')}
    commands = json.loads((folder/'commands.json').read_text())
    expirations = [b for a,b in zip(commands['watchdog'], commands['watchdog'][1:]) if not a['expired'] and b['expired'] and b['wall_s'] >= r.get('navigation_wall_start_s',0)]
    out['wd'] = len(expirations)
    out['moving_wd'] = 0
    for event in expirations:
        previous = [v for v in commands['output'] if v['wall_s'] < event['wall_s']-.02]
        if previous and (abs(previous[-1]['v'])>.005 or abs(previous[-1]['w'])>.02):
            out['moving_wd'] += 1
    for side in ('host','robot'):
        receipt = folder/(side+'-link-receipts.jsonl')
        if receipt.exists():
            values = [json.loads(x) for x in receipt.read_text().splitlines() if x.strip()]
            ages = sorted(v['age_s'] for v in values if r.get('navigation_wall_start_s',0)<=v['wall_s']<=r.get('failure_observation_end_wall_s',r.get('navigation_wall_end_s',0)))
            if ages:
                out[side+'_receipt_age_s']={'median':st.median(ages),'p95':ages[int(.95*(len(ages)-1))], 'max':max(ages),'count':len(ages)}
    samples = [json.loads(x) for x in (folder/'cpu.jsonl').read_text().splitlines() if x.strip()]
    for phase in ('navigation','obstacle'):
        if phase+'_wall_start_s' not in r:
            continue
        start,end = r[phase+'_wall_start_s'], r.get(phase+'_wall_end_s',r['wall_end_s'])
        active = [x for x in samples if start<=x['wall_start_s'] and x['wall_end_s']<=end]
        duration=sum(x['seconds_wall'] for x in active)
        out[phase+'_cpu_cores']={g:sum(x['cpu_seconds'][g] for x in active)/duration if duration else None for g in ('nav2','slam')}
        out[phase+'_cpu_sampled_s']=duration
    return out

def n(v,d=3):
    return '—' if v is None else f'{v:.{d}f}'

def row(r):
    cpu=r.get('navigation_cpu_cores',{})
    return '| '+' | '.join([r['run'],str(r['pass']),n(r['goal_m']),n(r['time_s'],2),n(cpu.get('nav2')),n(cpu.get('slam')),n(r['rtf']),n(r['min_window_rtf']),str(r['timing_valid']),str(r['wd']),str(r['moving_wd']),str(r['physical_stops'])])+' |'

runs=[load(x) for x in CLEAN+['imperfect-1','imperfect-2','imperfect-3','imperfect-obstacle-1']]
for case in CASES:
    runs.extend(load('matrix-'+case+'-'+str(i)) for i in (1,2,3))
    runs.append(load('matrix-'+case+'-obstacle-1'))
runs=[r for r in runs if r is not None]
(RESULTS/'matrix-summary.json').write_text(json.dumps(runs,indent=2)+'\n')
lines=['# Measured trials','', 'CPU is mean cores during NavigateToPose; SLAM is inactive. WD counts are post-goal expirations, including idle expiry; moving WD isolates loss while commands were nonzero. Physical stops include normal goal completion. RTF columns are overall / minimum complete 10 s window.','',
'| Run | Physical pass | Goal error m | Goal time s | Nav2 cores | SLAM cores | RTF | Min window | Timing valid | WD | Moving WD | Physical stops |',
'|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|']
lines.extend(row(r) for r in runs)
lines.extend(['','## Obstacle trials','', '| Run | Pass | Stop clearance m | Minimum clearance m | Closer than original clean | Closer than imperfect | Nav2 approach cores | RTF | Min window |','|---|---|---:|---:|---|---|---:|---:|---:|'])
for r in runs:
    if 'obstacle' not in r['run']: continue
    clearance=r['minimum_clearance_m'] or r['obstacle_clearance_m']
    lines.append('| '+' | '.join([r['run'],str(r['pass']),n(r['obstacle_clearance_m']),n(clearance),str(clearance<.22988559220485186) if clearance is not None else 'unverified',str(clearance<.24733206335238514) if clearance is not None else 'unverified',n(r.get('obstacle_cpu_cores',{}).get('nav2')),n(r['rtf']),n(r['min_window_rtf'])])+' |')
(RESULTS/'matrix-summary.md').write_text('\n'.join(lines)+'\n')
print('\n'.join(lines))

# Opt-in documentation update only after the full ordered matrix has completed.
if '--readme' in __import__('sys').argv:
    by_name={r['run']:r for r in runs}
    expected=['matrix-'+c+'-'+str(i) for c in CASES for i in (1,2,3)]+['matrix-'+c+'-obstacle-1' for c in CASES]
    assert all(x in by_name for x in expected), 'Do not publish an incomplete matrix'
    doc=['### Measured step 1: five completed clean startups','',
         '| Run | Ground-truth arrival | Position error m | Heading error rad | Goal time s | Nav2 cores | RTF / min 10 s |',
         '|---|---|---:|---:|---:|---:|---:|']
    for name in CLEAN:
        r=by_name[name]
        doc.append(f"| {name} | {r['pass']} | {n(r['goal_m'])} | {n(r['heading_rad'])} | {n(r['time_s'],2)} | {n(r['navigation_cpu_cores']['nav2'])} | {n(r['rtf'])} / {n(r['min_window_rtf'])} |")
    doc+=['','All five first goals completed with action status 4 after the two active polls. The later manager-confirmation check also passed in the final link trials; every final matrix report records it. Five successful startups are a repeatability check, not a statistical guarantee.','',
          '### Measured step 2: imperfections enabled','',
          '| Run | Physical arrival | Goal error m | Goal time s | Nav2 cores | RTF / min 10 s | Timing valid |',
          '|---|---|---:|---:|---:|---:|---|']
    for i in (1,2,3):
        r=by_name['imperfect-'+str(i)]
        doc.append(f"| {r['run']} | {r['pass']} | {n(r['goal_m'])} | {n(r['time_s'],2)} | {n(r['navigation_cpu_cores']['nav2'])} | {n(r['rtf'])} / {n(r['min_window_rtf'])} | {r['timing_valid']} |")
    clean=[by_name[x] for x in CLEAN]
    imp=[by_name['imperfect-'+str(i)] for i in (1,2,3)]
    valid=[r for r in imp if r['timing_valid']]
    doc+=['',f"Physical success was 3/3 with imperfections versus 5/5 clean. Across all three imperfect runs, median error was {n(st.median(r['goal_m'] for r in imp))} m versus {n(st.median(r['goal_m'] for r in clean))} m clean, median wall goal time {n(st.median(r['time_s'] for r in imp),2)} versus {n(st.median(r['time_s'] for r in clean),2)} s, and mean Nav2 CPU {n(st.mean(r['navigation_cpu_cores']['nav2'] for r in imp))} versus {n(st.mean(r['navigation_cpu_cores']['nav2'] for r in clean))} cores. The third imperfect run is timing-invalid. Restricting to the two timing-valid imperfect runs gives median time {n(st.median(r['time_s'] for r in valid),2)} s and mean Nav2 CPU {n(st.mean(r['navigation_cpu_cores']['nav2'] for r in valid))} cores. These small samples do not establish a performance improvement.",'',
          '| Obstacle control | Pass | Conservative clearance m | Final 1 s drift m | Nav2 approach cores | RTF / min 10 s |',
          '|---|---|---:|---:|---:|---:|',
          '| Earlier clean no-link | True | 0.229886 | 0 | 0.78426 | 0.99763 / 0.99707 |']
    r=by_name['imperfect-obstacle-1']
    raw=json.loads((RESULTS/r['run']/'obstacle.json').read_text())
    doc.append(f"| Imperfect no-link | {r['pass']} | {n(r['obstacle_clearance_m'],6)} | {n(raw['obstacle']['final_one_second_drift_m'],6)} | {n(r['obstacle_cpu_cores']['nav2'])} | {n(r['rtf'])} / {n(r['min_window_rtf'])} |")
    doc+=['','### Measured step 3: ordered link cases','',
          'Triples are repetitions 1 / 2 / 3. Goal error and arrival are judged on ground truth after the same 2 s settle, with the original 0.20 m / 0.15 rad limits. Goal time is wall time from action submission to result; an `abort` duration is not a time-to-goal, which is unachieved for that run. CPU is mean cores over complete one-second samples inside that action, including AMCL and the local Nav2 collision-monitor executable. Replay/wrapper/Gazebo CPU is excluded from that group but affects RTF. **SLAM Toolbox was not launched in saved-map AMCL trials: its observed process CPU was 0.000 cores in every case, not an active-SLAM benchmark.**','',
          '| Case | Physical goals | Goal errors m | Goal/result times s | Nav2 cores | Overall RTF | Timing valid |',
          '|---|---:|---|---|---|---|---|']
    def triple(rs,key,d=3):
        return ' / '.join(n(r[key],d) for r in rs)
    for case in CASES:
        rs=[by_name['matrix-'+case+'-'+str(i)] for i in (1,2,3)]
        cpu=' / '.join(n(r['navigation_cpu_cores']['nav2']) for r in rs)
        times=' / '.join(n(r['time_s'],2)+(' abort' if not r['pass'] else '') for r in rs)
        doc.append(f"| {case} | {sum(r['pass'] for r in rs)}/3 | {triple(rs,'goal_m')} | {times} | {cpu} | {triple(rs,'rtf')} | {' / '.join('yes' if r['timing_valid'] else '**no**' for r in rs)} |")
    doc+=['','Expiry counts below start at goal submission. Idle expiry after normal completion is included in WD; moving WD isolates expiry following a nonzero command. Stops count observed stationary bouts of at least 0.2 s after motion, including normal arrival. Very short stops can fall below this conservative sampled-duration criterion: stall repetition 2 had approximately 0.15 s of sampled stationary ground truth during a 0.60 s zero-command interval. Receipt age includes replay and scheduling, measured before decoding; outage5 includes its post-abort observation through queue release, while other cases use the action interval; sensor generation-to-bundle batching adds up to 20 ms beyond envelope age.','',
          '| Case | WD expirations | Moving WD | Stops ≥0.2 s | Max command envelope age s | Max sensor envelope age s | Min 10 s RTF |',
          '|---|---|---|---|---|---|---|']
    for case in CASES:
        rs=[by_name['matrix-'+case+'-'+str(i)] for i in (1,2,3)]
        cmd=' / '.join(n(r.get('robot_receipt_age_s',{}).get('max')) for r in rs)
        sensor=' / '.join(n(r.get('host_receipt_age_s',{}).get('max')) for r in rs)
        doc.append(f"| {case} | {triple(rs,'wd',0)} | {triple(rs,'moving_wd',0)} | {triple(rs,'physical_stops',0)} | {cmd} | {sensor} | {triple(rs,'min_window_rtf')} |")
    doc+=['','Each obstacle trial first navigates to the corner, then continuously commands 0.10 m/s upstream of replay. The approach window is 10 s plus the synthetic outage duration (11 / 12 / 15 s), allowing resumed motion to reach the unchanged obstacle. For outage2 and outage5 only, preparation uses a documented 50 ms link without an outage; the requested outage begins in the obstacle phase. This isolates proximity stopping from a failed preparatory navigation. The obstacle event is restarted for that approach, not accidentally consumed during the preparatory goal. WD/stops cover the entire trial including preparation. Clearance is the minimum over the full ground-truth trace against the obstacle AABB minus the conservative 0.17 m robot radius; final stop clearance is also retained in JSON.','',
          '| Case | Obstacle stop | Minimum clearance m | Closer than clean / imperfect | WD / moving WD / stops | Nav2 approach cores | RTF / min 10 s | Timing valid |',
          '|---|---|---:|---|---|---:|---|---|']
    for case in CASES:
        r=by_name['matrix-'+case+'-obstacle-1'];cl=r['minimum_clearance_m']
        doc.append(f"| {case} | {r['pass']} | {n(cl)} | {cl<.22988559220485186} / {cl<.24733206335238514} | {r['wd']} / {r['moving_wd']} / {r['physical_stops']} | {n(r.get('obstacle_cpu_cores',{}).get('nav2'))} | {n(r['rtf'])} / {n(r['min_window_rtf'])} | {r['timing_valid']} |")
    doc+=['','Raw per-run reports, original trace/command samples, CPU samples, replay logs, receipt ages and launch snapshots are under ignored `results/<label>/`. Derived detailed tables are [results/matrix-summary.md](results/matrix-summary.md) and [results/matrix-summary.json](results/matrix-summary.json); `scripts/summarize_matrix.py` regenerates them. No results were staged.','']
    readme=ROOT/'README.md'
    marker='<!-- measured-matrix-start -->'
    existing=readme.read_text()
    text=existing.split(marker)[0].rstrip()
    end_marker='<!-- measured-matrix-end -->'
    tail=existing.partition(end_marker)[2]
    readme.write_text(text+'\n\n'+marker+'\n'+'\n'.join(doc)+'\n'+end_marker+'\n'+tail.lstrip('\n'))
