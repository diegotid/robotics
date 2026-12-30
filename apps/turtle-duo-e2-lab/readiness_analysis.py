"""Read-only paired v10+observer reconstruction with separate local clock axes."""
from pathlib import Path

from authority_campaign import analyze as authority_analyze
from authority_timing import drift, events, expiry
from summarize_flow_authority import records, summarize_cell


def index_unique(rows, field):
    result = {}
    for row in rows:
        value = row[field]
        if value in result:
            raise ValueError('duplicate observer stage')
        result[value] = row
    return result


def mapped_interval(sender, receiver, mapping):
    """Conditional original-map interval, never RTT/2 or a fresh fitted map."""
    if mapping is None or not mapping['observed_ns'] <= receiver < expiry(mapping):
        return None
    error = mapping['error_ns']+drift(receiver-mapping['observed_ns'])
    estimate = receiver-(sender+mapping['offset_ns'])
    return [estimate-error, estimate+error]


def paired_rows(pi, edge, pi_zero, edge_zero):
    obs_pi = [r for r in pi if r.get('role') == 'readiness_pi']
    obs_edge = [r for r in edge if r.get('role') == 'readiness_edge']
    by_event = lambda rows, event, key: index_unique(events(rows, event), key)
    snapshots = by_event(obs_pi, 'subscription_ready_snapshot', 'snapshot')
    selected = by_event(obs_pi, 'handler_selected', 'dispatch')
    take_start = by_event(obs_pi, 'take_start', 'dispatch')
    take_end = by_event(obs_pi, 'take_return', 'dispatch')
    receivers = by_event(obs_pi, 'receiver_start', 'seq')
    returns = by_event(obs_pi, 'receiver_return', 'seq')
    senders = by_event(obs_edge, 'sender_start', 'seq')
    publish_starts = by_event(obs_edge, 'publish_start', 'seq')
    publish_ends = by_event(obs_edge, 'publish_return', 'seq')
    received = by_event(pi, 'permit', 'seq')
    output = []
    for pub in events(edge, 'permit_publish'):
        seq = pub['seq']
        sender, begin, end = senders.get(seq), publish_starts.get(seq), publish_ends.get(seq)
        rx, enter, leave = received.get(seq), receivers.get(seq), returns.get(seq)
        row = dict(seq=seq, expected_release_edge=pub['expected_release_ns']-edge_zero,
                   created_edge=pub['created_ns']-edge_zero,
                   publish_call_edge=pub['entry_ns']-edge_zero,
                   publish_return_edge=pub['returned_ns']-edge_zero,
                   callback_observed=rx is not None, validated=bool(rx and rx['accepted']))
        output.append(row)
        if sender:
            row.update(send_entry_edge=sender['at_ns']-edge_zero,
                       release_to_send_entry=sender['at_ns']-pub['expected_release_ns'],
                       send_entry_to_created=pub['created_ns']-sender['at_ns'])
        if begin and end:
            row.update(publish_body_start_edge=begin['at_ns']-edge_zero,
                       publish_body_return_edge=end['at_ns']-edge_zero,
                       publish_body_duration=end['at_ns']-begin['at_ns'])
        if not rx:
            continue
        row.update(callback_entry_pi=rx['entry_ns']-pi_zero,
                   validation_sample_pi=rx['last_valid_ns']-pi_zero if rx['accepted'] else None,
                   validation_log_pi=rx['at_ns']-pi_zero,
                   authority_before_pi=rx['before_deadline_ns']-pi_zero,
                   authority_after_pi=rx['after_deadline_ns']-pi_zero,
                   original_age_upper_at_entry=rx['age_upper_ns'])
        if enter:
            dispatch = enter['dispatch']
            row.update(dispatch=dispatch, callback_hook_pi=enter['at_ns']-pi_zero)
            if leave:
                row['callback_body_duration'] = leave['at_ns']-enter['at_ns']
            selection, taken, taking = selected.get(dispatch), take_end.get(dispatch), take_start.get(dispatch)
            if taken and taken['seq'] != seq:
                raise ValueError('original take and callback sequence mismatch')
            if selection:
                row['handler_selected_pi'] = selection['at_ns']-pi_zero
                row['selected_to_callback_hook'] = enter['at_ns']-selection['at_ns']
                snap = snapshots.get(selection['snapshot'])
                if snap:
                    row.update(readiness_snapshot=selection['snapshot'],
                               readiness_observed_pi=snap['at_ns']-pi_zero,
                               ready_to_selected=selection['at_ns']-snap['at_ns'],
                               readiness_identifies_seq=False)
            if taking:
                row['original_take_start_pi'] = taking['at_ns']-pi_zero
            if taken:
                row.update(original_take_return_pi=taken['at_ns']-pi_zero,
                           original_take_identifies_seq=taken['sample_returned'])
        mapping = next((m for m in reversed(events(pi, 'map_candidate'))
                        if m['observed_ns'] == rx.get('map_observed_ns') and m['rejection'] is None), None)
        row['created_to_callback_conditional_interval'] = mapped_interval(pub['created_ns'], rx['entry_ns'], mapping)
        row['publish_return_to_callback_conditional_interval'] = mapped_interval(pub['returned_ns'], rx['entry_ns'], mapping)
    if set(received)-{x['seq'] for x in output}:
        raise ValueError('receiver sequence without publication')
    timeline = [dict(snapshot=x['snapshot'], at=x['at_ns']-pi_zero,
                     included=x['included'], ready=x['ready']) for x in snapshots.values()]
    return output, timeline


def analyze(path):
    path = Path(path)
    pi, edge = (records(path/(side+'.stdout')) for side in ('pi', 'edge'))
    summary = summarize_cell(path)
    incomplete = []
    observer_stats = {}
    for side, rows in [('pi', pi), ('edge', edge)]:
        ends = events(rows, 'readiness_observer_end')
        if len(ends) != 1:
            incomplete.append(side+' observer footer absent or duplicated')
            continue
        end = ends[0]
        observer_stats[side] = {k: end[k] for k in ('records', 'capacity', 'overflow', 'errors', 'hook_calls', 'hook_work_ns', 'max_hook_work_ns')}
        actual = sum(x.get('role') == 'readiness_'+side for x in rows)
        if actual != end['records'] or end['overflow'] or end['errors']:
            incomplete.append(side+' observer loss/error/count mismatch')
    if not summary['clean_process_and_observer_provenance']:
        incomplete.append('finite process/runtime observer provenance incomplete')
    try:
        timing = authority_analyze(path)
        pi_zero = events(pi, 'clock_request')[0]['t0_ns']
        edge_zero = events(edge, 'clock_reply')[0]['entry_ns']
        permits, ready = paired_rows(pi, edge, pi_zero, edge_zero)
        for permit in permits:
            if 'send_entry_edge' not in permit or 'publish_body_start_edge' not in permit:
                incomplete.append('published permit lacks sender/publish hook')
            if permit['callback_observed'] and 'original_take_identifies_seq' not in permit:
                incomplete.append('received permit lacks original take/callback hook')
        timing.update(paired_permits=permits, readiness_timeline=ready)
    except (ValueError, KeyError, IndexError, TypeError) as error:
        timing = dict(summary=summary)
        incomplete.append('stage reconstruction '+type(error).__name__)
    return dict(observation_complete=not incomplete, incomplete_reasons=sorted(set(incomplete)),
                observer=observer_stats, **timing)
