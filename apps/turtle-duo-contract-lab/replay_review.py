"""Reconstruct retained ipc_replay repeat 2 without rerunning the campaign.

Input: retained final engineering-review process JSONL. Outputs relative
nanoseconds, not new measurements or an inferred permit-admission trace.
"""
import hashlib
import json
from pathlib import Path
import sys
from lab.contracts import MS


def review(path):
    data=Path(path).read_bytes()
    rows=[]
    for line in data.decode().splitlines():
        try: d=json.loads(line)
        except ValueError: continue
        if d.get('fault')=='ipc_replay' and d.get('repeat')==2: rows.append(d)
    timeline=next(d for d in rows if d['test']=='process_failed_timeline')
    mcu=next(d for d in rows if d['test']=='process_timing' and d['role']=='mcu')
    gate=next(d for d in rows if d['test']=='process_timing' and d['role']=='gate')
    def events(row,name):
        return [v for v in row['events'] if row['event_names'][v[1]]==name]
    last_ack=[e for e in events(mcu,'ack') if e[3]==1][-1]
    enqueue=events(gate,'enqueue')[-1]
    request=timeline['injected_ns']
    expiry=last_ack[4]
    cutoff=timeline['cutoff_ns']
    loop_end=mcu['gap_at_ns']
    gap=round(mcu['max_loop_gap_ms']*MS)
    assert loop_end-gap<expiry<loop_end<cutoff
    assert cutoff-request>150*MS
    return dict(source_sha256=hashlib.sha256(data).hexdigest(),
                fault='ipc_replay',repeat=2,units='relative ns from fault-mode request',
                last_enqueue_event_ns=enqueue[0]-request,
                last_accepted_ack_event_ns=last_ack[0]-request,
                last_original_mcu_lease_expiry_ns=expiry-request,
                mcu_max_loop_gap_start_ns=loop_end-gap-request,
                mcu_max_loop_gap_end_ns=loop_end-request,
                mcu_cpu_in_max_gap_ns=round(mcu['cpu_in_gap_ms']*MS),
                cutoff_post_clear_ns=cutoff-request,
                cutoff_after_lease_expiry_ns=cutoff-expiry,
                cutoff_after_loop_gap_ns=cutoff-loop_end,
                watchdog_target_and_wakeup_recorded=bool(timeline['watchdog_target_ns'] or timeline['watchdog_wakeup_ns']),
                permit_admission_trace_available=False,exact_clear_instruction_time_available=False,
                unchanged_cutoff_limit_ns=150*MS,**{"pass":False})


if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit('usage: replay_review.py <retained final process log>')
    print(json.dumps(review(sys.argv[1]),indent=2))
