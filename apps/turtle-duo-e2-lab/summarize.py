#!/usr/bin/env python3
"""Summarize private E2 JSONL. Missing or incomplete evidence never yields PASS."""
import argparse
import collections
import json
import math


def percentile(values,p):
    v=sorted(values)
    return v[max(0,math.ceil(p*len(v))-1)] if v else None


def stats(values):
    v=[x for x in values if isinstance(x,(int,float)) and not isinstance(x,bool)]
    return dict(n=len(v),p50=percentile(v,.5),p95=percentile(v,.95),p99=percentile(v,.99),max=max(v) if v else None)


def read_rows(path):
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


def permit(rows):
    starts=[r for r in rows if r.get('event')=='start' and r.get('role')=='pi']
    ends=[r for r in rows if r.get('event')=='end']
    if len(starts)!=1 or len(ends)!=1:
        return dict(status='INCOMPLETE',reason='missing unique Pi start/end')
    start,end=starts[0],ends[0]
    begin=start['warmup']; finish=begin+start['duration']
    arrivals=[r for r in rows if r.get('event')=='arrival' and begin<=r['t_s']<=finish]
    valid=[r for r in arrivals if r['status']=='valid']
    points=[begin]+[r['t_s'] for r in valid]+[finish]
    gaps=[(b-a)*1000 for a,b in zip(points,points[1:])]
    logged_gaps=[r['valid_gap_ms'] for r in valid if r.get('valid_gap_ms') is not None]
    # Include the observed admission gap from before the warm window when present.
    max_gap=max(gaps+logged_gaps)
    ages=stats([r['age_upper_ms'] for r in valid]); complete=end['t_s']>=finish
    ticks=stats([r['gap_ms'] for r in rows if r.get('event')=='control_tick' and begin<=r['t_s']<=finish])
    return dict(status='INCOMPLETE' if not complete else ('PASS_SURROGATE_GAP_AGE_ONLY' if valid and max_gap<=150 and ages['max']<250 else 'FAIL'),
                duration_s=start['duration'],arrivals=len(arrivals),valid=len(valid),
                outcomes=dict(collections.Counter(r['status'] for r in arrivals)),
                max_gap_ms=max_gap,gap_ms=stats(logged_gaps),age_upper_ms=ages,control_tick_gap_ms=ticks,
                retired_during_run=end.get('retired'),mapping_error_ms=stats([r['error_ms'] for r in rows if r.get('event')=='clock' and begin<=r['t_s']<=finish]))


def resources(rows):
    if not rows:return dict(status='INCOMPLETE')
    def col(k):return [r.get(k) for r in rows]
    fields={k:stats(col(k)) for k in ('mem_available_kib','cpu_c','disk_free_bytes','sample_delay_ms')}
    cores=sorted({k for r in rows for k in r.get('cpu_pct',{})})
    fields['cpu_pct']={k:stats([r.get('cpu_pct',{}).get(k) for r in rows]) for k in cores}
    def minimum(k):
        a=[x for x in col(k) if type(x) in (int,float)];return min(a) if a else None
    flags=col('throttled_flags')
    def delta(k):
        a=col(k);return a[-1]-a[0] if all(type(x) is int for x in a) else None
    return dict(status='DESCRIPTIVE_ONLY',samples=len(rows),duration_s=rows[-1]['t_s'],metrics=fields,
                min_available_mib=None if minimum('mem_available_kib') is None else minimum('mem_available_kib')/1024,
                min_disk_gib=None if minimum('disk_free_bytes') is None else minimum('disk_free_bytes')/2**30,
                swap_in_delta=delta('swap_in_pages'),swap_out_delta=delta('swap_out_pages'),oom_kill_delta=delta('oom_kill'),
                all_firmware_flags_observed=all(type(x) is int for x in flags),nonzero_flag_samples=sum(type(x) is int and x!=0 for x in flags),
                boot_changed=any(r.get('boot_changed') for r in rows))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('kind',choices=['permit','resources']);p.add_argument('path');a=p.parse_args()
    print(json.dumps((permit if a.kind=='permit' else resources)(read_rows(a.path)),indent=2))
