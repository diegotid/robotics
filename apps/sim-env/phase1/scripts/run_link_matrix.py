"""Run each link condition sequentially, three goals then its obstacle test."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import time

parser=argparse.ArgumentParser()
parser.add_argument('cases', nargs='*', default=['link50','link100','link200','baseline','bad','stall','outage1','outage2','outage5'])
args=parser.parse_args()
root=Path(__file__).resolve().parents[1]
journal=[]
path=root/'results/link-matrix-journal.json'
if path.exists(): journal=json.loads(path.read_text())
for case in args.cases:
    for mode,reps in [('navigate',range(1,4)), ('obstacle',range(1,2))]:
        for rep in reps:
            label='matrix-'+case+('-obstacle' if mode=='obstacle' else '')+'-'+str(rep)
            folder=root/'results'/label
            folder.mkdir(parents=True,exist_ok=True)
            if (folder/(mode+'.json')).exists():
                print('SKIP completed '+label,flush=True)
                continue
            command=['bash',str(root/'run.sh'),mode,label,'mapping-1',case,str(rep)]
            print('RUN '+label,flush=True)
            start=time.monotonic()
            with (folder/'driver.log').open('w') as log:
                result=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT,
                    env={**os.environ,'PHASE1_RTF_POLICY':'report'})
            report=json.loads((folder/(mode+'.json')).read_text()) if (folder/(mode+'.json')).exists() else {}
            row={'label':label,'case':case,'mode':mode,'rep':rep,'exit':result.returncode,
                 'pass':report.get('pass',False),'error':report.get('error'),
                 'rtf':report.get('rtf'),'timing_valid':report.get('timing_valid'),
                 'goal_error_m':report.get('goal_distance_m'),'duration_wall_s':time.monotonic()-start}
            journal.append(row)
            path.write_text(json.dumps(journal,indent=2)+'\n')
            print('DONE '+json.dumps(row),flush=True)
            if report.get('timing_valid') is False:
                print('WARNING: timing-invalid run; configured wall delays become RTF-scaled in simulated time',flush=True)
