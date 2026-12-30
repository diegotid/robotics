#!/usr/bin/env python3
"""Sanitized RCA aggregates from probe JSONL; match both endpoints by sequence.

No inventory, endpoint, command line or identity is copied. Each pair is named by
an operator-supplied generic condition label. Raw input remains private.
"""
import argparse
import json
import pathlib

from root_cause_probe import stats


def rows(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line.startswith('{')]


def socket_pair(client_path, server_path):
    client, server = rows(client_path), rows(server_path)
    sends = [r for r in client if r['event']=='send' and r['warm']]
    ids = {r['seq'] for r in sends}
    echoes = [r for r in client if r['event']=='echo' and r['seq'] in ids]
    received = [r for r in server if r['event']=='receive' and r['seq'] in ids]
    gap = [r['gap_ms'] for r in received if 'gap_ms' in r]
    by_id = {r['seq']: r for r in sends}
    echoed = {r['seq'] for r in echoes}
    result = dict(sent=len(ids), received=len({r['seq'] for r in received}),
                  echoed=len(echoed), missing_echoes=len(ids-echoed),
                  sender_gap_ms=stats([r['gap_ms'] for r in sends if 'gap_ms' in r]),
                  receiver_gap_ms=stats(gap), receiver_gaps_over_150_ms=sum(g>150 for g in gap),
                  receiver_gaps_under_1_ms=sum(g<1 for g in gap),
                  receiver_gaps_under_5_ms=sum(g<5 for g in gap),
                  rtt_ms=stats([r['rtt_ms'] for r in echoes]),
                  processing_ms=stats([r['processing_ms'] for r in echoes]))
    # A returned echo's warmup flag is a receive-time property. Use send phase
    # instead, including measured sends echoed during drain and excluding late
    # warmup echoes. This is intentionally different from the probe's raw RTT
    # summary, which is not the final matched-window statistic.
    stalls = []
    for r in echoes:
        if r['rtt_ms'] > 250:
            origin = by_id[r['seq']]['t_ns']
            stalls.append(dict(seq=r['seq'], rtt_ms=r['rtt_ms'],
                               continued_sends=sum(origin<s['t_ns']<r['t_ns'] for s in sends)))
    result['echoes_over_250_ms'] = stalls
    # No final-boundary silence criterion or valid-permit verdict is inferred.
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('client', type=pathlib.Path)
    p.add_argument('server', type=pathlib.Path)
    args = p.parse_args()
    print(json.dumps(socket_pair(args.client, args.server), indent=2))


if __name__ == '__main__':
    main()
