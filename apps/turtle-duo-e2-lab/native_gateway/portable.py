"""Only pure E1 value/security helpers are imported on the native host.

Do not import flow_authority, process_lab or the E1 ROS launcher here.
"""
from pathlib import Path
import sys

E1 = Path(__file__).resolve().parents[2] / 'turtle-duo-contract-lab'
sys.path.insert(0, str(E1))
from lab.contracts import Context, Grant, Permit, Primitive, MS, uid
from lab.security import CredentialStore, Pair, ClockPacket, PROFILE, canonical


def motion_value(method, body):
    def context(c):
        return Context(**c)
    if method == 'permit':
        e = body['envelope']
        value = Permit(context(e['context']), e['seq'], e['created_edge_ns'],
                      e['ttl_ms'], e['clock_map_id'], e['trace_id'],
                      body['key_id'], body['auth_tag'])
        if len(value.tag) != 32: raise ValueError('profile 1 permit tag width')
        return value
    if method == 'execute':
        g = body['grant']
        value = Grant(context(g['context']), Primitive(**g['primitive']),
                      g['issued_edge_steady_ns'], g['admission_deadline_edge_ns'],
                      g['clock_map_id'], g['grant_nonce'], g['policy_revision'],
                      g['caregiver_key_id'], g['signature'])
        if context(body['context']) != value.context or Primitive(**body['primitive']) != value.primitive:
            raise ValueError('inconsistent goal binding')
        if len(value.tag) != 32: raise ValueError('profile 1 grant tag width')
        return value
    raise ValueError('not a signed motion endpoint')


def signed_bytes(method, body, binding):
    """Original wrapped MAC transcript, reconstructed without reading any key."""
    value = motion_value(method, body)
    return canonical('grant' if method == 'execute' else 'permit', binding['epoch'],
                     binding['session'], binding['pi_boot'], binding['edge_boot'],
                     binding['map_id'], value.canonical())
