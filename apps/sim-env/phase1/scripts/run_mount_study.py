"""Non-overwriting mounting study; all generated artifacts stay in ignored results.

Usage: python3 .../run_mount_study.py NEW_LABEL init|scans|regress|verify
Run scans and inspect their raw evidence before enabling a measured sector mask.
Timing-invalid motion attempts are retained and retried at most three times;
valid behavioral failures consume their slot. Existing safety thresholds stay.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess

ROOT=Path(__file__).resolve().parents[1]
REPO=ROOT.parents[2]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify(out):
    manifest=json.loads((out/'retained-sha256.json').read_text())
    changed=[name for name,sha in manifest.items() if not (REPO/name).is_file() or digest(REPO/name)!=sha]
    report={'protected_files':len(manifest),'changed':changed,'pass':not changed}
    (out/'retained-verification.json').write_text(json.dumps(report,indent=2)+'\n')
    assert not changed, changed
    print(json.dumps(report),flush=True)


def regression(out,label):
    journal=out/'regression-journal.json'
    assert not journal.exists(), 'Regression journal already exists; choose a fresh study label'
    cases=[('flat','test','corridor','.02','nominal','teleop',1),
           ('edge50','narrow-edge','narrow','.025','nominal','narrow',1),
           ('dock','narrow-dock','narrow','.025','nominal','narrow',1),
           ('plan','narrow-plan','narrow','.025','front28-grid15','narrow',1),
           ('corridor','navigate','corridor','.02','nominal','navigate',1),
           ('obstacle','obstacle','corridor','.02','nominal','obstacle',1),
           ('nav','narrow-nav','narrow','.025','front25-grid15-range35','narrow',3)]
    rows=[]
    for case,mode,world,radius,tuning,report_name,reps in cases:
        for rep in range(1,reps+1):
            for attempt in range(1,4):
                runlabel=f'{label}-{case}-r{rep}-a{attempt}'
                folder=ROOT/'results'/runlabel
                assert not folder.exists(), runlabel
                env={**os.environ,'PATH':str(Path(shutil.which('docker') or '/opt/homebrew/bin/docker').parent)+':'+os.environ['PATH'],
                     'PHASE1_MOUNT_CONFIG':'lidar-mount-study','PHASE1_WORLD':world,
                     'PHASE1_SUPPORT_RADIUS':radius,'PHASE1_NARROW_TUNING':tuning,
                     'PHASE1_RTF_POLICY':'report','PHASE1_FLAT_TIMING':'1',
                     'PHASE1_GATE':'off','PHASE1_ONLINE_SLAM':'0','PHASE1_PROFILE':'clean'}
                print('START '+runlabel,flush=True)
                with (out/(runlabel+'.log')).open('x') as log:
                    result=subprocess.run(['bash',str(ROOT/'run.sh'),mode,runlabel,'mapping-1','clean','1'],env=env,stdout=log,stderr=subprocess.STDOUT)
                path=folder/(report_name+'.json')
                report=json.loads(path.read_text()) if path.exists() else {}
                if report_name=='narrow' and report:
                    from mount_collision_audit import audit
                    audit(folder)
                windows=report.get('rtf_windows',[])
                valid=bool(report) and report.get('rtf',0)>=.95 and all(w['rtf']>=.95 for w in windows)
                row={'case':case,'label':runlabel,'repetition':rep,'attempt':attempt,
                     'exit_code':result.returncode,'pass':report.get('pass',False),'timing_valid':valid,
                     'rtf':report.get('rtf'),'min_window_rtf':min((w['rtf'] for w in windows),default=None),
                     'error':report.get('error'),'report':str(path.relative_to(REPO))}
                rows.append(row)
                journal.write_text(json.dumps(rows,indent=2)+'\n')
                print(json.dumps(row),flush=True)
                verify(out)
                if valid or not report:
                    break
            else:
                print('Three timing-invalid attempts; no valid conclusion for '+case,flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('label')
    parser.add_argument('action',choices=['init','scans','regress','verify'])
    args=parser.parse_args()
    assert re.fullmatch(r'[A-Za-z0-9_-]+',args.label)
    out=ROOT/'results'/args.label
    if args.action=='init':
        out.mkdir()
        protected=[p for p in (ROOT/'results').rglob('*') if p.is_file() and out not in p.parents]
        protected += [ROOT/'urdf/base.urdf.xacro',*(ROOT/'config').glob('*.yaml'),
                      *[ROOT/'worlds'/f for f in ('make_world.py','make_narrow.py')]]
        manifest={str(p.relative_to(REPO)):digest(p) for p in protected}
        (out/'retained-sha256.json').write_text(json.dumps(manifest,indent=2)+'\n')
    elif args.action=='scans':
        verify(out)
        folder=out/'scans'
        folder.mkdir()
        docker=shutil.which('docker') or '/opt/homebrew/bin/docker'
        subprocess.run([docker,'run','--rm','--network','none','--shm-size=1g',
                        '-e','GZ_PARTITION='+args.label,'-v',f'{ROOT}:/phase1:ro',
                        '-v',f'{folder}:/results','robotics/sim-env:jazzy','python3',
                        '/phase1/scripts/mount_scan_study.py'],check=True)
        subprocess.run(['python3',str(ROOT/'scripts/analyze_mount_study.py'),str(out)],check=True)
        verify(out)
    elif args.action=='regress':
        verify(out)
        regression(out,args.label)
    else:
        verify(out)


if __name__=='__main__':
    main()
