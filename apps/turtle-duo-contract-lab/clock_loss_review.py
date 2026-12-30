"""Reconstruct historical clock observations and validate new clock-a2 cases.

Uses only retained events. Missing events/bounds are unknown, never inferred
from a requested fault, a generic stop, or the absence of numeric output.
The original trust-before-cutoff diagnostic stays separate. Historical status
is never rewritten; new cases use the explicit owner-approved clock-a2 proof.
"""
import json
from pathlib import Path
import sys

from lab.contracts import MS


def reconstruct(records, repeat):
    relevant = [r for r in records if r.get('repeat') == repeat
                and r.get('fault', 'clock_loss') == 'clock_loss']
    boundary = next((r for r in relevant if r.get('test') == 'process_failed_timeline'), None)
    if boundary is None:
        boundary = next((r for r in relevant if r.get('test') == 'process_fault'), {})
    observed = next((r for r in relevant if r.get('test') == 'clock_loss_observation'), {})
    injected, cutoff = boundary.get('injected_ns'), boundary.get('cutoff_ns', boundary.get('latch_cutoff_ns'))
    trust = boundary.get('trust_effect_ns', 0)
    events = {}
    for r in relevant:
        if r.get('test') != 'process_timing':
            continue
        names = r.get('event_names', [])
        for t, k, a, b, c in r.get('events', []):
            events.setdefault((r['role'], names[k]), []).append((t, a, b, c))
    result = {'repeat': repeat, 'injected_ns': injected, 'cutoff_ns': cutoff,
              'trust_effect_ns': trust,
              'original_trust_before_cutoff': bool(injected and cutoff and injected <= trust <= cutoff),
              'restored_no_restart': observed.get('restored_no_restart', False),
              'clock_bound_chain_observed': False}
    if not injected or not cutoff:
        result['missing'] = 'no qualified injection/cutoff'
        return result
    requests = events.get(('gate', 'clock_request'), [])
    drops = events.get(('edge', 'clock_drop'), [])
    dispatches = events.get(('gate', 'dispatch_bound'), [])
    bounds = events.get(('gate', 'authority_bound'), [])
    acks = events.get(('mcu', 'ack'), [])
    dues = events.get(('mcu', 'lease_due'), [])
    retirements = events.get(('gate', 'retire'), [])
    failures = events.get(('gate', 'trust_failure'), [])
    # Link the actual omitted request to its original RPC/map bound, a real
    # accepted command, and the MCU's actual lease-due transition/cutoff.
    for req_t, t0, rpc, map_end in requests:
        if not (injected <= req_t and t0 + 500*MS == rpc and map_end > req_t):
            continue
        drop = next((e for e in drops if e[1] == t0 and req_t <= e[2] <= e[0] < cutoff), None)
        if drop is None:
            continue
        clock_end = min(rpc, map_end)
        for due_t, lease, decision, due_cutoff in dues:
            if not (due_cutoff == cutoff and lease <= decision <= cutoff <= due_t):
                continue
            accepted = [e for e in acks if e[2] == 1 and e[3] == lease and drop[0] < e[0] < lease]
            for ack_t, seq, _, _ in accepted:
                dispatch = next((e for e in dispatches if e[1] == seq and drop[0] < e[0] < ack_t), None)
                if dispatch is None or dispatch[2] != clock_end or dispatch[3] > clock_end-5*MS:
                    continue
                bound = next((e for e in reversed(bounds) if e[0] < dispatch[0]), None)
                if bound is None or bound[1:] != (clock_end, rpc, map_end) or lease > clock_end-5*MS:
                    continue
                failure = next((e for e in failures if e[1] >= clock_end and e[0] >= trust > 0), None)
                # The gate may retire on post-cutoff telemetry before its
                # independent trust check. Report that order honestly too;
                # neither order passes the original pre-cutoff predicate.
                retired = next((e for e in retirements if e[0] >= cutoff and e[2] == 1), None)
                if failure is None or retired is None:
                    continue
                result.update(clock_bound_chain_observed=True, request_t0_ns=t0,
                    rpc_deadline_ns=rpc, map_deadline_ns=map_end,
                    dropped_reply_ns=drop[0], authority_decision_ns=bound[0],
                    authority_deadline_ns=clock_end, dispatch_ns=dispatch[0],
                    private_write_deadline_ns=dispatch[3], command_seq=seq,
                    accepted_ack_ns=ack_t, accepted_lease_ns=lease,
                    lease_due_decision_ns=decision, retirement_ns=retired[0],
                    retirement_reason_index=retired[1],
                    retirement_before_trust=retired[0] < trust)
                return result
    result['missing'] = 'complete matched drop/bound/dispatch/ACK/lease-due/trust/retirement chain'
    return result


