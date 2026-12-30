"""Offline diagnostic joins for finite normal, parked and RANGES fixture traces.

Only relative times are exported. No vote on gate B or injection eligibility.
Historical rows may lack an MCU decision timestamp or a rejected map.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

from summarize_flow_authority import records, summarize_cell

MS = 1_000_000


def drift(elapsed):
    return (elapsed + 9999) // 10000


def expiry(mapping):
    return mapping['observed_ns'] + min(1000*MS, (50*MS-mapping['error_ns'])*10000+1)


def phase_bounds(t0, t1, t2, t3, old):
    """Conditional bounds under the preceding live profile, never a new map."""
    if not old or 'offset_ns' not in old or not old['observed_ns'] <= t0 <= t3 < expiry(old):
        return None
    uncertainty = old['error_ns'] + drift(t3-old['observed_ns'])
    width = t3-t0-(t2-t1)
    estimate = t1+old['offset_ns']-t0
    low, high = max(0, estimate-uncertainty), min(width, estimate+uncertainty)
    if low > high:
        return dict(consistent=False)
    return dict(consistent=True, uncertainty=uncertainty, request=[low, high],
                response=[width-high, width-low])


def events(rows, name):
    return [x for x in rows if x['event']==name]


def last(rows, name, stamp):
    return next(x for x in reversed(rows) if x['event']==name and x['at_ns']<=stamp)


def clock_rows(pi, edge, zero, edge_zero):
    replies = {x['t0_ns']:x for x in events(edge, 'clock_reply')}
    starts = events(pi, 'clock_request')
    previous = None
    output = []
    for i, start in enumerate(starts):
        t0 = start['t0_ns']
        end = starts[i+1]['t0_ns'] if i+1<len(starts) else float('inf')
        segment = [x for x in pi if t0 <= x.get('at_ns', -1) < end]
        reply = replies.get(t0)
        installed = events(segment, 'map')
        candidates = events(segment, 'map_candidate') or installed
        faults = events(segment, 'gate_fault')
        row = dict(t0=t0-zero, request_logged=start['at_ns']-zero,
                   previous_expiry=expiry(previous)-zero if previous else None,
                   installed=bool(installed))
        output.append(row)
        if 'call_ns' in start:
            row.update(call=start['call_ns']-zero, returned=start['returned_ns']-zero)
        if reply:
            t1 = reply['entry_ns']
            row.update(t1=t1-edge_zero, reply_logged=reply['at_ns']-edge_zero)
        if not installed and faults:
            fault = faults[0]
            row.update(fault=fault['at_ns']-zero, rejection={
                'clock discontinuity':'unresolved map validation',
                'unmatched or unauthenticated clock':'authentication or binding',
                'clock map validation rejected':'map validation'
            }.get(fault['detail'], 'other'))
        if not candidates or not reply:
            continue
        candidate = candidates[0]
        t3, err = candidate['observed_ns'], candidate['error_ns']
        row.update(t3=t3-zero, candidate_error=err, rpc=t3-t0,
                   candidate_logged=candidate['at_ns']-zero)
        if installed:
            row['installed_at'] = installed[0]['at_ns']-zero
        elif err > 50*MS:
            row['rejection'] = 'candidate uncertainty above 50 ms'
        # E1 offset=floor((low+high)/2), error=high-offset+1ms.
        # With v5 error alone, the interval width has two integer candidates.
        if 'offset_ns' in candidate:
            t2 = t3-(candidate['offset_ns']+err-MS)
            if ((t0-t1+t3-t2)//2 != candidate['offset_ns'] or not t1<=t2<=reply['at_ns']
                    or (t3-t0-(t2-t1)+1)//2+MS != err):
                raise ValueError('inconsistent clock reconstruction')
            if reply.get('t2_ns', t2)!=t2:
                raise ValueError('edge timestamp mismatch')
            row.update(t2=t2-edge_zero, bounds=phase_bounds(t0,t1,t2,t3,previous))
        else:
            low = t3-t0-2*(err-MS)
            row['t2_range'] = [t1-edge_zero+low, t1-edge_zero+low+1]
        if installed:
            previous = candidate
    return output


def permit_rows(pi, edge, zero, edge_zero):
    received = {x['seq']:x for x in events(pi,'permit')}
    output = []
    for x in events(edge,'permit_publish'):
        row = dict(seq=x['seq'], created=x['created_ns']-edge_zero,
                   publish=x['entry_ns']-edge_zero, returned=x['returned_ns']-edge_zero)
        output.append(row)
        rx = received.get(x['seq'])
        if not rx:
            continue
        entry = rx['entry_ns']
        row.update(entry=entry-zero, accepted=rx['accepted'], logged=rx['at_ns']-zero)
        if not rx['accepted']:
            continue
        validated = rx['last_valid_ns']
        observed = last(pi,'map',entry)['observed_ns']
        upper = (rx['age_upper_ns']+validated-entry
                 + drift(validated-observed)-drift(entry-observed))
        row.update(validated=validated-zero, age_upper=upper, mapped_at=observed-zero,
                   ttl=validated+250*MS-upper-zero, silence=validated+150*MS-zero,
                   selected=rx['after_deadline_ns']-zero)
        if row['selected'] != min(row['ttl'],row['silence']):
            raise ValueError('unexpected permit minimum in short control')
        if rx.get('auth'):
            row.update(auth_start=rx['auth'][0]-zero,auth_end=rx['auth'][1]-zero)
    return output


def command_rows(pi, permits, zero):
    writes = {x['seq']:x for x in events(pi,'write')}
    processed = {x['seq']:x for x in events(pi,'processed') if x['kind'] in (1,2)}
    acks = {x['seq']:x for x in events(pi,'ack')}
    output = []
    prior = None
    for dispatch in events(pi,'dispatch_bound'):
        seq, bound, gateway = dispatch['values']
        w, m, ack = writes[seq], processed[seq], acks[seq]
        control = w['created_ns']
        challenge = last(pi,'challenge',control)
        issued = challenge['created_ns']
        ev = last(pi,'evidence',control)
        mapping = last(pi,'map',control)
        goal = next(x for x in events(pi,'goal') if x['accepted'])
        permit = next(x for x in reversed(permits) if x.get('accepted') and x['validated']<=control-zero)
        rpc = last(pi,'clock_request',control)['t0_ns']
        limits = dict(silence=permit['silence']+zero, origin=permit['ttl']+zero,
                      goal=goal['goal_deadline_ns'], state_snapshot=ev['state_tick_ns']+98*MS,
                      beams=min(ev['beam_ticks_ns'])+298*MS, map=expiry(mapping))
        if rpc > mapping['observed_ns']:
            limits['rpc'] = rpc+500*MS
        if not ev['valid'] or min(limits.values())!=bound or w['deadline_ns']!=gateway:
            raise ValueError('unexplained selected minimum')
        if gateway != min(bound-5*MS,issued+17_500_000):
            raise ValueError('gateway deadline mismatch')
        check, queued, endpoint = last(pi,'enqueue',dispatch['at_ns'])['values']
        if endpoint!=gateway or not control<=check<=queued or m.get('original_challenge_ns') not in (None,issued):
            raise ValueError('ambiguous sequence')
        lease_ms = min(150,(bound-control-5*MS)//MS)
        lease = issued+lease_ms*MS
        if m['accepted'] and lease!=m['lease_ns']:
            raise ValueError('MCU lease not explained by challenge')
        row = dict(seq=seq, kind='register' if m['kind']==1 else 'command', permit=permit['seq'],
                   control=control-zero, binding=[k for k,v in limits.items() if v==bound],
                   limits_from_control={k:v-control for k,v in limits.items()},
                   challenge=issued-control, challenge_seen=challenge['at_ns']-control,
                   authority=bound-control, selected_logged=last(pi,'authority_bound',check)['at_ns']-control,
                   enqueue_check=check-control, queued=queued-control,
                   enqueue_slack=gateway-2_500_000-check, write_check=w['entry_ns']-control,
                   write_return=w['returned_ns']-control, write_slack=gateway-w['entry_ns'],
                   encoded_slack_at_write=lease-w['entry_ns'],
                   processed=m['at_ns']-control, accepted=m['accepted'], lease_ms=lease_ms,
                   ack_logged=ack['at_ns']-control, ack_applied=ack['applied'])
        if 'received_ns' in w:
            row.update(gateway_received=w['received_ns']-control, slot_taken=w['taken_ns']-control)
        if 'mcu_decision_ns' in m:
            row.update(decision=m['mcu_decision_ns']-control,
                       challenge_slack=issued+20*MS-m['mcu_decision_ns'])
        if prior:
            row['previous_lease_at_control'] = prior-control
        if m['accepted']:
            row.update(lease_due=lease-control, lease_at_processed_log=lease-m['at_ns'],
                       lease_at_ack_log=lease-ack['at_ns'], lease_at_next_sender_floor=lease-control-50*MS)
            prior = lease
        output.append(row)
    if len(output)!=len(writes) or len(output)!=len(processed):
        raise ValueError('unmatched dispatch')
    return output


def analyze(path):
    pi, edge = (records(path/(side+'.stdout')) for side in ('pi','edge'))
    summary = summarize_cell(path)
    zero = events(pi,'clock_request')[0]['t0_ns']
    edge_zero = events(edge,'clock_reply')[0]['entry_ns']
    supervisor = events(pi,'supervisor_result')[0]
    cutoff = supervisor.get('cutoff_ns')
    permits = permit_rows(pi,edge,zero,edge_zero)
    commands = command_rows(pi,permits,zero)
    edge_result = events(edge,'edge_result')[0]
    timeline = [dict(reason=x['reason'], at=x['stamp_ns']-zero, active=x['had_grant'])
                for x in events(pi,'semantic_stop')]
    omissions = events(pi,'required_ranges_omitted')
    observers = {x['role']:[x['records'],x['lost']] for x in events(pi+edge,'observer_end')}
    for role, (count, _) in observers.items():
        if count != sum(r.get('role')==role and 'at_ns' in r for r in pi+edge):
            raise ValueError('observer record count mismatch')
    valid = [x['validated'] for x in permits if x.get('accepted')]
    window = edge_result.get('window_end_ns')
    deferred = []
    for x in events(pi,'defer'):
        check, _, challenge_expiry = x['values']
        bound = last(pi,'authority_bound',check)['deadline_ns']
        deferred.append(dict(check=check-zero,challenge=challenge_expiry-zero-20*MS,
                             slack=min(bound-7_500_000,challenge_expiry-5*MS)-check))
    return dict(revision=summary['source_revision'], historical_verdict=summary['scoped_functional_checks'],
                clean=summary['clean_process_and_observer_provenance'], observers=observers,
                positive_control=summary['positive_control'], normal_window=summary['normal_window_completed'],
                offered_duration=window-edge_zero-permits[0]['created'] if window else None,
                max_valid_gap=max((b-a for a,b in zip(valid,valid[1:])), default=None),
                valid_after_cutoff=sum(t>cutoff-zero for t in valid) if cutoff else 0,
                generator_misses=summary['sender_generator_misses'],
                planned_stop=edge_result.get('planned_stop_accepted'), no_restart=summary['no_restart'],
                cutoff=cutoff-zero if cutoff else None, mcu_reason=summary['mcu_reason'],
                retirements=timeline, lease_due_logged=[x['at_ns']-zero for x in events(pi,'lease_due')],
                omissions=len(omissions), first_omission=omissions[0]['at_ns']-zero if omissions else None,
                deferrals=deferred,
                clock=clock_rows(pi,edge,zero,edge_zero), permits=permits, commands=commands)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build(run, cycle):
    history = json.loads(cycle.read_text())
    cells = {}
    for revision, prefix, scenarios in [('v5','final',['normal','ranges_loss']),
                                       ('v6','followup',['normal','parked','startup_bad_clock'])]:
        for filename, sha in history['source_revisions']['revision-'+revision].items():
            if digest(run/('revision-'+revision)/filename)!=sha:
                raise ValueError('source mismatch')
        for scenario in scenarios:
            for n in (1,2,3):
                label = f'{prefix}-{scenario}-{n}'
                recorded = next(x for x in history['cells'] if x['cell']==label)
                value = analyze(run/label)
                if (value['revision']!=revision or value['historical_verdict']!=recorded['scoped_functional_checks']
                        or len(value['commands'])!=recorded['writes']):
                    raise ValueError('historical provenance mismatch')
                cells[label] = value
    return dict(cycle2_sha256=digest(cycle), cells=cells,
                binding_counts=Counter(k for x in cells.values() for c in x['commands'] for k in c['binding']))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run', type=Path)
    parser.add_argument('cycle', type=Path)
    args = parser.parse_args()
    print(json.dumps(build(args.run,args.cycle),allow_nan=False))
