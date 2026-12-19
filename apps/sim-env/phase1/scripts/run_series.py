"""Sequential host-side experiment runner; never runs simulations concurrently."""
import argparse
import json
import os
import subprocess
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument('mode', choices=['navigate', 'obstacle'])
parser.add_argument('prefix')
parser.add_argument('--first', type=int, default=1)
parser.add_argument('--count', type=int, default=3)
parser.add_argument('--profile', default='clean')
parser.add_argument('--rtf-policy', choices=['stop', 'report'], default='stop')
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]
failures = 0
for rep in range(args.first, args.first+args.count):
    label = args.prefix+'-'+str(rep)
    command = ['bash', str(root/'run.sh'), args.mode, label, 'mapping-1', args.profile, str(rep)]
    print('RUN '+label, flush=True)
    result = subprocess.run(command, env={**os.environ, 'PHASE1_RTF_POLICY': args.rtf_policy})
    path = root/'results'/label/(args.mode+'.json')
    report = json.loads(path.read_text()) if path.exists() else {}
    print('DONE '+label+' '+json.dumps({'exit': result.returncode, 'pass': report.get('pass'),
        'error': report.get('error'), 'rtf': report.get('rtf')}), flush=True)
    failures += bool(result.returncode)
    if report.get('rtf_stop') or (root/'results'/label/'RTF_STOP').exists():
        print('STOP: RTF below threshold; this timing case is invalid', flush=True)
        if args.rtf_policy == 'stop':
            raise SystemExit(2)
        print('WARNING: continued behavioral measurement; exclude run from link timing criterion', flush=True)
    if failures >= 3:
        print('STOP: three failed runs; do not extend this problem', flush=True)
        raise SystemExit(1)
