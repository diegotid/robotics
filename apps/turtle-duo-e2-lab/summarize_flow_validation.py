#!/usr/bin/env python3
"""Sanitized scoped E2-FLOW-1 summaries; absent evidence never becomes PASS."""
import argparse
import json
import math
import pathlib
import importlib.util
import sys

from root_cause_probe import stats

_path = pathlib.Path(__file__).resolve().parents[1]/'ros2-link/probe/probe_stats.py'
_spec = importlib.util.spec_from_file_location('e2_flow_probe_stats', _path)
_legacy = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = _legacy
_spec.loader.exec_module(_legacy)


def rows(path):
    return [json.loads(l) for l in path.read_text().splitlines() if l.startswith('{')]


def finite_json(value):
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, dict):
        return {k: finite_json(v) for k,v in value.items()}
    if isinstance(value, (list, tuple)):
        return [finite_json(v) for v in value]
    return value


def build(run):
    profile = json.loads((run/'registered-w0-profile.json').read_text())
    normal = [json.loads(p.read_text()) for p in sorted((run/'w0-normal').glob('normal-*.json'))
              if not p.name.endswith('-process.json')]
    normal_rows = [r for p in sorted((run/'w0-normal').glob('normal-*-requests.jsonl'))
                   for r in rows(p) if r['measured']]
    n = len(normal_rows)
    good = sum(r['usable'] for r in normal_rows)
    useful = [next(x['elapsed_ms'] for x in r['replies'] if x['reason']=='usable')
              for r in normal_rows if r['usable']]
    complete = len(normal)==3 and n>=1000 and all(r['duration_s']>=300 for r in normal)
    interval = None
    if n:
        z = 1.959963984540054
        p = good/n
        center = (p+z*z/(2*n))/(1+z*z/n)
        half = z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/(1+z*z/n)
        interval = dict(low=center-half, high=center+half,
                        assumption='descriptive 95% Wilson interval under independent Bernoulli trials; not a hard bound or burst model')
    faults = [x for p in sorted((run/'w0-faults').glob('faults-?.json'))
              for x in json.loads(p.read_text())]
    f6 = []
    for file in sorted(run.glob('f6-*/result.json')):
        item = json.loads(file.read_text())
        cell = file.parent
        ping_rows, peer_rows = rows(cell/'ping.stdout'), rows(cell/'echo.stdout')
        all_sent = [r for r in ping_rows if r['event']=='send']
        sent = [r for r in all_sent if r['measured']]
        ids = {r['seq'] for r in sent}
        received = [r for r in peer_rows if r['event']=='receive' and r['seq'] in ids]
        tracker = _legacy.PiTracker()
        tracker_by_seq = {}
        for row in peer_rows:
            if row['event']=='receive':
                tracker_by_seq[row['seq']] = tracker.on_ping(row['seq'], row['callback_ns'])
        first_echo = {}
        for row in ping_rows:
            if row['event']=='echo':
                first_echo.setdefault(row['seq'], row)
        samples = []
        for row in all_sent:
            sample = _legacy.Sample(seq=row['seq'], t_send_ns=row['created_ns'], warmup=not row['measured'])
            echo = first_echo.get(row['seq'])
            if echo is not None:
                sample.t_recv_ns = echo['callback_ns']
                sample.pi_rx_count, sample.pi_gaps = tracker_by_seq.get(row['seq'], (0,0))
                sample.pi_gap_ns = echo['peer_gap_ns']
            samples.append(sample)
        if sent:
            legacy = _legacy.summarize(samples, 20)
            legacy.pop('one_way_est_ms', None)
            item['legacy_echo_characterization'] = legacy
            item['original_echo_target_verdict'] = _legacy.evaluate(legacy)
            item['legacy_stale_counter_means'] = 'echo RTT above 250 ms, not authenticated origin age'
        peer_ids = {row['seq'] for row in received}
        echo_ids = set(first_echo)&ids
        item['no_peer_callback_observed'] = len(ids-peer_ids)
        item['peer_callback_observed_without_returned_echo'] = len(peer_ids-echo_ids)
        item['receiver_callback_gap_ms']=stats([r['gap_ms'] for r in received if r['gap_ms'] is not None])
        item['receiver_samples_matched']=len(received)
        item['receiver_publish_ms']=stats([(r['publish_return_ns']-r['publish_entry_ns'])/1e6 for r in received])
        item['observed_due_bracket_width_ms']=stats([(r['observed_due_bracket_ns'][1]-r['observed_due_bracket_ns'][0])/1e6
                                                    for r in sent if r['observed_due_bracket_ns'] is not None])
        item['callback_minus_observed_due_lower_ms']=stats([(r['callback_ns']-r['observed_due_bracket_ns'][0])/1e6
                                                          for r in sent if r['observed_due_bracket_ns'] is not None])
        f6.append(item)
    f6_complete = len(f6)==12 and all(x['ping'] and x['echo'] and x['ping_exit']==0 and x['echo_exit']==0
                                    and not x['teardown_error']
                                    and x['receiver_samples_matched']>0 and x['ping']['measured_echoes']>0
                                    and x['ping']['observer_records_lost']==0 and x['echo']['observer_records_lost']==0
                                    for x in f6)
    return dict(schema_version=1, policy='E2-FLOW-1', prospective_adoption_utc='2026-12-28T23:28:39Z',
                cycle='directed-cycle-1', gate_B='OPEN / NO-GO', E1_changed=False,
                historical_failures_recalculated=False, safety_limits_changed=False,
                postflight=(json.loads((run/'postflight-sanitized.json').read_text())
                            if (run/'postflight-sanitized.json').exists() else None),
                preservation=(dict(total=(preservation := json.loads((run/'preservation-final.json').read_text()))['total'],
                                   unchanged=preservation['unchanged'],
                                   concurrent_document_changes=len(preservation['changed']),
                                   unchanged_e1_code=preservation['unchanged_e1_code'],
                                   historical_bench_jsons_unchanged=preservation['historical_bench_jsons_unchanged'])
                              if (run/'preservation-final.json').exists() else None),
                f4=dict(profile=profile, normal_cells=normal, normal_windows_complete=complete,
                        normal_service_targets_met=(all(x['service_target_pass'] for x in normal) if complete else None),
                        scheduled=n, useful=good, useful_pct=None if not n else 100*good/n,
                        useful_result_latency_ms=stats(useful), conditional_success_interval=interval,
                        fault_checks=[dict(repeat=x['repeat'],case=x['case'],passed=x['passed'],
                                           terminal=x['result']['terminal'],usable=x['result']['usable'],
                                           received_replies=len(x['result']['replies'])) for x in faults],
                        fault_cases=len(faults),fault_passed=sum(x['passed'] for x in faults),
                        production_or_model_qualified=False),
                f6=dict(conditions=f6, complete_clean_provenance_checks=f6_complete,
                        internal_middleware_queue_observed=False, actual_motion_flow=False),
                critical_flows=dict(F0='NOT RUN: networked actual-profile adapter missing; reference guard preserved',
                                    F1='NOT RUN: actual integrated Pi/edge and disconnected stub path missing',
                                    F2='NOT RUN on actual deployment',F3='NOT RUN on actual admitted dependency'),
                F5='NOT RUN: physical phone/AV/charging gates unchanged',
                limitations=['Native loopback W0 service fixture only, no trained model or real provider API.',
                             'Existing host applications/authoring retained; no idle or representative-load guarantee.',
                             'No F0/F1 simultaneous contention, deployed UID/graph/key isolation, resource/power qualification or physical cutoff.',
                             'F6 uses current owner-selected Pi Wi-Fi and a new instrumentation/executor fixture; not a retrospective rerun.',
                             'All historical E1/E2/RCA FAILs and exceptions remain unchanged.'])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run-dir', required=True, type=pathlib.Path)
    p.add_argument('--out', required=True, type=pathlib.Path)
    a = p.parse_args()
    result = build(a.run_dir)
    a.out.write_text(json.dumps(finite_json(result), indent=2, allow_nan=False)+'\n')
    print(json.dumps(dict(normal_windows=len(result['f4']['normal_cells']),
                          scheduled=result['f4']['scheduled'], useful=result['f4']['useful'],
                          fault_checks=result['f4']['fault_cases'],
                          f6_windows=len(result['f6']['conditions']),gate_B=result['gate_B'])))


if __name__ == '__main__':
    main()
