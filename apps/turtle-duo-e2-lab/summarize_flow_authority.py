"""Sanitized directed F0-F3 integration evidence; never a gate-B aggregator."""
import argparse
import hashlib
import json
from pathlib import Path


def records(path):
    return [json.loads(x) for x in path.read_text().splitlines() if x.startswith('{')]


def maximum(values):
    return max(values,default=None)


def summarize_cell(path):
    result=json.loads((path/'result.json').read_text());s=result.get('supervisor') or {};e=result.get('edge') or {}
    pi=records(path/'pi.stdout');edge=records(path/'edge.stdout')
    valid=[x for x in pi if x.get('event')=='permit' and x['accepted']]
    rejected=[x for x in pi if x.get('event')=='permit' and not x['accepted']]
    goals=[x for x in pi if x.get('event')=='goal' and x['accepted']]
    stops=[x for x in pi if x.get('event')=='semantic_stop' and x['had_grant']]
    stop=stops[0] if stops else None
    entered=goals[0]['at_ns'] if goals else None
    leave=stop['stamp_ns'] if stop else None
    active=[x for x in pi if entered is not None and x.get('role')=='gate' and x.get('event')=='control_iteration' and entered<=x['at_ns']<=(leave or 2**64)]
    gap=maximum([(b['last_valid_ns']-a['last_valid_ns'])/1e6 for a,b in zip(valid,valid[1:])])
    cutoff=s.get('cutoff_ns');injected=s.get('injected_ns')
    writes=[x for x in pi if x.get('event')=='write']
    dispatch={x['values'][0]:x['values'][1:] for x in pi if x.get('event')=='dispatch_bound'}
    processing=[x for x in pi if x.get('role')=='stub' and x.get('event')=='processed' and x['kind'] in (1,2) and x['accepted']]
    matched=[]
    for x in processing:
        if x['seq'] in dispatch:
            bound,write_deadline=dispatch[x['seq']]
            matched.append(dict(seq=x['seq'],lease_before_authority=x['lease_ns']<=bound,
                                lease_margin_ms=(bound-x['lease_ns'])/1e6,
                                lease_due_ns=x['lease_ns']))
    beam_ticks=[t for x in pi if x.get('event')=='evidence' and injected for t in x['beam_ticks_ns'] if 0<t<=injected]
    beam_deadline=max(beam_ticks)+298_000_000 if beam_ticks else None
    last_command=processing[-1] if processing else None
    beam_chain=bool(last_command and beam_deadline and cutoff and last_command['seq'] in dispatch and dispatch[last_command['seq']][0]==beam_deadline and last_command['lease_ns']<=beam_deadline and last_command['lease_ns']<=cutoff<=beam_deadline)
    positive_time=s.get('positive_qualified_ns')
    early_rejects=[x for x in rejected if positive_time and positive_time<=x['entry_ns']<x['before_deadline_ns'] and x['before_deadline_ns']==x['after_deadline_ns']]
    observer_roles={x['role'] for z in [pi,edge] for x in z if x.get('event')=='observer_end'}
    clean=(observer_roles=={'gate','gateway','stub','edge'} and result.get('parse_complete',True) and result['exits']=={'edge':0,'pi':0} and not result['teardown_errors'] and result['observer_lost']==0 and set(s.get('process_exits',{}))=={'watchdog','stub','gateway','gate'} and all(x==0 for x in s['process_exits'].values()))
    denied=e.get('old_goal_denied',False) and e.get('fresh_old_epoch_goal_denied',False)
    closure=e.get('terminal_received',False) and e.get('terminal')==2 and e.get('reason')==27 and e.get('stopped_confirmed') is False
    prerequisites=clean and s.get('positive_control',False) and e.get('admitted',False)
    scenario=result['scenario']
    stop_precedes_cutoff=bool(stop and cutoff and positive_time and positive_time<=stop['stamp_ns']<=cutoff)
    predicate=False;detail='No scoped qualifying predicate satisfied.'
    if scenario=='parked':
        predicate=clean and s.get('parked_ready',False) and not s.get('gate_fault',False) and s.get('requested_gate_reason')=='NONE' and e.get('parked_authenticated',False) and e.get('fresh_unarmed_goal_denied',False)
        detail='Fresh synthetic supervised pairing/map, usable disarmed query, signed unarmed grant denied; no local ARM.'
    elif scenario=='startup_bad_clock':
        predicate=clean and s.get('startup_fault_observed',False) and not s.get('armed',False) and not s.get('positive_ever',False) and not e.get('admitted',False) and e.get('startup_clock_denied',False) and e.get('fresh_unarmed_goal_denied',False)
        detail='Bad initial authenticated map rejected before ARM; signed unarmed goal denied; clean finite fixture closure. Not a positive-control S05 test.'
    elif scenario=='normal':
        predicate=prerequisites and s.get('normal_available',False) and e.get('normal_window_completed',False) and e.get('planned_stop_accepted',False) and stop_precedes_cutoff and s.get('no_restart',False) and closure and denied and (gap is not None and gap<=150) and all(x['age_upper_ns'] is not None and x['age_upper_ns']<250e6 for x in valid)
        detail='Two-second offered short control with no numeric cutoff before the planned typed stop, followed by no rearm. Not a five-minute qualified window.'
    elif scenario in ('cancel','stop_service','stop_topic'):
        reason='CANCELLED' if scenario=='cancel' else 'GREEN_STOP'
        control=e.get('cancel_accepted',False) if scenario=='cancel' else e.get('stop_accepted',False) and e.get('duplicate_stop_accepted',False) if scenario=='stop_service' else True
        predicate=prerequisites and closure and denied and s.get('no_restart',False) and s.get('requested_gate_reason')==reason and control and stop_precedes_cutoff
        detail='Typed stop/cancel request and single ABORTED/STATUS_UNKNOWN result; no physical stop confirmation fabricated.'
    elif scenario in ('bad_mac','replay','stale','wrong_context'):
        predicate=prerequisites and closure and denied and s.get('no_restart',False) and len(early_rejects)>0 and e.get('restored_permits_sent',0)>0 and cutoff is not None and early_rejects[0]['entry_ns']<=cutoff
        detail='Received negative permit before live expiry without renewal; retirement and restored old-epoch denial. Cutoff timing is reported separately.'
    elif scenario=='permit_pause':
        omitted=sum(x.get('event')=='permit_omitted' for x in edge)
        predicate=prerequisites and closure and denied and s.get('no_restart',False) and omitted>0 and e.get('restored_permits_sent',0)>0 and s.get('requested_gate_reason')=='STALE_PERMIT' and (cutoff is not None and valid and 0<cutoff-valid[-1]['last_valid_ns']<=150e6)
        detail='Observed sender omissions, receiver retirement/cutoff within 150 ms of last valid permit, restored old epoch denied.'
    elif scenario in ('partial_write','blocked_write'):
        event='partial_write_injected' if scenario=='partial_write' else 'blocked_write_expired'
        predicate=prerequisites and closure and denied and s.get('no_restart',False) and any(x.get('event')==event and injected is not None and cutoff is not None and injected<=x['at_ns']<=cutoff for x in pi) and s.get('fault_seen',False) and (s.get('cutoff_from_local_injection_ms') is not None and 0<=s['cutoff_from_local_injection_ms']<=150)
        detail='Actual one-byte partial PTY write or synthetic writer hold through original expiry; no nonzero retry; <=150 ms local injection-to-numeric cutoff.'
    elif scenario=='ranges_loss':
        predicate=prerequisites and closure and denied and s.get('no_restart',False) and s.get('fault_seen',False) and any(x.get('event')=='required_ranges_omitted' for x in pi) and s.get('requested_gate_reason')=='SENSOR_UNKNOWN' and beam_chain
        detail='Required RANGES omitted; last accepted command matched to immutable beam-expiry minimum and lease-due cutoff, followed by SENSOR_UNKNOWN retirement. An incidental earlier stop does not qualify.'
    elif scenario=='credential_revoke':
        predicate=prerequisites and closure and denied and s.get('no_restart',False) and s.get('requested_gate_reason')=='CLOCK_INVALID' and stop_precedes_cutoff and (s.get('cutoff_from_local_injection_ms') is not None and 0<=s['cutoff_from_local_injection_ms']<=150)
        detail='Actual local ephemeral-store revocation, trust retirement and old-context denial. Not deployed revocation propagation.'
    elif scenario=='clock_bad_tag':
        predicate=prerequisites and closure and denied and s.get('no_restart',False) and any(x.get('event')=='clock_bad_tag_injected' for x in edge) and any(x.get('event')=='gate_fault' and x.get('error')=='PermissionError' and cutoff is not None and x['at_ns']<=cutoff for x in pi) and stop_precedes_cutoff
        detail='Actual tampered authenticated clock response rejected and retired. Complete clock-a2 route qualification remains separate.'
    return dict(cell=result['label'],scenario=scenario,source_revision=result['revision'],
        clean_process_and_observer_provenance=clean,positive_control=s.get('positive_control',False),
        scoped_functional_checks='PASS' if predicate else 'FAIL / INCOMPLETE',predicate_scope=detail,
        supervisor_exit=result['exits'].get('pi'),edge_exit=result['exits'].get('edge'),
        process_exits=s.get('process_exits'),observer_lost=(result['observer_lost'] if result.get('parse_complete',True) else None),observer_roles_complete=observer_roles=={'gate','gateway','stub','edge'},teardown_errors=result['teardown_errors'],
        paired=s.get('paired',False),admitted=e.get('admitted',False),
        emitted=e.get('emitted',0),received_valid=len(valid),received_rejected=len(rejected),
        received_rejected_before_live_expiry_without_renewal=len(early_rejects),
        received_valid_after_numeric_cutoff=sum(cutoff is not None and x['last_valid_ns']>cutoff for x in valid),
        max_candidate_clock_uncertainty_ms=maximum([x['error_ns']/1e6 for x in pi if x.get('event')=='map_candidate']),
        candidate_maps_above_50_ms=sum(x['error_ns']>50_000_000 for x in pi if x.get('event')=='map_candidate'),
        max_valid_permit_gap_ms=gap,max_entry_origin_age_upper_ms=maximum([x['age_upper_ns']/1e6 for x in valid if x['age_upper_ns'] is not None]),
        max_accepted_origin_age_upper_ms=maximum([(x['age_upper_ns']+max(0,x['last_valid_ns']-x['entry_ns'])+(max(0,x['last_valid_ns']-x['entry_ns'])+9999)//10000+1)/1e6 for x in valid if x['age_upper_ns'] is not None]),
        max_permit_validation_work_ms=maximum([(x['last_valid_ns']-x['entry_ns'])/1e6 for x in valid]),
        first_valid_after_admission_ms=(valid[0]['last_valid_ns']-entered)/1e6 if valid and entered else None,
        last_valid_to_retirement_ms=(leave-valid[-1]['last_valid_ns'])/1e6 if valid and leave else None,
        last_valid_to_numeric_cutoff_ms=(cutoff-valid[-1]['last_valid_ns'])/1e6 if valid and cutoff else None,
        max_active_control_iteration_gap_ms=maximum([x['gap_ns']/1e6 for x in active]),
        max_gateway_write_call_ms=maximum([(x['returned_ns']-x['entry_ns'])/1e6 for x in writes]),
        writes=len(writes),writes_entered_before_original_deadline=all(x['entry_ns']<x['deadline_ns'] for x in writes),
        observed_writes_returned_before_original_deadline=all(x['returned_ns']<x['deadline_ns'] for x in writes),
        accepted_stub_commands=len(processing),matched_dispatches=len(matched),
        observed_stub_leases_within_original_authority=bool(matched) and all(x['lease_before_authority'] for x in matched),
        requested_gate_reason=s.get('requested_gate_reason'),mcu_reason=s.get('mcu_reason'),
        terminal_received=e.get('terminal_received',False),terminal=e.get('terminal'),status_reason=e.get('reason'),
        stopped_confirmed=e.get('stopped_confirmed'),old_goal_denied=bool(e.get('old_goal_denied',False)),
        freshly_signed_old_epoch_denied=bool(e.get('fresh_old_epoch_goal_denied',False)),
        no_restart=s.get('no_restart'),cutoff_from_local_injection_ms=s.get('cutoff_from_local_injection_ms'),
        causal_required_beam_deadline_chain=beam_chain,
        last_preinjection_beam_to_cutoff_ms=(cutoff-max(beam_ticks))/1e6 if cutoff and beam_ticks else None,
        normal_window_completed=e.get('normal_window_completed',False),parked_ready=s.get('parked_ready',False),
        permit_cdr_bytes=e.get('permit_cdr_bytes'),sender_generator_misses=sum(x.get('slots',0) for x in edge if x.get('event')=='generator_miss'))


def build(run):
    cells=[summarize_cell(x.parent) for x in sorted(run.glob('*/result.json'))]
    manifests={side:json.loads((run/(side+'-types.json')).read_text()) for side in ['pi','edge']}
    revisions={x.parent.name:json.loads(x.read_text()) for x in sorted(run.glob('revision-*/sha256.json'))}
    return dict(schema_version=1,cycle='E2-FLOW-1 directed typed cycle 2',gate_B='OPEN / NO-GO',full_acceptance_campaign=False,
        E1_modified_by_this_work=False,safety_limits_changed=False,historical_failures_recalculated=False,
        pi_route='owner-selected Wi-Fi; no interface changes',generated_types_match=manifests['pi']==manifests['edge'],
        type_manifest=manifests['pi'],source_revisions=revisions,cells=cells,
        registered_profile=json.loads((run/'registered-profile-final.json').read_text()),
        main_series=dict(source_revision='v5',planned=45,completed=sum(x['cell'].startswith('final-') for x in cells)),
        affected_follow_up=dict(source_revision='v6',planned=9,completed=sum(x['cell'].startswith('followup-') for x in cells)),
        analysis_source_sha256={str(Path('apps/turtle-duo-e2-lab')/x):hashlib.sha256((Path(__file__).parent/x).read_bytes()).hexdigest() for x in ['summarize_flow_authority.py','test_summarize_flow_authority.py']},
        postflight=(json.loads((run/'postflight-sanitized.json').read_text()) if (run/'postflight-sanitized.json').exists() else None),
        preservation=(json.loads((run/'preservation-sanitized.json').read_text()) if (run/'preservation-sanitized.json').exists() else None),
        limitations=['Only synthetic ephemeral credentials, supervisor-local virtual ARM and freshly allocated Linux PTY; no physical device opener.',
        'Short directed controls are not three five-minute windows, ten eligible S05 repetitions, a one-hour soak or runtime acceptance.',
        'Asynchronous gateway returns ABORTED/STATUS_UNKNOWN with stopped_confirmed=false; no ACK is physical stop evidence.',
        'Production service identities/graph ACL/keystore and operational revocation distribution are not qualified.',
        'Synthetic aligned Pi/MCU clocks and reference drift allowance are not physical MCU timing qualification.',
        'No real phone/model/required-modality fixture, turn, nonzero odometry, normal COMPLETE or concurrent inference qualification.',
        'A synthetic blocked-writer hold is not a measured kernel EAGAIN/transport-capacity experiment.',
        'Every smoke failure and unavailable positive control is retained; no implicit retry or rearm inside a case.'])


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run-dir',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();result=build(a.run_dir);a.out.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(json.dumps(dict(cells=len(result['cells']),scoped_pass=sum(x['scoped_functional_checks']=='PASS' for x in result['cells']),gate_B=result['gate_B'])))

if __name__=='__main__':main()
