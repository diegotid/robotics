"""Concurrent CPU audit: time-weighted complete intervals, per PID and group."""
import json
from pathlib import Path
import statistics

ROOT=Path(__file__).resolve().parents[1]
RESULTS=ROOT/'results'
rows=json.loads((RESULTS/'closure-journal.json').read_text())


def stats(values,seconds):
    return {'mean_cores':sum(v*s for v,s in zip(values,seconds))/sum(seconds),
            'peak_1s_cores':max(values)}


def summarize(row):
    folder=RESULTS/row['label']
    report=json.loads((folder/(row['mode']+'.json')).read_text())
    if 'navigation_wall_start_s' not in report:return None
    intervals=report.get('navigation_intervals',[{'start':report['navigation_wall_start_s'],
        'end':report['navigation_wall_end_s']}])
    raw=[json.loads(line) for line in (folder/'cpu.jsonl').read_text().splitlines()]
    data=[c for c in raw if any(c['wall_start_s']>=i['start'] and c['wall_end_s']<=i['end'] for i in intervals)]
    if not data:return None
    seconds=[c['seconds_wall'] for c in data]
    groups={g:stats([c['cores'][g] for c in data],seconds) for g in data[0]['cores']}
    for c in data:
        c['host_nav2']=sum(v['cores'] for v in c['processes']['nav2'] if not v['exe'].endswith('/collision_monitor'))
    groups['nav2_plus_slam']=stats([c['cores']['nav2']+c['cores']['slam'] for c in data],seconds)
    groups['host_navigation']=stats([c['host_nav2']+c['cores']['slam'] for c in data],seconds)
    groups['all_measured_processes']=stats([sum(c['cores'].values()) for c in data],seconds)
    processes={}
    for c in data:
        for group,items in c['processes'].items():
            for v in items:
                key=(group,v['pid'],v['start_ticks'])
                processes[key]={'group':group,'pid':v['pid'],'start_ticks':v['start_ticks'],'exe':v['exe']}
    for key,item in processes.items():
        values=[]
        for c in data:
            match=next((v for v in c['processes'][item['group']] if (v['pid'],v['start_ticks'])==key[1:]),None)
            values.append(match['cores'] if match else 0.)
        item.update(stats(values,seconds))
    result={'label':row['label'],'timing_valid':row['timing_valid'],'passed':row['passed'],
        'samples':len(data),'seconds_sampled':sum(seconds),'intervals':intervals,'groups':groups,
        'processes':list(processes.values()),
        'minimum_available_memory_kib':min(c['vm']['memory_kib']['MemAvailable'] for c in data),
        'maximum_swap_used_kib':max(c['vm']['memory_kib']['SwapTotal']-c['vm']['memory_kib']['SwapFree'] for c in data)}
    (folder/'closure-cpu.json').write_text(json.dumps(result,indent=2)+'\n')
    md=['| Group | Mean cores | Peak 1 s cores |','|---|---:|---:|']
    md += [f"| {g} | {v['mean_cores']:.5f} | {v['peak_1s_cores']:.5f} |" for g,v in groups.items()]
    md+=['','| Process | Group | PID/start ticks | Mean cores | Peak 1 s cores |','|---|---|---|---:|---:|']
    md += [f"| {Path(v['exe']).name} | {v['group']} | {v['pid']}/{v['start_ticks']} | {v['mean_cores']:.5f} | {v['peak_1s_cores']:.5f} |" for v in result['processes']]
    (folder/'closure-cpu.md').write_text('\n'.join(md)+'\n')
    return result


summaries={row['label']:summarize(row) for row in rows if row['mode'] in ('navigate','obstacle')}
(RESULTS/'closure-cpu-summary.json').write_text(json.dumps(summaries,indent=2)+'\n')
valid=[v for row in rows if row['case']=='online-staged' and row['timing_valid'] and row['passed']
       for v in [summaries[row['label']]] if v]
for v in valid:
    report=json.loads((RESULTS/v['label']/'navigate.json').read_text())
    print(v['label'],'goal error',report['goal_distance_m'],'samples',v['samples'],'seconds',v['seconds_sampled'])
    for group in ('nav2','slam','nav2_plus_slam','host_navigation','gazebo','velocity_gate','all_measured_processes'):
        print(group, v['groups'][group])
print('PROCESS RANGES')
exe_names=sorted({Path(p['exe']).name for v in valid for p in v['processes'] if p['group'] in ('nav2','slam')})
for name in exe_names:
    matches=[p for v in valid for p in v['processes'] if Path(p['exe']).name==name]
    print(name,'mean range',min(p['mean_cores'] for p in matches),max(p['mean_cores'] for p in matches),'peak',max(p['peak_1s_cores'] for p in matches))
