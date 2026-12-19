"""Summarize measured component CPU, guest pressure and Mac activity."""
import argparse
import json
from pathlib import Path
import re
import statistics as st

parser=argparse.ArgumentParser()
parser.add_argument('folder',type=Path)
args=parser.parse_args()
p=args.folder
r=json.loads(next(p.glob('navigate.json'),p/'obstacle.json').read_text())
samples=[json.loads(line) for line in (p/'cpu.jsonl').read_text().splitlines() if line.strip()]
start,end=r['navigation_wall_start_s'],r['navigation_wall_end_s']
a=[x for x in samples if start<=x['wall_start_s'] and x['wall_end_s']<=end]
seconds=sum(x['seconds_wall'] for x in a)
summary={'run':p.name,'pass':r['pass'],'rtf':r['rtf'],
 'min_window_rtf':min((x['rtf'] for x in r.get('rtf_windows',[])),default=None),
 'timing_valid':r['timing_valid'],'sampled_navigation_wall_s':seconds,
 'cpu':{g:{'mean_cores':sum(x['cpu_seconds'][g] for x in a)/seconds,
           'peak_1s_cores':max(x['cores'][g] for x in a)} for g in a[0]['cores']}}
v=[x for x in a if x['vm'].get('cpu_busy_fraction')]
summary['vm']={'cpu_busy_fraction_mean':st.mean(x['vm']['cpu_busy_fraction']['cpu'] for x in v),
 'cpu_busy_fraction_peak':max(x['vm']['cpu_busy_fraction']['cpu'] for x in v),
 'max_core_busy_fraction':max(value for x in v for key,value in x['vm']['cpu_busy_fraction'].items() if key!='cpu'),
 'steal_fraction_peak':max(x['vm']['cpu_steal_fraction']['cpu'] for x in v),
 'memory_available_min_kib':min(x['vm']['memory_kib']['MemAvailable'] for x in v),
 'swap_used_max_kib':max(x['vm']['memory_kib']['SwapTotal']-x['vm']['memory_kib']['SwapFree'] for x in v),
 'cpu_max':v[-1]['vm']['cgroup_cpu_max'],
 'loadavg_end':v[-1]['vm']['loadavg']}
for key in ('cpu_pressure','memory_pressure','io_pressure'):
    def total(s):
        return int(re.search(r'some .*total=(\d+)',s or '').group(1))
    summary['vm'][key+'_some_fraction']=(total(v[-1]['vm'][key])-total(v[0]['vm'][key]))/1e6/(v[-1]['wall_end_s']-v[0]['wall_end_s'])
def stat(x,key):
    return {k:int(val) for k,val in (line.split() for line in x['vm'][key].splitlines())}
first,last=stat(v[0],'cgroup_cpu_stat'),stat(v[-1],'cgroup_cpu_stat')
summary['vm']['throttling_delta']={k:last.get(k,0)-first.get(k,0) for k in ('nr_throttled','throttled_usec')}
hot=[t for x in a for t in x['gazebo_hot_threads']]
summary['gazebo_hottest_thread']=max(hot,key=lambda t:t['cores']) if hot else None
procs={}
for x in a:
 for group,processes in x['processes'].items():
  for process in processes:
   if 'cores' in process:
    key=group+':'+process['exe']+':'+str(process['pid'])
    procs.setdefault(key,[]).append(process['cores'])
summary['process_cpu_means']={k:st.mean(vals) for k,vals in sorted(procs.items(),key=lambda kv:st.mean(kv[1]),reverse=True)}
blocks=(p/'mac-top.log').read_text().split('Processes:')[2:]
idle=[];mac={};anomalies=[];swapins=[];swapouts=[]
for block in blocks:
 for destination,pattern in ((swapins,r'\((\d+)\) swapins'),(swapouts,r'\((\d+)\) swapouts')):
  match_swap=re.search(pattern,block)
  if match_swap:destination.append(int(match_swap.group(1)))
 match=re.search(r'CPU usage:.*?([\d.]+)% idle',block)
 if match:idle.append(float(match.group(1)))
 for pid,name,cpu in re.findall(r'^\s*(\d+)\s+(\S+)\s+([\d.]+)\s+\d',block,re.M):
  if float(cpu)>800:
   anomalies.append({'process':name,'reported_cpu_percent':float(cpu)})
  else:
   mac.setdefault(name,[]).append(float(cpu))
summary['mac']={'scope':'entire container lifetime, first top sample excluded',
 'excluded_top_counter_anomalies':anomalies,
 'swapins_interval_sum':sum(swapins),'swapouts_interval_sum':sum(swapouts),
 'idle_percent_mean':st.mean(idle) if idle else None,'idle_percent_min':min(idle) if idle else None,
 'top_visible_process_cpu':{k:{'mean_percent_when_visible':st.mean(vals),'peak_percent':max(vals)} for k,vals in sorted(mac.items(),key=lambda kv:max(kv[1]),reverse=True)}}
(p/'load-summary.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps(summary,indent=2))
