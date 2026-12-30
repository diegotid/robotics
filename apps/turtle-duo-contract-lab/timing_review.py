"""Reconstruct two retained failures; no new trials or timestamp substitution.

Usage: python3 timing_review.py <retained-process-log>
All output identifies measurements, source-dependent reconstructions and model
assumptions separately. Input is synthetic laboratory evidence, never hardware.
"""
import ast
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import sys
from lab.contracts import MS
from lab.timing import WatchdogTiming, dispatch_decision


def review(path):
    data=Path(path).read_bytes()
    rows=[]
    for line in data.decode().splitlines():
        try:value=json.loads(line)
        except ValueError:continue
        if isinstance(value,dict):rows.append(value)
    def row(test,fault,repeat,role=None):
        return next(v for v in rows if v.get('test')==test and v.get('fault')==fault
                    and v.get('repeat')==repeat and (role is None or v.get('role')==role))
    def events(value,name):
        return [v for v in value['events'] if value['event_names'][v[1]]==name]
    gate=row('process_timing','gateway_suspend',7,'gate')
    mcu=row('process_timing','gateway_suspend',7,'mcu')
    challenge=next(v for v in events(gate,'challenge') if v[2]==5)
    origin,expiry=challenge[3:5]
    post_enqueue=next(v[0] for v in events(gate,'send') if v[2]==5)
    rejected=next(v for v in events(mcu,'ack') if v[2]==6 and v[3]==0)
    replacement=next(v for v in events(mcu,'challenge') if v[2]==6)
    # In the retained source the packet-processing stamp is reused for this
    # immediately following issue_challenge call. This is reconstruction, not
    # a directly logged recv timestamp; ACK/event logging happens afterwards.
    processing=replacement[3]
    timeline=row('process_failed_timeline','mcu_kill',8)
    failure=row('process_case_failure','mcu_kill',8)
    measured_latency=int(Decimal(str(ast.literal_eval(failure['detail'])[-1]))*MS)
    cutoff,target,wakeup=(timeline[k] for k in ('cutoff_ns','watchdog_target_ns','watchdog_wakeup_ns'))
    inferred_request=cutoff-measured_latency
    heartbeat=target-145*MS
    model=WatchdogTiming(inferred_request,heartbeat,wakeup-target,cutoff-wakeup)
    if model.latency!=measured_latency or model.passes:
        raise ValueError('retained native failure reconstruction mismatch')
    return {
        'source_sha256':hashlib.sha256(data).hexdigest(),
        'gateway_control':{
            'classification':'invalid positive control; no gateway fault was injected',
            'relative_origin':'challenge creation',
            'measured_challenge_expiry_ns':expiry-origin,
            'measured_post_enqueue_event_ns':post_enqueue-origin,
            'measured_rejected_ack_event_ns':rejected[0]-origin,
            'source_reconstructed_processing_stamp_ns':processing-origin,
            'receipt_timestamp_directly_logged':False,
            'enqueue_syscall_start_directly_logged':False,
            'ack_event_is_not_receipt':True,
            'processing_after_original_expiry_ns':processing-expiry,
            'counterfactual_check_at_post_enqueue_event':dispatch_decision(post_enqueue,origin+100*MS,expiry),
            'counterfactual_is_actual_rerun':False,
        },
        'native_cutoff':{
            'classification':'measured FAIL; environment progress bound missing',
            'measured_request_to_cutoff_ns':measured_latency,
            'request_reconstructed_from_cutoff_and_latency_ns':inferred_request,
            'last_heartbeat_reconstructed_from_target_ns':heartbeat,
            'heartbeat_age_at_request_ns':inferred_request-heartbeat,
            'measured_detection_lateness_ns':wakeup-target,
            'measured_post_clear_capture_after_wakeup_ns':cutoff-wakeup,
            'earliest_possible_clear_latency_ns':wakeup-inferred_request,
            'post_clear_clock_capture_is_not_exact_instruction_time':True,
            'analytical_available_lateness_and_work_ns':model.available_lateness_and_work,
            'analytical_reconstructed_latency_ns':model.latency,
            'unchanged_limit_ns':150*MS,'pass':model.passes,
            'guest_vs_hypervisor_delay_attribution':'not identifiable from this trace',
        },
        'conditional_model':{
            'formula':'cutoff-fault = 145 ms - heartbeat_age + detection_lateness + clear_work',
            'condition':'detection_lateness + clear_work <= 5 ms + heartbeat_age',
            'dispatch_reserve_ns':5*MS,'queue_reserve_ns':2_500_000,'serial_reserve_ns':2_500_000,'dispatch_reserve_status':'[H], not a measured guarantee',
            'unbounded_descheduling_can_meet_unconditional_150_ms':False,
        },
    }


if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit('usage: timing_review.py <retained-process-log>')
    print(json.dumps(review(sys.argv[1]),indent=2))
