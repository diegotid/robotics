"""Additional preregistered A/B checks around the corrected v10 aggregate.

Read-only; no historical aggregate or verdict is modified. Missing observations
are INCOMPLETE. The short stop/cancel predicate alone cannot establish the full
two-second continuity window. No experiment runner is hidden in this evaluator.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from summarize_flow_authority import summarize_cell, records
from authority_campaign import analyze


def evaluate(path):
    path = Path(path)
    mandatory = ['planned_stop_pi_ns', 'offer_first_pi_upper_ns', 'post_observation_end_pi_ns']
    import json
    try: result = json.loads((path/'result.json').read_text())
    except (OSError, ValueError): return dict(verdict='INCOMPLETE', reason='missing/invalid result record')
    if not isinstance(result, dict): return dict(verdict='INCOMPLETE', reason='invalid result shape')
    observation = result.get('ab_observation', {})
    if not isinstance(observation, dict) or not all(type(observation.get(k)) is int and 0 <= observation[k] < 2**64 for k in mandatory):
        return dict(verdict='INCOMPLETE', reason='missing registered Pi-axis offer/stop/observation bounds')
    try:
        summary = summarize_cell(path)  # Corrected stop-before-cutoff predicate.
        detail = analyze(path)  # Immutable D, encoded and accepted leases.
        pi = records(path/'pi.stdout')
    except (OSError, ValueError, KeyError, IndexError, TypeError, AttributeError, StopIteration):
        return dict(verdict='INCOMPLETE', reason='incomplete or inconsistent corrected v10 evidence')
    stops = [x for x in pi if x.get('event') == 'semantic_stop' and x['had_grant']]
    terminals = [x for x in pi if x.get('role') == 'gate' and x.get('event') == 'terminal']
    stop = observation['planned_stop_pi_ns']; start = observation['offer_first_pi_upper_ns']
    supervisor = result.get('supervisor') or {}
    if not isinstance(supervisor, dict): return dict(verdict='INCOMPLETE', reason='invalid supervisor shape')
    cutoff = supervisor.get('cutoff_ns')
    accepted = [x for x in detail['commands'] if x.get('accepted')]
    checks = dict(
        corrected_full_predicate=summary['scoped_functional_checks'] == 'PASS',
        positive_250ms=detail['positive_control_250ms'],
        entire_offer=stop-start >= 2000_000_000 and bool(cutoff and cutoff >= stop)
                     and bool(stops and stops[0]['stamp_ns'] >= stop),
        post_observation=observation['post_observation_end_pi_ns']-stop >= 1500_000_000,
        terminal_once=len(terminals) == 1 and summary['terminal_received'],
        accepted_commands=bool(accepted) and summary['matched_dispatches'] == summary['accepted_stub_commands']
                          and summary['observed_stub_leases_within_original_authority']
                          and all(x['accepted_lease'] <= x['limits_from_control'][k]
                             for x in accepted for k in x['limits_from_control']),
        original_writes=summary['writes_entered_before_original_deadline'] and summary['observed_writes_returned_before_original_deadline'],
        no_rearm=bool(summary['no_restart'] and summary['old_goal_denied'] and summary['freshly_signed_old_epoch_denied']),
        valid_gap=summary['max_valid_permit_gap_ms'] is not None and summary['max_valid_permit_gap_ms'] <= 150,
        origin_age=summary['max_accepted_origin_age_upper_ms'] is not None and summary['max_accepted_origin_age_upper_ms'] < 250,
        complete_provenance=summary['clean_process_and_observer_provenance'])
    return dict(verdict='PASS' if all(checks.values()) else 'FAIL', checks=checks, summary=summary)
