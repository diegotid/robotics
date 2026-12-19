"""Run one isolated simulation while sampling Mac CPU, with no process arguments stored."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import time

parser=argparse.ArgumentParser()
parser.add_argument('mode',choices=['navigate','obstacle'])
parser.add_argument('label')
parser.add_argument('profile')
parser.add_argument('seed',type=int)
args=parser.parse_args()
root=Path(__file__).resolve().parents[1]
folder=root/'results'/args.label
folder.mkdir(parents=True,exist_ok=True)
assert not (folder/(args.mode+'.json')).exists(), 'Never overwrite an existing report'
commands=[['sysctl','hw.ncpu','hw.physicalcpu','hw.memsize'],['pmset','-g','therm']]
meta={'commands':commands,'wall_start_s':time.monotonic(),'epoch_start_s':time.time()}
for command in commands:
    r=subprocess.run(command,capture_output=True,text=True)
    meta[' '.join(command)]={'exit':r.returncode,'stdout':r.stdout,'stderr':r.stderr}
with (folder/'mac-top.log').open('w') as log:
    monitor=subprocess.Popen(['top','-l','0','-s','2','-n','12','-o','cpu','-stats','pid,command,cpu,threads'],stdout=log,stderr=subprocess.STDOUT)
    command=['bash',str(root/'run.sh'),args.mode,args.label,'mapping-1',args.profile,str(args.seed)]
    meta['simulation_command']=['bash','apps/sim-env/phase1/run.sh',args.mode,args.label,'mapping-1',args.profile,str(args.seed)]
    try:
        with (folder/'driver.log').open('w') as driver:
            result=subprocess.run(command,stdout=driver,stderr=subprocess.STDOUT,
                env={**os.environ,'PHASE1_RTF_POLICY':'report'})
        meta['simulation_exit']=result.returncode
    finally:
        monitor.terminate()
        monitor.wait(timeout=5)
meta['wall_end_s']=time.monotonic()
meta['thermal_after']=subprocess.run(['pmset','-g','therm'],capture_output=True,text=True).stdout
(folder/'host-profile.json').write_text(json.dumps(meta,indent=2)+'\n')
print(json.dumps({'label':args.label,'exit':result.returncode,'wall_s':meta['wall_end_s']-meta['wall_start_s']}),flush=True)
