"""Retain every new attempt. Retry timing invalidity only, never a valid failure.

Usage: python3 .../run_narrow.py flat-strict edge30 edge50 dock nav-nominal
Use --repetitions 3 for the final Nav2 setup. No historical journal is imported.
"""
import argparse
import json
import os
import subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
RESULTS=ROOT/'results'
JOURNAL=RESULTS/'narrow-journal.json'
CASES={'nav-final':('narrow-nav','.025','front25-grid15-range35','narrow'),'flat-strict':('test','.02','nominal','corridor'),
       'edge30':('narrow-edge','.015','nominal','narrow'),
       'edge50':('narrow-edge','.025','nominal','narrow'),
       'dock':('narrow-dock','.025','nominal','narrow'),
       'plan-nominal':('narrow-plan','.025','nominal','narrow'),
       'plan-radius16':('narrow-plan','.025','front27-radius16','narrow'),
       'plan-inflation39':('narrow-plan','.025','front27-inflation39','narrow'),
       'nav-front28':('narrow-nav','.025','front28','narrow'),
       'plan-grid15':('narrow-plan','.025','front28-grid15','narrow'),
       'plan-grid20-padding0':('narrow-plan','.025','front28-grid20-padding0','narrow'),
       'nav-grid20-padding0-range35':('narrow-nav','.025','front28-grid20-padding0-range35','narrow'),
       'plan-grid10':('narrow-plan','.025','front28-grid10','narrow'),
       'plan-grid25':('narrow-plan','.025','front28-grid25','narrow'),
       'nav-grid25':('narrow-nav','.025','front28-grid25','narrow'),
       'undock-front35':('narrow-undock','.025','front35-grid15','narrow'),
       'undock-front34':('narrow-undock','.025','front34-grid15','narrow'),
       'nav-front25-grid15-range35':('narrow-nav','.025','front25-grid15-range35','narrow'),
       'nav-nominal':('narrow-nav','.025','nominal','narrow')}


def summarize_cpu(folder,report):
    if 'navigation_wall_start_s' not in report:return None
    a,b=report['navigation_wall_start_s'],report['navigation_wall_end_s']
    data=[json.loads(line) for line in (folder/'cpu.jsonl').read_text().splitlines()]
    data=[r for r in data if r['wall_start_s']>=a and r['wall_end_s']<=b]
    if not data:return None
    total=sum(r['seconds_wall'] for r in data)
    def stats(values):
        return {'mean_cores':sum(v*r['seconds_wall'] for v,r in zip(values,data))/total,
                'peak_1s_cores':max(values)}
    groups={g:stats([r['cores'][g] for r in data]) for g in data[0]['cores']}
    processes={}
    for r in data:
        for group,items in r['processes'].items():
            for p in items:
                key=(group,p['pid'],p['start_ticks'])
                processes[key]={'group':group,**{k:p[k] for k in ('pid','start_ticks','exe')}}
    for (group,pid,start),p in processes.items():
        p.update(stats([sum(v['cores'] for v in r['processes'][group] if v['pid']==pid and v['start_ticks']==start) for r in data]))
    result={'groups':groups,'processes':list(processes.values()),'samples':len(data),
            'seconds_sampled':total,'start':a,'end':b}
    (folder/'narrow-cpu.json').write_text(json.dumps(result,indent=2)+'\n')
    return {**groups['nav2'],'samples':len(data),'seconds_sampled':total}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cases',nargs='+',choices=CASES)
    parser.add_argument('--repetitions',type=int,default=1)
    args=parser.parse_args()
    assert 1<=args.repetitions<=3
    rows=json.loads(JOURNAL.read_text()) if JOURNAL.exists() else []
    for case in args.cases:
        mode,radius,tuning,world=CASES[case]
        for rep in range(1,args.repetitions+1):
            existing=[r for r in rows if r['case']==case and r['repetition']==rep]
            if any(r['timing_valid'] for r in existing):continue
            for attempt in range(len(existing)+1,4):
                label=f'narrow-{case}-r{rep}-a{attempt}'
                folder=RESULTS/label
                assert not folder.exists(),'Refusing unjournaled result overwrite: '+label
                env={**os.environ,'PHASE1_WORLD':world,'PHASE1_SUPPORT_RADIUS':radius,
                     'PHASE1_NARROW_TUNING':tuning,'PHASE1_RTF_POLICY':'report',
                     'PHASE1_FLAT_TIMING':'1','PHASE1_GATE':'off','PHASE1_ONLINE_SLAM':'0'}
                print('START '+label,flush=True)
                log=RESULTS/(label+'-driver.log')
                with log.open('x') as out:
                    result=subprocess.run(['bash',str(ROOT/'run.sh'),mode,label],env=env,stdout=out,stderr=subprocess.STDOUT)
                report_path=folder/('teleop.json' if mode=='test' else 'narrow.json')
                report=json.loads(report_path.read_text()) if report_path.exists() else {}
                windows=report.get('rtf_windows',[])
                valid=report.get('rtf',0)>=.95 and all(w['rtf']>=.95 for w in windows)
                row={'case':case,'label':label,'repetition':rep,'attempt':attempt,
                     'exit_code':result.returncode,'passed':report.get('pass',False),
                     'timing_valid':valid,'rtf':report.get('rtf'),
                     'minimum_window_rtf':min((w['rtf'] for w in windows),default=None),
                     'error':report.get('error'),'nav2_cpu':summarize_cpu(folder,report)}
                rows.append(row)
                JOURNAL.write_text(json.dumps(rows,indent=2)+'\n')
                print(json.dumps(row),flush=True)
                if valid:break
            else:
                raise SystemExit('Three timing-invalid attempts: '+case+' repetition '+str(rep))


if __name__=='__main__':main()
