"""Keep valid originals, retry invalid slots at most three times, then probe outages."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
RESULTS=ROOT/'results'
CRITERIA=json.loads((ROOT/'config/degradation_criteria.json').read_text())
MIN=CRITERIA['timing_valid_minimum_rtf']
WINDOW=CRITERIA.get('timing_valid_minimum_window_rtf',MIN)
JOURNAL=RESULTS/'timing-revalidation-journal.json'
rows=json.loads(JOURNAL.read_text()) if JOURNAL.exists() else []


def record(label,profile,mode,rep,attempt,step,origin):
    report=RESULTS/label/(mode+'.json')
    r=json.loads(report.read_text()) if report.exists() else {}
    timing=bool(r) and r.get('rtf',0)>=MIN and all(w['rtf']>=WINDOW for w in r.get('rtf_windows',[]))
    row={'label':label,'case':profile,'mode':mode,'rep':rep,'attempt':attempt,'step':step,
         'origin':origin,'timing_valid':timing,'pass':r.get('pass',False),'rtf':r.get('rtf'),
         'minimum_window_rtf':min((w['rtf'] for w in r.get('rtf_windows',[])),default=None),
         'goal_error_m':r.get('goal_distance_m'),'error':r.get('error')}
    if not any(x['label']==label for x in rows):rows.append(row)
    JOURNAL.write_text(json.dumps(rows,indent=2)+'\n')
    return row


def trial(case,mode,rep,step):
    for attempt in range(1,4):
        # The diagnostic uses the exact bad/seed-1 case; retain it rather than rerun it.
        label='rtf-profile-bad-1' if (case,mode,rep,attempt,step)==('bad','navigate',1,1,2) else f'rtf-s{step}-{case}-{mode}-r{rep}-a{attempt}'
        report=RESULTS/label/(mode+'.json')
        if not report.exists():
            print('RUN '+label,flush=True)
            result=subprocess.run([sys.executable,str(ROOT/'scripts/profile_trial.py'),mode,label,case,str(rep)])
            if not report.exists():print('Missing report; launcher exit '+str(result.returncode),flush=True)
        row=record(label,case,mode,rep,attempt,step,'diagnostic' if label=='rtf-profile-bad-1' else 'new')
        print('DONE '+json.dumps(row),flush=True)
        if row['timing_valid']:return True
    print(f'STOP {case}/{mode}: slot {rep} failed timing in three attempts; move on',flush=True)
    return False


parser=argparse.ArgumentParser()
parser.add_argument('step',choices=['2','3'])
args=parser.parse_args()
if args.step=='2':
    # Original timing-valid slots are retained and are never launched again.
    plan=[('link200','navigate',{1}),('link200','obstacle',{1}),('bad','navigate',{1,2,3}),
          ('stall','navigate',{1}),('stall','obstacle',{1}),('outage1','navigate',{1,2}),
          ('imperfect','navigate',{3})]
    for case,mode,invalid in plan:
        for rep in ((1,2,3) if mode=='navigate' else (1,)):
            if rep not in invalid:
                label=f'matrix-{case}-{rep}' if case!='imperfect' else f'imperfect-{rep}'
                row=record(label,case,mode,rep,0,2,'retained original')
                assert row['timing_valid'], 'Original unexpectedly invalid: '+label
                print('KEEP '+label,flush=True)
            elif not trial(case,mode,rep,2):break
else:
    for case in ('outage125','outage150','outage175'):
        for rep in (1,2,3):
            if not trial(case,'navigate',rep,3):break
