"""Per-process CPU (one core = 100%); separate Nav2 and SLAM executable groups."""
import json
import os
import time
from pathlib import Path

previous = {}
previous_wall = time.monotonic()
hz = os.sysconf('SC_CLK_TCK')
with Path('/results/cpu.jsonl').open('w', buffering=1) as output:
    while True:
        time.sleep(1)
        now = time.monotonic()
        totals = {'nav2': 0., 'slam': 0.}
        pids = {'nav2': [], 'slam': []}
        current = {}
        for path in Path('/proc').glob('[0-9]*'):
            try:
                exe = os.readlink(path/'exe')
                if '/lib/slam_toolbox/' in exe:
                    group = 'slam'
                elif '/lib/nav2_' in exe:
                    group = 'nav2'
                else:
                    continue
                fields = (path/'stat').read_text().split(') ', 1)[1].split()
                ticks = int(fields[11])+int(fields[12])
                key = (int(path.name), int(fields[19]))
                current[key] = ticks
                if key in previous:
                    totals[group] += (ticks-previous[key])/hz
                pids[group].append({'pid': int(path.name), 'exe': exe})
            except (OSError, ValueError, IndexError):
                continue
        output.write(json.dumps({'wall_start_s': previous_wall, 'wall_end_s': now,
            'seconds_wall': now-previous_wall, 'cpu_seconds': totals,
            'cores': {k: v/(now-previous_wall) for k,v in totals.items()}, 'processes': pids})+'\n')
        previous, previous_wall = current, now
