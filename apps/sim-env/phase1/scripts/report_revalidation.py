"""Generate every-attempt revalidation tables without modifying historical results."""
import argparse
import json
from pathlib import Path
import statistics as st
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
RESULTS=ROOT/'results'
rows=json.loads((RESULTS/'timing-revalidation-journal.json').read_text())
new=[x for x in rows if x['origin']!='retained original']
old_invalid=[('matrix-link200-1','navigate'),('matrix-link200-obstacle-1','obstacle'),
 ('matrix-bad-1','navigate'),('matrix-bad-2','navigate'),('matrix-bad-3','navigate'),
 ('matrix-stall-1','navigate'),('matrix-stall-obstacle-1','obstacle'),
 ('matrix-outage1-1','navigate'),('matrix-outage1-2','navigate'),('imperfect-3','navigate')]


def report(label,mode='navigate'):
    return json.loads((RESULTS/label/(mode+'.json')).read_text())


def f(x,d=3):return '—' if x is None else f'{x:.{d}f}'


def table(headers,records):
    return ['| '+' | '.join(headers)+' |','|'+'|'.join('---' for _ in headers)+'|']+['| '+' | '.join(map(str,row))+' |' for row in records]


def cpu(label,mode='navigate'):
    r=report(label,mode);ss=[json.loads(line) for line in (RESULTS/label/'cpu.jsonl').read_text().splitlines()]
    a=[s for s in ss if r['navigation_wall_start_s']<=s['wall_start_s'] and s['wall_end_s']<=r['navigation_wall_end_s']]
    return sum(s['cpu_seconds']['nav2'] for s in a)/sum(s['seconds_wall'] for s in a)


loads={}
for row in new:
    folder=RESULTS/row['label']
    with (folder/'load-summary.log').open('w') as log:
        subprocess.run([sys.executable,str(ROOT/'scripts/summarize_load.py'),str(folder)],stdout=log,check=True)
    loads[row['label']]=json.loads((folder/'load-summary.json').read_text())
new.sort(key=lambda x:json.loads((RESULTS/x['label']/'host-profile.json').read_text())['wall_start_s'])
linked=[v for k,v in loads.items() if 'imperfect' not in k]
probe=loads['rtf-profile-bad-1']
lines=['## RTF diagnosis, timing revalidation and outage boundary, 19 December 2026','',
'This follow-up supplements the preceding historical tables. Original valid trials were retained, original invalid reports were not overwritten or reclassified, and every new attempt is shown below. The base, Nav2/AMCL, watchdog, replay implementation and CSVs were not retuned. All runtime containers used `--network none`. Colima was running when checked first; it was neither restarted nor resized.','',
'### Step 1: measured load and limits of the diagnosis','',
'The first run was the previously invalid bad-trace/seed-1 slot, instrumented before any other replacement. It then served as that slot’s timing-valid replacement rather than being repeated. The one-second guest monitor separates process groups and Gazebo threads, `/proc/stat` CPU utilization, PSI pressure, available memory, swap and cgroup throttling. Mac `top` samples every 2 s, stores process names without arguments, and excludes its first baseline sample. Per-process CPU uses complete samples inside NavigateToPose; Mac idle covers the whole container lifetime, including startup. One core is 100% CPU.','']
records=[]
for group in ('gazebo','nav2','replay_commands','replay_sensors','link_supervisor','sensor_adapter','bridge','watchdog','link_io','test_driver','monitor'):
    vals=[r['cpu'][group]['mean_cores'] for r in linked if group in r['cpu']]
    initial=probe['cpu'].get(group,{})
    records.append([group,f(initial.get('mean_cores')),f(initial.get('peak_1s_cores')),f(min(vals))+'–'+f(max(vals))])
