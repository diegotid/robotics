"""Summarize only the new narrow journal; never touch historical result reports."""
import argparse
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
RESULTS=ROOT/'results'
FINAL='nav-final'


def number(value,digits=4):
    return '—' if value is None else f'{value:.{digits}f}'


def build():
    rows=json.loads((RESULTS/'narrow-journal.json').read_text())
    reports={}
    for r in rows:
        path=RESULTS/r['label']/('teleop.json' if 'flat' in r['case'] else 'narrow.json')
        reports[r['label']]=json.loads(path.read_text()) if path.exists() else {}
    valid=[r for r in rows if r['case']==FINAL and r['timing_valid']]
    lines=['# Synthetic narrow-route simulation, 21 December 2026','',
        'This is an arbitrary synthetic layout, not a household floor plan. Only the numeric width and edge parameters in '
        '`worlds/make_narrow.py` constrain it. Passage lengths, arrangement, spawn and goal are invented. '
        'The original corridor generator, nominal Nav2 YAML, saved map and retained phase 1 results are preserved.','',
        '## What was run','',
        'The new world has a bay, a reverse exit, a turn area, numbered passages and two upward square edges. '
        'Raised rigid surfaces continue to the end; there are no drops or departure ramps. '
        'The saved occupancy map is analytically rasterized from the synthetic wall collisions at lidar height; '
        'it is not a measured map or a SLAM mapping result. AMCL uses the existing initialization and tuning.','',
        'The exit is an explicit scripted operator fixture, with odometry heading correction and fixed simulation-time durations, '
        'followed by NavigateToPose to the end. It is not autonomous dock recognition, a Nav2 reverse planner, '
        'or a charging/docking test. Nav2 navigation trials retain the velocity smoother, collision monitor and wall-time watchdog. '
        'Only the watchdog owns the base command. The new clean profile uses no link replay, noise or final freshness gate; '
        'the retained link/gate tests were not rerun. Ground truth judges motion and projected collision clearances, never steering or localization.','',
        'Both support diameters crossed the first edge in rigid contact tests. Mass, friction coefficients, tire geometry and '
        'nominal 5 mm support clearance are retained; changing radius changes the support mounting height and sphere inertia. '
        'These are fixed sliding spheres, not rolling/swivelling casters. Crossing establishes geometry in this solver, '
        'not grip, motor torque, caster grip, rug deformation or rolling resistance.','',
        'The legacy flat `test` passed all 10 checks. A separate opt-in wrapper ran that same test with the stricter timing audit; '
        'the original rest-only average is retained as a setup check and is not counted as a timing-valid narrow experiment.','',
        '## Parameter findings','',
        'The nominal robot radius 0.17 m, inflation radius 0.4 m and default footprint padding 0.01 m failed the dock planning request '
        'on the 0.05 m grid (ComputePathToPose error 208). Raw costmaps show an isolated cleared start cell region surrounded by '
        'inscribed-cost cells. Radius 0.16 m and inflation 0.39 m separately still failed. Inflation is a graded cost field, '
        'not a rule that forbids every passage narrower than twice its radius.','',
        'A 0.025 m grid still failed the dock plan. A 0.01 m grid found plans but exhausted three timing-invalid attempts. '
        'A 0.015 m map and both costmap resolutions found a timing-valid dock plan while retaining radius, padding and inflation. '
        'A 0.02 m grid with padding removed also found a timing-valid plan, but spends 10 mm of padded margin per side; '
        'it is retained as an alternative, not the selected candidate. The selected finer grid spends no geometric footprint clearance '
        'and increases cell count/CPU demand. This is the coarsest tested successful grid with nominal radius and padding; '
        'the exact resolution boundary was not established.','',
        'Three added logger setup attempts failed before motion when a list name was reused for lifecycle requests. '
        'Their missing reports are marked unmeasured, not timing-valid or physical navigation evidence. The logger was corrected '
        'before the final three-slot benchmark.','',
        'The nominal StopFront polygon blocked the exit turn. Front extents 0.35 m and 0.34 m also blocked it; '
        '0.28 m allowed the exit, but a later Nav2 rotation stopped against the outer wall. '
        'The final candidate uses 0.25 m, chosen to fit rotation close to the turn-area centre. '
        'This reduces forward stop-polygon reach by 150 mm compared with 0.40 m. '
        'The polygon still has lateral half-width 0.19 m and rear extent 0.18 m. '
        'It is a simulation candidate, not a validated production safety change; the exact smallest working polygon was not established.','',
        'With the original marking range, Nav2 failed planning after the exit despite an initially connected wall-only route. '
        'The final costmap developed a blocking scan-derived barrier in otherwise free route space. '
        'The chassis settled near 0.056 rad pitch while navigation TF stayed planar. This supports a scan-projection limitation; '
        'the precise rendering/return source was not isolated and floor returns are not proven. '
        'The candidate limits global obstacle marking to 3.5 m (previously 10 m), retaining full saved-map walls and the existing '
        'raytrace range. This loses 6.5 m of dynamic-obstacle marking range. It does not repair lidar/tilt estimation.','',
        'These are the smallest tested alternatives described above, not a globally minimal tuning proof. '
        'No valid failure was replaced by a later success under the same setup.','',
        '## Every attempt','',
        'Acceptance requires overall RTF and every complete consecutive 10 s wall-time window >=0.95, without rounding. '
        'A dash means no complete window or no active NavigateToPose CPU interval. Short planning diagnostics '
        'are not long-window timing evidence. Invalid attempts remain in the journal and are retried up to three times per slot; '
        'a valid failure consumes its slot. CPU is duration-weighted over complete approximately one-second intervals inside the '
        'NavigateToPose action window, includes AMCL and the collision monitor, and retains per-PID/start-time and group details. '
        'Startup, scripted exit and settling are excluded from that action CPU figure, but included in measured RTF.','',
        '| Attempt | Physical / requested check | Timing valid | Overall RTF | Min 10 s | Nav2 mean / peak cores |',
        '|---|---|---|---:|---:|---:|']
    for r in rows:
        cpu=r.get('nav2_cpu')
        status='pass' if r['passed'] else 'FAIL: '+(r.get('error') or 'no report')
        if r['case']=='legacy-flat-check':status='legacy test pass; windows unmeasured'
        timing='unmeasured' if r.get('setup_error') or r['case']=='legacy-flat-check' else str(r['timing_valid'])
        lines.append(f"| {r['label']} | {status} | {timing} | {number(r.get('rtf'))} | {number(r.get('minimum_window_rtf'))} | "+
            (f"{number(cpu['mean_cores'])} / {number(cpu['peak_1s_cores'])}" if cpu else '—')+' |')
    lines+=['','## Final candidate: three valid slots','',
        f"Recorded valid slots: **{len(valid)}**, physical arrivals: **{sum(r['passed'] for r in valid)}**. "
        'Final candidate: Ø50 mm supports, radius 0.17 m, padding 0.01 m, inflation 0.4 m, map/local/global grids 0.015 m, '
        'StopFront front 0.25 m, global obstacle marking range 3.5 m.','',
        '| Slot | Result | Goal error m | Maximum route progress y m | Edges cleared | Nav2 samples / seconds |',
        '|---|---|---:|---:|---|---:|']
    for r in valid:
        p=reports[r['label']];cpu=r.get('nav2_cpu')
        outcome='arrival' if r['passed'] else f"FAIL: action {p.get('action_status')}, error {p.get('action_error_code')}"
        lines.append(f"| {r['repetition']} | {outcome} | {number(p.get('goal_distance_m'))} | {number(p.get('maximum_route_y_m'))} | {p.get('edge_centres_passed')} | "+
            (f"{cpu['samples']} / {number(cpu['seconds_sampled'],3)}" if cpu else '—')+' |')
    if len(valid)==3 and not any(r['passed'] for r in valid):
        lines+=['','**Full-route result: 0/3 arrivals with valid timing.** All three dock plans and scripted exits passed, '
                'but navigation failed before the first passage. Neither edge was reached in these full-route trials. '
                'Logs show intermittent planning failures, collision-monitor STOP during recovery and controller progress '
                'failures, ending in action abort. Final costmaps were connected again in the offline checks of slots 1 and 2, '
                'so a persistent terminal planning barrier is not established. The exact contributions of localization, '
                'scan projection, map discretization and the fixed stop polygon remain unisolated. '
                'The tested changes are insufficient for end-to-end navigation; no working minimum retune has been established. '
                'The two support tests establish isolated first-edge crossing only, and the second edge remains physically '
                'unverified. Do not interpret these navigation failures as a measured motor-torque or rug-grip limit.']
    if valid:
        lines+=['','Nav2 process CPU (mean / sampled peak cores), using the same action windows:', '',
                '| Process | '+' | '.join('Slot '+str(r['repetition']) for r in valid)+' |',
                '|---|'+ '|'.join('---:' for _ in valid)+'|']
        cpus=[json.loads((RESULTS/r['label']/'narrow-cpu.json').read_text()) for r in valid]
        names=sorted({Path(p['exe']).name for c in cpus for p in c['processes'] if p['group']=='nav2'})
        for name in names:
            entries=[]
            for cpu in cpus:
                match=next((p for p in cpu['processes'] if p['group']=='nav2' and Path(p['exe']).name==name),None)
                entries.append(number(match['mean_cores'])+' / '+number(match['peak_1s_cores']) if match else '—')
            lines.append('| '+name+' | '+' | '.join(entries)+' |')
    lines+=['','## Clearances and limits','',
        'The standalone reverse fixture measured 55 mm on each bay side, using the full projected tire/body/support geometry '
        'and recorded 3D orientation. Its turn left/right minima were 162.3 / 181.0 mm. '
        'These are sampled geometric bounds, not force/contact or continuous-time guarantees. '
        'Each trial retains side-specific and conservative projected-AABB wall clearances in `narrow.json`; '
        'successful navigation additionally checks every passage and whole-route clearance. '
        'The physical tire width is 0.29 m; nominal circular planner radius adds 25 mm per side beyond that half-width, '
        'and default padding adds a further 10 mm. No radius reduction is recommended from these trials.','',
        'Still unverified: rug friction, pile deformation and rolling resistance, real caster grip and swivelling, '
        'motor torque/current/thermal limits, the real lidar and its mounting/tilt/noise/material response, the real dock '
        'and charging hardware, dock localization/recognition, real safety stopping distance with a changed polygon, '
        'payload variation, network impairment on this route, hardware reliability and general repeatability. '
        'No hardware, internet at runtime, package downloads, commit, push or staging was used.','',
        '## Reproduction and artifacts','',
        'From the repository root, with the existing offline image and Colima running:', '', '```sh',
        'python3 apps/sim-env/phase1/scripts/run_narrow.py flat-strict edge30 edge50 dock nav-nominal',
        'python3 apps/sim-env/phase1/scripts/run_narrow.py nav-final --repetitions 3',
        'python3 apps/sim-env/phase1/scripts/report_narrow.py --write', '```','',
        'The first command retains valid slots on resume; it does not rerun them. Diagnostic case names in '
        '`run_narrow.py` reproduce the additional journal rows with fresh labels. Direct new runs use '
        '`PHASE1_SUPPORT_RADIUS=0.025 PHASE1_NARROW_TUNING=front25-grid15-range35 bash apps/sim-env/phase1/run.sh narrow-nav NEW_LABEL`. '
        '`PHASE1_WORLD=narrow` also selects the variant for `world`/`model`. New narrow result labels cannot overwrite an existing folder. '
        'Old modes and the default corridor remain available.','',
        'All raw evidence is ignored under `results/`: `narrow-journal.json`, per-attempt `narrow.json`, `trace.json`, '
        '`commands.json`, `plans.json`, `requested-commands.json`, raw/final costmaps, generated model/world/map/parameters, '
        '`cpu.jsonl` and `narrow-cpu.json`. Earlier attempts predate some diagnostic fields; absent evidence is not inferred. '
        'The initial hash manifest in `results/narrow-audit/retained-sha256.json` protects every pre-existing result file. '
        'The historical closure runner was not executed.']
    return '\n'.join(lines)+'\n'


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--write',action='store_true');args=parser.parse_args()
    result=build()
    (RESULTS/'narrow-summary.md').write_text(result)
    if args.write:
        rows=json.loads((RESULTS/'narrow-journal.json').read_text())
        assert {r['repetition'] for r in rows if r['case']==FINAL and r['timing_valid']}=={1,2,3}, 'Final benchmark incomplete'
        (ROOT/'NARROW_RESULTS.md').write_text(result)
    else:print(result)


if __name__=='__main__':main()
