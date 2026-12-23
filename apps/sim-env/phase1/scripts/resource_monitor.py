"""One-second process/thread CPU and VM pressure; one core is 100%."""
import json
import os
import time
from pathlib import Path

GROUPS = ('gazebo','nav2','slam','replay_commands','replay_sensors','link_supervisor',
          'sensor_adapter','link_io','velocity_gate','test_driver','bridge','watchdog','monitor','other')
hz = os.sysconf('SC_CLK_TCK')
previous = {}
previous_threads = {}
previous_wall = time.monotonic()
previous_vm = None


def classify(exe, argv):
    if '/lib/slam_toolbox/' in exe: return 'slam'
    if '/lib/nav2_' in exe: return 'nav2'
    if 'link_replay.py' in argv:
        return 'replay_commands' if 'replay_commands' in argv else 'replay_sensors'
    for script, group in [('link_supervisor.py','link_supervisor'),('sensor_adapter.py','sensor_adapter'),
                          ('link_io.py','link_io'),('velocity_gate.py','velocity_gate'),('command_watchdog.py','watchdog'),
                          ('resource_monitor.py','monitor')]:
        if script in argv: return group
    if 'gz sim' in argv or 'gz-sim' in exe: return 'gazebo'
    if 'narrow_test.py' in argv or 'navigation_test.py' in argv or 'mapping_test.py' in argv or 'gate_regression.py' in argv: return 'test_driver'
    if 'parameter_bridge' in exe: return 'bridge'
    return 'other'


def ticks(path):
    fields = path.read_text().split(') ',1)[1].split()
    return int(fields[11])+int(fields[12]), int(fields[19])


def read(path):
    try: return Path(path).read_text().strip()
    except OSError: return None


def vm_sample():
    cpus={}
    for line in Path('/proc/stat').read_text().splitlines():
        fields=line.split()
        if fields[0].startswith('cpu'):
            cpus[fields[0]]=[int(x) for x in fields[1:9]]
    mem={k:int(v.split()[0]) for k,v in (line.split(':',1) for line in Path('/proc/meminfo').read_text().splitlines())}
    return {'cpu_ticks':cpus,'loadavg':read('/proc/loadavg'),
            'memory_kib':{k:mem[k] for k in ('MemTotal','MemAvailable','SwapTotal','SwapFree')},
            'cpu_pressure':read('/proc/pressure/cpu'),'memory_pressure':read('/proc/pressure/memory'),
            'io_pressure':read('/proc/pressure/io'),
            'cgroup_cpu_max':read('/sys/fs/cgroup/cpu.max'),
            'cgroup_cpu_stat':read('/sys/fs/cgroup/cpu.stat'),
            'cgroup_memory_events':read('/sys/fs/cgroup/memory.events')}


with Path('/results/cpu.jsonl').open('w',buffering=1) as output:
    while True:
        time.sleep(1)
        now=time.monotonic()
        elapsed=now-previous_wall
        totals={g:0. for g in GROUPS}
        pids={g:[] for g in GROUPS}
        current={}
        threads={}
        hot=[]
        for path in Path('/proc').glob('[0-9]*'):
            try:
                exe=os.readlink(path/'exe')
                argv=(path/'cmdline').read_bytes().replace(b'\0',b' ').decode(errors='replace')
                group=classify(exe,argv)
                count,start=ticks(path/'stat')
                key=(int(path.name),start)
                current[key]=count
                process_cores=(count-previous[key])/hz/elapsed if key in previous else 0.
                if key in previous: totals[group]+=(count-previous[key])/hz
                # Only executable names are persisted for auxiliary processes.
                pids[group].append({'pid':int(path.name),'start_ticks':start,'exe':exe if group in ('nav2','slam') else Path(exe).name,'cores':process_cores})
                if group=='gazebo':
                    for task in (path/'task').iterdir():
                        tcount,tstart=ticks(task/'stat')
                        tkey=(int(path.name),int(task.name),tstart)
                        threads[tkey]=tcount
                        if tkey in previous_threads:
                            hot.append({'pid':int(path.name),'tid':int(task.name),
                                        'name':(task/'comm').read_text().strip(),
                                        'cores':(tcount-previous_threads[tkey])/hz/elapsed})
            except (OSError,ValueError,IndexError):
                continue
        vm=vm_sample()
        if previous_vm:
            vm['cpu_busy_fraction']={}
            vm['cpu_steal_fraction']={}
            for cpu,values in vm['cpu_ticks'].items():
                delta=[a-b for a,b in zip(values,previous_vm['cpu_ticks'][cpu])]
                total=sum(delta)
                vm['cpu_busy_fraction'][cpu]=(total-delta[3]-delta[4])/total if total else 0
                vm['cpu_steal_fraction'][cpu]=delta[7]/total if total else 0
        output.write(json.dumps({'wall_start_s':previous_wall,'wall_end_s':now,
             'epoch_s':time.time(),'seconds_wall':elapsed,'cpu_seconds':totals,'cores':{g:v/elapsed for g,v in totals.items()},
             'processes':pids,'gazebo_hot_threads':sorted(hot,key=lambda r:r['cores'],reverse=True)[:8],
             'vm':vm})+'\n')
        previous,previous_threads,previous_wall,previous_vm=current,threads,now,vm