lines+=table(['Component','Diagnostic mean cores','Diagnostic peak 1 s cores','Range of run means, new linked trials'],records)
vm=probe['vm'];mac=probe['mac']
lines+=['', 'The diagnostic RTF was '+f(probe['rtf'])+' overall / '+f(probe['min_window_rtf'])+' minimum complete 10 s. Supervisor CPU below the sampled CPU accounting resolution rounds to zero; it is not a claim that the process has no cost. The first three runs grouped the test driver under `other`; later runs identify it explicitly. Tagged linked-trial test-driver means were '+f(min(r['cpu']['test_driver']['mean_cores'] for r in linked if 'test_driver' in r['cpu']))+'–'+f(max(r['cpu']['test_driver']['mean_cores'] for r in linked if 'test_driver' in r['cpu']))+' cores. The harness therefore contributes material guest CPU load; the monitor itself is separately measured. SLAM was inactive in saved-map AMCL trials.','']
lines+=table(['Resource','Diagnostic measurement'],[
 ['Allocation','Mac: 8 CPUs / 32 GiB; Colima: 4 vCPUs / 8,308,363,264 bytes'],
 ['Guest CPU busy, mean / peak',f(vm['cpu_busy_fraction_mean']*100,1)+'% / '+f(vm['cpu_busy_fraction_peak']*100,1)+'%'],
 ['Guest CPU PSI some, measured interval',f(vm['cpu_pressure_some_fraction']*100,1)+'%'],
 ['Guest available memory minimum / swap used',str(vm['memory_available_min_kib'])+' KiB / 0 KiB'],
 ['Guest CPU quota / throttle count increase',vm['cpu_max']+' / '+str(vm['throttling_delta']['nr_throttled'])],
 ['Guest reported steal / memory PSI / IO PSI',f(vm['steal_fraction_peak'])+' / '+f(vm['memory_pressure_some_fraction'])+' / '+f(vm['io_pressure_some_fraction'])],
 ['Mac CPU idle, mean / minimum',f(mac['idle_percent_mean'],1)+'% / '+f(mac['idle_percent_min'],1)+'%'],
 ['Gazebo hottest sampled thread',f(probe['gazebo_hottest_thread']['cores'])+' cores'],
 ['Thermal/performance warnings','No warning level recorded by pmset before/after; CPU frequency was not measured']])
lines+=['',f"Across all {len(linked)} new linked trials, guest CPU busy means ranged {min(v['vm']['cpu_busy_fraction_mean'] for v in linked)*100:.1f}–{max(v['vm']['cpu_busy_fraction_mean'] for v in linked)*100:.1f}%; Mac whole-trial idle means ranged {min(v['mac']['idle_percent_mean'] for v in linked):.1f}–{max(v['mac']['idle_percent_mean'] for v in linked):.1f}%. No new trial missed the timing limits. Background pmd, Spotlight/mds, WindowServer, terminal and Codex/UI processes continued to run. Spotlight reached about one core during link200. No other workload was deliberately launched and no unrelated process was stopped. Run averages show Mac CPU headroom, but a 2 s sample in outage175 repetition 3 had only 4.79% idle (95.21% busy), during navigation. At that time the visible processes included the VM, pmd, indexing, display and endpoint/security-management services. The nearest guest CPU sample was about 82.5% busy. The run still passed at overall RTF 0.986 / minimum 10 s 0.979; this overlap does not establish a causal bottleneck, and the top-12 process list is not a full attribution of host CPU. Guest runnable-task contention was measured, with CPU PSI despite average utilization below four full cores. No guest swap use or cgroup throttling was observed. Mac sampled swap-in/out interval totals were {sum(v['mac']['swapins_interval_sum'] for v in linked)} / {sum(v['mac']['swapouts_interval_sum'] for v in linked)}. These are measurements of the new runs, not retroactive evidence about the previous 0.691 RTF window.",'',
'**Historical cause remains unverified.** The old dips did not recur, so there is no measured low-RTF interval to correlate with the new component/host samples. The data show guest scheduling pressure and substantial test-driver overhead; they do not prove that either caused the historical drops. No one-second Gazebo-thread saturation, guest memory exhaustion or cgroup throttling was observed. Short Mac CPU-busy bursts were observed, so average headroom cannot rule out brief host contention. No new RTF violation occurred during them. Reported zero guest steal is not proof against every host scheduling pause.','',
'**VM proposal, not applied:** a controlled 4-to-6-vCPU comparison could test whether more guest burst capacity reduces the observed runnable-task pressure. It might help guest pressure; it is not established as a cure for the old dips, cannot speed a serial task by itself, and could reduce Mac headroom during background bursts. Existing 4-vCPU runs met timing, so resizing was not required for this task. Any resize/restart requires explicit permission; no resize, restart, CPU affinity or priority change was made.','',
'### Step 2: original invalid attempts and replacements','',
'`config/degradation_criteria.json` specifies `timing_valid_minimum_rtf: 0.95` without a separate window threshold. Following its existing interpretation, **both overall RTF and every complete 10 s window must be at least 0.95**. This is stricter than the suggested 0.90 window floor. The criteria file is unchanged; the helper now reads those limits instead of embedding constants. Reports include the limits used. Behavioral trials finish under report policy, but the runner accepts a slot only after checking timing independently. A timing-valid navigation failure would count as a measured failure, not trigger a retry. Each invalid slot has a three-attempt cap.','',
'The original invalid attempts remain part of the record:','']
records=[]
for label,mode in old_invalid:
    r=report(label,mode)
    records.append([label,r['pass'],f(r['rtf']),f(min(w['rtf'] for w in r['rtf_windows'])), 'invalid, retained'])
