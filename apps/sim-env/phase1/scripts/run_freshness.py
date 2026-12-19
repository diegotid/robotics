"""Ordered step 3/4 trials; retry only timing-invalid slots, three attempts max."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import time

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT/'results'
JOURNAL = RESULTS/'freshness-journal.json'
rows = json.loads(JOURNAL.read_text()) if JOURNAL.exists() else []
criteria = json.loads((ROOT/'config/degradation_criteria.json').read_text())
minimum = criteria['timing_valid_minimum_rtf']
window = criteria.get('timing_valid_minimum_window_rtf', minimum)


def trial(step, case, gate, rep, mode='navigate', offset=0.):
    for attempt in range(1,4):
        suffix = '' if not offset else '-clock'+str(round(offset*1000)).replace('-','m')
        label = f'fresh-s{step}-{case}-{gate}-{mode}-r{rep}{suffix}-a{attempt}'
        folder = RESULTS/label
        report_path = folder/(mode+'.json')
        prior = next((r for r in rows if r['label']==label), None)
        if prior:
            if prior['timing_valid']:
                return
            continue
        assert not folder.exists(), 'Refusing to overwrite an unjournaled attempt: '+label
        folder.mkdir()
        command = ['bash',str(ROOT/'run.sh'),mode,label,'mapping-1',case,str(rep)]
        env = {**os.environ,'PHASE1_GATE':gate,'PHASE1_RTF_POLICY':'report',
               'PHASE1_CLOCK_OFFSET_S':str(offset),
               'PHASE1_GATE_OBSERVE_S':'5' if step == 4 else '0'}
        print('RUN '+label,flush=True)
        started = time.monotonic()
        with (folder/'driver.log').open('w') as log:
            result = subprocess.run(command, env=env, stdout=log, stderr=subprocess.STDOUT)
        report = json.loads(report_path.read_text()) if report_path.exists() else {}
        valid = bool(report) and report.get('rtf',0)>=minimum and all(v['rtf']>=window for v in report.get('rtf_windows',[]))
        row = dict(step=step,label=label,case=case,gate=gate,rep=rep,attempt=attempt,mode=mode,
                   offset_s=offset,exit=result.returncode,wall_s=time.monotonic()-started,
                   timing_valid=valid,passed=report.get('pass',False),rtf=report.get('rtf'),
                   min_window=min((v['rtf'] for v in report.get('rtf_windows',[])),default=None),
                   error=report.get('error'))
        rows.append(row)
        JOURNAL.write_text(json.dumps(rows,indent=2)+'\n')
        print('DONE '+json.dumps(row),flush=True)
        if valid:
            return
    print('EXHAUSTED timing slot '+label,flush=True)


parser = argparse.ArgumentParser()
parser.add_argument('step', choices=['3','4'])
args = parser.parse_args()
if args.step == '3':
    for case in ('freshhold03','freshhold06','freshhold10','freshhold20','freshhold50'):
        for gate in ('off','B'):
            for rep in (1,2,3):
                trial(3,case,gate,rep)
    for offset in (.05,.1,-.05,-.1):
        trial(3,'baseline','B',1,offset=offset)
else:
    for gate in ('B','A'):
        for case in ('outage1','outage150','outage175','outage2'):
            for rep in (1,2,3):
                trial(4,case,gate,rep)
    for gate in ('B','A'):
        trial(4,'baseline',gate,1,mode='obstacle')
