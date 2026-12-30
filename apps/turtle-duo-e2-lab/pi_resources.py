#!/usr/bin/env python3
"""Read-only Linux resource sampler; JSONL to stdout (no device access/writes)."""
import argparse
import json
import os
import pathlib
import shutil
import subprocess
import time


def read(path):
    try:
        return pathlib.Path(path).read_text().strip()
    except OSError:
        return None


def counters(path, separator=None):
    result = {}
    for line in (read(path) or '').splitlines():
        parts = line.replace(':', ' ', 1).split(separator)
        if len(parts) >= 2:
            try:
                result[parts[0]] = int(parts[1])
            except ValueError:
                pass
    return result


def cpus():
    result = {}
    for line in (read('/proc/stat') or '').splitlines():
        fields = line.split()
        if fields and fields[0].startswith('cpu'):
            # guest/guest_nice are already included in user/nice.
            v = list(map(int, fields[1:9]))
            result[fields[0]] = (sum(v), v[3] + v[4])
    return result


def cpu_delta(before, after):
    out = {}
    for name, (total, idle) in after.items():
        if name in before:
            dt, di = total - before[name][0], idle - before[name][1]
            out[name] = round(100 * (dt - di) / dt, 3) if dt > 0 else None
    return out


def firmware_flags():
    if not shutil.which('vcgencmd'):
        return None
    try:
        s = subprocess.check_output(['vcgencmd', 'get_throttled'], text=True,
                                    timeout=1, stderr=subprocess.DEVNULL)
        return int(s.strip().split('=')[1], 16)
    except (OSError, ValueError, IndexError, subprocess.SubprocessError):
        return None


def temperature():
    values = []
    for z in pathlib.Path('/sys/class/thermal').glob('thermal_zone*'):
        typ, raw = read(z / 'type'), read(z / 'temp')
        if typ == 'cpu-thermal' and raw is not None:
            try:
                values.append(int(raw) / 1000)
            except ValueError:
                pass
    return max(values) if values else None


def router_cgroup():
    # Existing service, read-only. Missing/permission-denied metrics are null.
    base = pathlib.Path('/sys/fs/cgroup/system.slice/robot-zenohd.service')
    def number(name):
        s = read(base / name)
        return int(s) if s and s.isdigit() else None
    return dict(current=number('memory.current'), peak=number('memory.peak'),
                events=counters(base / 'memory.events'))


def process_pss(pids):
    return {str(pid): counters(f'/proc/{pid}/smaps_rollup').get('Pss') for pid in pids}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--duration', type=float, default=300)
    p.add_argument('--period', type=float, default=1)
    p.add_argument('--pid', action='append', type=int, default=[])
    args = p.parse_args()
    if args.period < 1 or args.duration < args.period:
        p.error('period >= 1 s and duration >= period required')
    if not pathlib.Path('/proc/meminfo').exists():
        p.error('Linux /proc required')
    start = time.monotonic()
    prev_cpu, boot = cpus(), read('/proc/sys/kernel/random/boot_id')
    count = 0
    while True:
        due = start + (count + 1) * args.period
        time.sleep(max(0, due - time.monotonic()))
        now = time.monotonic()
        cur_cpu = cpus()
        mem, vm = counters('/proc/meminfo'), counters('/proc/vmstat')
        disk = shutil.disk_usage('/')
        row = dict(t_s=round(now-start, 6), sample_delay_ms=round((now-due)*1000, 3),
                   cpu_pct=cpu_delta(prev_cpu, cur_cpu), mem_total_kib=mem.get('MemTotal'),
                   mem_available_kib=mem.get('MemAvailable'), swap_free_kib=mem.get('SwapFree'),
                   swap_in_pages=vm.get('pswpin'), swap_out_pages=vm.get('pswpout'),
                   oom_kill=vm.get('oom_kill'), disk_free_bytes=disk.free,
                   cpu_c=temperature(), throttled_flags=firmware_flags(),
                   boot_changed=(read('/proc/sys/kernel/random/boot_id') != boot),
                   psi={k: read('/proc/pressure/'+k) for k in ('cpu','memory','io')},
                   router_cgroup=router_cgroup(), pss_kib=process_pss(args.pid))
        print(json.dumps(row), flush=True)
        prev_cpu = cur_cpu
        count += 1
        if now-start >= args.duration:
            break
        # Never burst samples to catch up after a pause.
        count = max(count, int((now-start)//args.period))


if __name__ == '__main__':
    main()