lines+=table(['Historical attempt','Physical pass','Overall RTF','Min 10 s RTF','Timing disposition'],records)
lines+=['','Every new step-2 attempt, in execution order (diagnostic included):','']
records=[]
for row in new:
    if row['step']!=2:continue
    r=report(row['label'],row['mode'])
    records.append([row['label'],row['attempt'],row['pass'],f(r['goal_distance_m']),f(r['navigation_wall_end_s']-r['navigation_wall_start_s'],2),f(cpu(row['label'],row['mode'])),f(r['rtf']),f(row['minimum_window_rtf']),row['timing_valid']])
lines+=table(['Attempt label','New attempt','Physical pass','Goal error m','Goal time s','Nav2 cores','RTF','Min 10 s','Timing valid'],records)
lines+=['','Each invalid slot needed **one new attempt**, hence two historical attempts including its preceding invalid original. There were **10 new step-2 trials**, all timing-valid, and no new invalid attempts to hide or discard. Seven valid original navigation slots were retained.','']
records=[]
for case in ('link200','bad','stall','outage1','imperfect'):
    rs=[r for r in rows if r['step']==2 and r['case']==case and r['mode']=='navigate']
    valid=[r for r in rs if r['timing_valid']]
    retained=[r for r in rs if r['origin']=='retained original']
    added=[r for r in rs if r['origin']!='retained original']
    records.append([case,len(retained),len(added),str(sum(r['pass'] for r in valid))+'/3',', '.join(str(r['rep']) for r in retained) or 'none'])
lines+=table(['Case','Valid originals kept','New attempts','Timing-valid physical arrivals','Original repetitions kept'],records)
lines+=['','Obstacle replacements (one new attempt each; original valid obstacle cases were not rerun):','']
records=[]
for row in new:
    if row['mode']!='obstacle':continue
    r=report(row['label'],'obstacle');o=r['obstacle']
    records.append([row['case'],r['pass'],f(o['conservative_body_clearance_m'],6),f(o['final_one_second_drift_m'],6),o['watchdog_expired_at_stop'],f(r['rtf']),f(row['minimum_window_rtf'])])
lines+=table(['Case','Stop passed','Clearance m','Final 1 s drift m','WD expired at final stop','RTF','Min 10 s'],records)
lines+=['','### Step 3: outage boundary, every attempt','',
'The new profiles change only configured synthetic outage length: 1.25 / 1.50 / 1.75 s. All retain the previous imperfections, 50 ms base delay each way, FIFO hold, event placement, route, watchdog and Nav2 settings. Each seed is used once per length. Every slot allowed up to three timing attempts; all nine needed only one.','']
records=[]
for row in new:
    if row['step']!=3:continue
    r=report(row['label'])
    records.append([row['label'],row['pass'],f(r['goal_distance_m']),f(r['goal_heading_error_rad']),f(r['navigation_wall_end_s']-r['navigation_wall_start_s'],2),str(r['action_status'])+'/'+str(r['action_error_code']),str(r['watchdog_expirations'])+'/'+str(r['watchdog_moving_expirations'])+'/'+str(r['physical_stops']),f(cpu(row['label'])),f(r['rtf']),f(row['minimum_window_rtf'])])
