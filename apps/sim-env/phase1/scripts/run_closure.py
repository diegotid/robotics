"""Run ordered closure steps. Retain every attempt; only retry invalid timing."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import time

ROOT=Path(__file__).resolve().parents[1]
RESULTS=ROOT/'results'
JOURNAL=RESULTS/'closure-journal.json'
rows=json.loads(JOURNAL.read_text()) if JOURNAL.exists() else []


def trial(step,case,mode,profile,rep):
    for attempt in range(1,4):
        label=f'close-s{step}-{case}-r{rep}-a{attempt}'
        prior=next((v for v in rows if v['label']==label),None)
        if prior:
            if prior['timing_valid']:return
            continue
        folder=RESULTS/label
        assert not folder.exists(), 'Refusing to overwrite '+label
        folder.mkdir()
        env={**os.environ,'PHASE1_GATE':'B','PHASE1_RTF_POLICY':'report',
             'PHASE1_GATE_CASE':case,'PHASE1_ONLINE_SLAM':str(int(step==2))}
        command=['bash',str(ROOT/'run.sh'),mode,label,'mapping-1',profile,str(rep)]
        print('RUN '+label,flush=True)
        start=time.monotonic()
        with (folder/'driver.log').open('w') as log:
            result=subprocess.run(command,env=env,stdout=log,stderr=subprocess.STDOUT)
        path=folder/(mode+'.json')
        data=json.loads(path.read_text()) if path.exists() else {}
        valid=bool(data) and data.get('rtf',0)>=.95 and all(v['rtf']>=.95 for v in data.get('rtf_windows',[]))
        row=dict(label=label,step=step,case=case,mode=mode,profile=profile,rep=rep,attempt=attempt,
            exit=result.returncode,wall_s=time.monotonic()-start,timing_valid=valid,passed=data.get('pass',False),
            rtf=data.get('rtf'),min_window=min((v['rtf'] for v in data.get('rtf_windows',[])),default=None),
            error=data.get('error'))
        rows.append(row);JOURNAL.write_text(json.dumps(rows,indent=2)+'\n')
        print('DONE '+json.dumps(row),flush=True)
        if valid:return
    print('EXHAUSTED '+label,flush=True)


parser=argparse.ArgumentParser();parser.add_argument('step',choices=['1','2']);parser.add_argument('--rep',type=int,choices=[1,2,3]);args=parser.parse_args()
if args.step=='1':
    trial(1,'teleop','gate-regression','gateclean',1)
    for case,profile in (('route','gateclean'),('outage1','outage1'),('outage175','outage175')):
        for rep in (1,2,3):trial(1,case,'navigate',profile,rep)
    trial(1,'obstacle','obstacle','baseline',1)
    for case in ('newgoal','interrupted','invalid'):trial(1,case,'gate-regression','gateclean',1)
else:
    for rep in ([args.rep] if args.rep else (1,2,3)):trial(2,'online-staged','navigate','gateclean',rep)
