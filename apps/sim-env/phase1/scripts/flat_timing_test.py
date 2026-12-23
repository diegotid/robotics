"""Run the unchanged legacy flat test with the stricter whole-run/window audit."""
import json
import runpy
import time
from pathlib import Path
import test_support as base

start=None
window=None
windows=[]
original=base.segment


def segment(name,*args,**kwargs):
    global start,window
    if name=='real-time sample':
        start=window=(time.monotonic(),base.sim_time())
    return original(name,*args,**kwargs)


def observe():
    global window
    if window is None:return
    now=time.monotonic()
    if now-window[0]>=10:
        windows.append({'wall_start_s':window[0],'wall_end_s':now,
                        'seconds_wall':now-window[0],'rtf':(base.sim_time()-window[1])/(now-window[0])})
        window=(now,base.sim_time())


base.segment=segment
base.observers.append(observe)
try:
    runpy.run_path('/phase1/scripts/teleop_test.py',run_name='__main__')
finally:
    if start:
        now=time.monotonic()
        report=json.loads(Path('/results/teleop.json').read_text())
        report['legacy_rest_rtf']=report['rtf']
        report['rtf']=(base.sim_time()-start[1])/(now-start[0])
        report['rtf_windows']=windows
        report['timing_valid']=report['rtf']>=.95 and all(w['rtf']>=.95 for w in windows)
        Path('/results/teleop.json').write_text(json.dumps(report,indent=2)+'\n')