lines+=table(['Attempt (all a1, timing-valid)','Physical goal','Error m','Yaw error rad','Goal time s','Action/status error','WD/moving WD/stops','Nav2 cores','RTF','Min 10 s'],records)
lines+=['','WD includes the idle expiry after completion; every new boundary run had one moving expiry. Stops use the original observed-stationary-bout ≥0.2 s definition and include goal/rotation stops, so they are not a count of watchdog events alone. No new boundary goal was rejected or aborted. All nine returned action status 4 / error 0. The watchdog intentionally stopped the robot during loss; it did not malfunction.','',
'**Longest tested outage with 3/3 timing-valid ground-truth arrivals: 1.75 s.** The 1.25, 1.50 and 1.75 s cases each passed 3/3. The revalidated 1 s case also passed 3/3. The first tested navigation failure remains **2 s**, using the original timing-valid data: 1/3 arrivals, with no rerun. The 5 s result remains 0/3, also not rerun. Therefore failure was first observed at the 2 s tested point; the transition lies between tested points only as an empirical bound, not a proven monotone or deterministic threshold.','',
'The retained 2 s failures are diagnosed from their existing logs: action status 6 / error 102; the controller reports transform data too old converting map to odom, then fails to transform the end pose and aborts FollowPath/NavigateToPose. Requested data times exceeded available transform times by 1.012 s and 1.037 s. The unchanged RPP transform tolerance is 0.3 s (AMCL transform tolerance 1.0 s). This is a TF-freshness failure in the controller path; watchdog expiry is the expected local safety response and is not the navigation abort itself. The successful 2 s repetition shows variability between repetitions; contributions from event phase, scheduling and noise were not isolated. No transform tolerance, controller, watchdog or freshness policy was retuned.','',
'The 1.75 s number is conditional on this short route, one event placement, three seeds, symmetric simulated FIFO hold and a local undelayed collision monitor. It is an arrival/recovery bound, **not an uninterrupted-operation or safe-link budget**: even 1 s causes a moving watchdog expiry. Outages between 1.75 and 2 s, alternate phase alignment and larger samples remain untested. Buffered commands are still receipt-based and can re-arm the watchdog after release; production no-automatic-resume behavior is not established.','',
'### Commands run, artifacts and remaining limits','',
'Commands were run from the repository root:','',
'```bash',
'colima status',
"docker info --format 'VM CPUs={{.NCPU}} memory_bytes={{.MemTotal}}'",
"docker ps --format '{{.Names}} {{.Status}}'",
'sysctl hw.ncpu hw.physicalcpu hw.memsize',
'pmset -g therm',
'top -l 2 -s 1 -n 12 -o cpu -stats pid,command,cpu,threads',
'python3 apps/sim-env/phase1/scripts/profile_trial.py navigate rtf-profile-bad-1 bad 1',
'python3 apps/sim-env/phase1/scripts/revalidate_timing.py 2',
'python3 apps/sim-env/phase1/scripts/revalidate_timing.py 3',
'python3 apps/sim-env/phase1/scripts/report_revalidation.py --readme',
'bash -n apps/sim-env/phase1/run.sh apps/sim-env/phase1/scripts/session.sh',
'git diff --check',
'git status --short',
"docker image inspect robotics/sim-env:jazzy --format '{{.Id}}'",
'```','',
'The runner invokes `profile_trial.py MODE LABEL PROFILE SEED` for every new label in the tables. Each wrapper invokes `bash apps/sim-env/phase1/run.sh MODE LABEL mapping-1 PROFILE SEED`, starts the 2 s Mac sampler, reads capacity/thermal state and preserves the exact arguments in `host-profile.json` with repository-relative paths. `summarize_load.py RESULTS_FOLDER` was run for all 19 new trials; the report generator repeats only offline summarization. Initial host inspection was blocked by the sandbox and was rerun with approved permissions; that was not a failed simulation attempt.','',
'Raw data stay under ignored `results/<label>/`: Mac top samples, host metadata, guest CPU/thread/pressure samples, ground truth, replay and navigation logs. [results/timing-revalidation-journal.json](results/timing-revalidation-journal.json) records every slot/attempt and retention decision. Each new folder has `load-summary.json`. Impossible Mac per-process top counter values above 800% on this 8-CPU host are explicitly excluded in those summaries and retained in raw logs; they are not used as evidence of actual CPU consumption. Aggregate idle measurements remain separately reported.','',
'No new timing-invalid attempt occurred and no repetition reached its three-attempt cap. Original invalid trials remain above and in the preceding matrix. Python syntax, shell syntax, diff whitespace and result-consistency checks were run. The existing image ID remained `sha256:52e95701be7a1dd31e6917d550b330ea120ba6caa1b775d355f70ce8bf674616`; no simulation containers remained afterwards. No packages, hardware, commit, push or staging were used. Unrelated existing files were left untouched.','',
'Remaining unverified: the historical cause of RTF drops; a controlled VM-resize benefit; CPU frequency/thermal throttling at finer resolution; active SLAM CPU under link impairment (SLAM remained inactive); longer/full-trace and asymmetric-link behavior; finer outage points and phase alignment; production rejection of stale queued commands and stop-without-automatic-resume. Current real-time revalidation replaces the old timing limitation for the selected cases, not those broader limits.','',
'Work stops after step 3.']
text='\n'.join(lines)+'\n'
(RESULTS/'timing-revalidation-report.md').write_text(text)
(RESULTS/'timing-revalidation-loads.json').write_text(json.dumps(loads,indent=2)+'\n')
parser=argparse.ArgumentParser();parser.add_argument('--readme',action='store_true');args=parser.parse_args()
if args.readme:
    path=ROOT/'README.md';marker='<!-- timing-revalidation -->'
    previous=path.read_text().split(marker)[0].rstrip()
    path.write_text(previous+'\n\n'+marker+'\n'+text)
print('Reported',len(new),'new trials and',len(old_invalid),'historical invalid trials; originals retained:',len(rows)-len(new))
