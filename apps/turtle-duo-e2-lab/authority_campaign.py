"""Relative E2 v10 campaign timing; absent stages never imply successful writes.

Read-only analysis. It neither changes the registered finite predicate nor votes
on B. Timing axes are endpoint-local, with conditional mapped phase intervals.
"""
from pathlib import Path
from authority_timing import events, permit_rows, clock_rows, MS
from summarize_flow_authority import records, summarize_cell


def before(rows, event, stamp):
    return next((x for x in reversed(rows) if x.get('event') == event and x.get('at_ns', 0) <= stamp), None)


def command_rows(pi, zero):
    output = []
    prior = None
    for dispatch in events(pi, 'dispatch_bound'):
        seq, bound, deadline = dispatch['values']
        enqueue = before(pi, 'enqueue', dispatch['at_ns'])
        selected = before(pi, 'authority_bound', enqueue['values'][0])
        control = selected['control_ns']
        challenge = before(pi, 'challenge', control)
        issue = challenge['created_ns']
        lease_ms = min(150, (bound-control-5*MS)//MS)
        lease = issue+lease_ms*MS
        limits = selected['limits_ns']
        flat = {k: v for k, v in limits.items() if isinstance(v, int)}
        flat.update({'beam_'+str(i): v for i, v in enumerate(limits['beams'])})
        if bound != min(flat.values()):
            raise ValueError('unexplained authority minimum')
        written = next((x for x in events(pi, 'write') if x['seq'] == seq), None)
        denied = next((x for x in events(pi, 'write_denied') if x['seq'] == seq), None)
        processed = next((x for x in events(pi, 'processed') if x['seq'] == seq and x['kind'] in (1, 2)), None)
        ack = next((x for x in events(pi, 'ack') if x['seq'] == seq), None)
        row = dict(seq=seq, control=control-zero, permit_seq=selected['permit_seq'],
                   limits_from_control={k: v-control for k, v in flat.items()},
                   binding=[k for k, v in flat.items() if v == bound],
                   challenge_from_control=issue-control, lease_ms=lease_ms,
                   encoded_lease_from_control=lease-control,
                   next_release_lease_margin=lease-control-50*MS,
                   selected=selected['at_ns']-control,
                   enqueue_check=enqueue['values'][0]-control,
                   enqueue_return=enqueue['values'][1]-control,
                   ipc_deadline=deadline-control,
                   previous_lease_at_control=prior-control if prior else None,
                   written=bool(written), write_denied=bool(denied),
                   processed=processed is not None, ack_observed=ack is not None)
        for stage, record in [('write', written), ('denied', denied)]:
            if record:
                row[stage] = {k: record[k]-control for k in ('received_ns', 'taken_ns', 'entry_ns', 'returned_ns', 'deadline_ns', 'encoded_ns') if k in record}
        if processed:
            row.update(kind=processed['kind'], accepted=processed['accepted'],
                       mcu_decision=processed['mcu_decision_ns']-control,
                       processed_log=processed['at_ns']-control,
                       mcu_reason=processed['reason'],
                       accepted_lease=processed['lease_ns']-control if processed['lease_ns'] else None,
                       previous_lease_at_decision=(processed['previous_lease_ns']-processed['mcu_decision_ns']
                                                   if processed['previous_lease_ns'] else None),
                       positive_at_processed=processed['effective_positive'])
            if processed['accepted']:
                if processed['original_challenge_ns'] != issue or processed['lease_ns'] != lease:
                    raise ValueError('unexplained accepted lease')
                prior = processed['lease_ns']
        if ack:
            row.update(ack_log=ack['at_ns']-control, ack_applied=ack['applied'], ack_accepted=ack['accepted'])
        output.append(row)
    if len(events(pi, 'write')) != sum(x['written'] for x in output):
        raise ValueError('unmatched write')
    if len(events(pi, 'write_denied')) != sum(x['write_denied'] for x in output):
        raise ValueError('unmatched write denial')
    return output


def analyze(path):
    path = Path(path)
    pi, edge = (records(path/(side+'.stdout')) for side in ('pi', 'edge'))
    summary = summarize_cell(path)
    starts = events(pi, 'clock_request')
    zero = starts[0]['t0_ns'] if starts else min((x['at_ns'] for x in pi if 'at_ns' in x), default=0)
    replies = events(edge, 'clock_reply')
    edge_zero = replies[0]['entry_ns'] if replies else 0
    supervisor = events(pi, 'supervisor_result')[0]
    result = events(edge, 'edge_result')[0]
    cutoff = supervisor.get('cutoff_ns')
    observers = {x['role']: [x['records'], x['lost']] for x in events(pi+edge, 'observer_end')}
    for role, (count, _) in observers.items():
        if count != sum(r.get('role') == role and 'at_ns' in r for r in pi+edge):
            raise ValueError('observer count mismatch')
    clocks = clock_rows(pi, edge, zero, edge_zero)
    for c in clocks:
        finish = next((x for x in events(pi, 'clock_finish') if x['t0_ns']-zero == c['t0']), None)
        candidate = next((x for x in events(pi, 'map_candidate') if finish and x['observed_ns'] == finish['t3_ns']), None)
        if finish:
            c.update(t1=finish['t1_ns']-edge_zero, t2=finish['t2_ns']-edge_zero,
                     t3=finish['t3_ns']-zero, ready_seen=finish['ready_seen_ns']-zero,
                     verification_end=finish['finish_ns']-zero)
        if candidate:
            c.update(checked=candidate['checked_ns']-zero, exact_rejection=candidate['rejection'],
                     grown_error=candidate['error_ns']+(candidate['checked_ns']-candidate['observed_ns']+9999)//10000)
        c['outcome'] = ('installed' if c['installed'] else
                        'rejected' if c.get('rejection') or c.get('exact_rejection') else
                        'unfinished at finite closure')
    permits = permit_rows(pi, edge, zero, edge_zero) if events(pi, 'map') else []
    commands = command_rows(pi, zero)
    positive = [x for x in events(pi, 'processed') if x.get('accepted') and x.get('effective_positive') and x['kind'] == 2]
    qualified = supervisor.get('positive_qualified_ns')
    # The first command decision precedes publication to the numeric latch. The
    # supervisor must have sampled positivity by qualified-250 ms. These are
    # bounds, not an invented exact latch-on timestamp or physical motion.
    duration_bounds = ([max(0, cutoff-(qualified-250*MS)), cutoff-positive[0]['mcu_decision_ns']]
                       if cutoff and positive and qualified else None)
    end_sample = max((x['stamp_ns'] for x in events(pi, 'semantic_stop')), default=0)
    active_stops = [dict(reason=x['reason'], at=x['stamp_ns']-zero) for x in events(pi, 'semantic_stop') if x['had_grant']]
    return dict(summary=summary, observers=observers, permits=permits, commands=commands, clock=clocks,
                cutoff=cutoff-zero if cutoff else None, active_retirements=active_stops,
                gate_faults=[dict(at=x['at_ns']-zero, error=x['error'], detail=x['detail']) for x in events(pi, 'gate_fault')],
                gateway_faults=[dict(at=x['at_ns']-zero, error=x['error'], detail=x['detail']) for x in events(pi, 'gateway_fault')],
                deferrals=[dict(at=x['at_ns']-zero, values=[v-zero for v in x['values']]) for x in events(pi, 'defer')],
                useful_numeric_duration_bounds_ns=duration_bounds,
                useful_numeric_duration_exact=False,
                numeric_positive_command_decisions=len(positive),
                positive_control_250ms=supervisor.get('positive_control', False),
                offered_duration_ns=result['window_end_ns']-events(edge, 'permit_publish')[0]['created_ns'] if result.get('window_end_ns') else None,
                planned_stop_accepted=result.get('planned_stop_accepted', False),
                observed_post_cutoff_ns=end_sample-cutoff if cutoff else None,
                no_restart=supervisor.get('no_restart'),
                omissions=[x['at_ns']-zero for x in events(pi, 'required_ranges_omitted')],
                last_beam_evidence=[dict(at=x['at_ns']-zero, beam_ticks=[t-zero for t in x['beam_ticks_ns']], state_tick=x['state_tick_ns']-zero, valid=x['valid']) for x in events(pi, 'evidence')])
