"""Offline summaries of wall-time CPU and RTF; one CPU core means 100%."""
import argparse
import json
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument('runs', nargs='+', type=Path)
args = parser.parse_args()
for folder in args.runs:
    report_file = next((folder/(name+'.json') for name in ('watchdog', 'mapping', 'navigate', 'obstacle') if (folder/(name+'.json')).exists()), None)
    if report_file is None:
        print(folder.name, 'no completed report')
        continue
    report = json.loads(report_file.read_text())
    summary = {'run': folder.name, 'pass': report['pass'], 'error': report.get('error'),
               'rtf': report.get('rtf'), 'rtf_window_min': min((r['rtf'] for r in report.get('rtf_windows', [])), default=None)}
    if (folder/'cpu.jsonl').exists():
        samples = [json.loads(line) for line in (folder/'cpu.jsonl').read_text().splitlines() if line.strip()]
        if 'navigation_wall_start_s' in report and 'navigation_wall_end_s' in report:
            start, end = report['navigation_wall_start_s'], report['navigation_wall_end_s']
            label = 'NavigateToPose active'
        else:
            commands = json.loads((folder/'commands.json').read_text())['output']
            moving = [v for v in commands if v['v'] or v['w']]
            start = min((v['wall_s'] for v in moving), default=report.get('wall_start_s', 0))
            end = max((v['wall_s'] for v in moving), default=report.get('wall_end_s', 0))
            label = 'mapping motion (first to last nonzero output)'
        active = [r for r in samples if start <= r['wall_start_s'] and r['wall_end_s'] <= end]
        seconds = sum(r['seconds_wall'] for r in active)
        summary['cpu_window'] = label
        summary['cpu_sampled_wall_s'] = seconds
        summary['cpu'] = {group: {'mean_cores': sum(r['cpu_seconds'][group] for r in active)/seconds if seconds else None,
            'peak_one_second_cores': max((r['cores'][group] for r in active), default=None),
            'executables': sorted({p['exe'] for r in active for p in r['processes'][group]})} for group in ('nav2', 'slam')}
    if 'goal_distance_m' in report:
        summary['goal_distance_m'] = report['goal_distance_m']
        summary['truth'] = report['arrival']['truth']
    print(json.dumps(summary, indent=2))