def validate_clock_case(records, fault, repeat):
    """Owner-approved A criterion clock-a2; no timestamp/order substitution.

    Omission requires the complete clock-bound lease chain. Abrupt trust loss
    requires an actual rejected reply and applied inhibit while the last
    accepted lease is still valid. Both require real parked grant/permit
    denial before/after link restoration. This never updates historical status.
    """
    rows=[r for r in records if r.get('fault',fault)==fault and r.get('repeat')==repeat]
    outcome=next((r for r in rows if r.get('test')=='process_fault'),{})
    assert outcome.get('positive_before_fault'), 'clock case lacks positive control'
    assert outcome.get('no_restart'), 'clock case lacks restored no-restart observation'
    injected,cutoff,trust=(outcome.get(k,0) for k in ('injected_ns','latch_cutoff_ns','trust_effect_ns'))
    assert injected>0 and injected<=cutoff and injected<=trust<=injected+1000*MS, 'missing bounded actual clock failure/cutoff'
    assert cutoff-injected<=1000*MS, 'clock case exceeded original observation bound'
    events={}
    for r in rows:
        if r.get('test')=='process_timing':
            for t,k,a,b,c in r.get('events',[]):
                events.setdefault((r['role'],r['event_names'][k]),[]).append((t,a,b,c))
    assert any(e[0]>=trust for e in events.get(('gate','trust_failure'),[])), 'missing actual trust failure event'
    assert any(e[0]>=injected and e[2]==1 for e in events.get(('gate','retire'),[])), 'grant not retired'
    denials=events.get(('gate','parked_reject'),[])
    for phase in (1,2):
        for kind in (1,2):
            assert any(t>=trust and a==kind and b==phase and c==1 for t,a,b,c in denials), 'missing real parked grant/permit denial'
    assert not any(e[0]>=trust for e in events.get(('gate','permit_accept'),[])), 'permit admitted after trust loss'
    assert not any(e[0]>=trust for e in events.get(('gate','dispatch_bound'),[])), 'new dispatch after trust loss'
    if fault=='clock_loss':
        # reconstruct keeps the old diagnostic predicate as false if applicable.
        result=reconstruct(records,repeat)
        assert result['clock_bound_chain_observed'], result.get('missing','unmatched clock-bound expiry')
        assert result['accepted_lease_ns']<=cutoff<=result['authority_deadline_ns'], 'incidental or late cutoff beyond original clock bound'
        assert cutoff<trust, 'omission did not exercise the preventive lease-first route'
        return {'criterion':'clock-a2','pass':True,'route':'lease_first',**result}
    assert fault=='clock_step', 'unsupported clock conformance fault'
    requests=events.get(('gate','clock_request'),[])
    replies=events.get(('edge','clock_reply'),[])
    rejected=events.get(('gate','clock_reject'),[])
    matched=any(injected<=request[0] and request[1]==reply[1]==reject[1]
                and reply[2]!=603*MS and request[1]<=reply[3]<=reply[0]
                and reply[0]<=reject[0] and reject[2]==trust
                for request in requests for reply in replies for reject in rejected)
    assert matched, 'clock discontinuity reply was not actually received/rejected'
    acks=[e for e in events.get(('mcu','ack'),[]) if e[2]==1 and e[0]<trust<e[3]]
    assert acks, 'clock failure was not observed during a valid accepted lease'
    active=max(acks,key=lambda e:e[0])
    applied=[e for e in events.get(('mcu','inhibit_applied'),[])
             if e[2]==1 and e[3]==cutoff and trust<=cutoff<=e[0]<active[3]]
    assert applied, 'no causal live-lease inhibit application; incidental stop is insufficient'
    assert cutoff-trust<=150*MS, 'clock-triggered inhibit exceeded unchanged 150 ms ceiling'
    return {'criterion':'clock-a2','pass':True,'route':'trust_first',
            'trust_effect_ns':trust,'accepted_lease_ns':active[3],
            'cutoff_ns':cutoff,'inhibit_applied_ns':applied[0][0]}


def main(path):
    records = []
    for line in Path(path).read_text().splitlines():
        try:
            records.append(json.loads(line))
        except ValueError:
            pass
    repeats = sorted({r['repeat'] for r in records if r.get('fault') == 'clock_loss' and 'repeat' in r})
    for repeat in repeats:
        print(json.dumps({'test': 'clock_loss_reconstruction', **reconstruct(records, repeat)}))


if __name__ == '__main__':
    main(sys.argv[1])
