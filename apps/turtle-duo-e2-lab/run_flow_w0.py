#!/usr/bin/env python3
"""Run registered W0 fixture controls locally; never a motion or E1 launcher."""
import argparse
import concurrent.futures
import contextlib
import collections
import datetime
import hashlib
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import threading
import time
import uuid

from flow_w0 import REVISION, exchange, request
from root_cause_probe import stats


def utc():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


@contextlib.contextmanager
def worker(out, label, duration, faults=False):
    with tempfile.TemporaryDirectory(prefix='quillo-e2-w0-') as scratch:
        key = os.urandom(32)
        path = pathlib.Path(scratch)/'key'
        path.write_bytes(key)
        path.chmod(0o600)
        session = uuid.uuid4().hex
        log, err = out/(label+'-worker.stdout'), out/(label+'-worker.stderr')
        with log.open('wb') as stdout, err.open('wb') as stderr:
            cmd = [sys.executable, str(pathlib.Path(__file__).with_name('flow_w0.py')),
                   '--key-file', str(path), '--session', session, '--duration', str(duration)]
            if faults:
                cmd.append('--faults-enabled')
            proc = subprocess.Popen(cmd, stdout=stdout, stderr=stderr,
                                    env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'))
            started = time.monotonic()
            try:
                while True:
                    rows = log.read_text().splitlines()
                    if rows:
                        ready = json.loads(rows[0])
                        if ready.get('event')=='ready':
                            break
                    if proc.poll() is not None or time.monotonic()-started>5:
                        raise RuntimeError('worker readiness failed; preserve stderr')
                    time.sleep(.01)
                yield dict(port=ready['port'], key=key, session=session,
                           process=proc, log=log)
                proc.wait(timeout=max(5, duration+3-(time.monotonic()-started)))
            finally:
                if proc.poll() is None:
                    proc.terminate()
                    proc.wait(timeout=5)
                (out/(label+'-worker-process.json')).write_text(json.dumps(
                    dict(exit_code=proc.returncode, complete_utc=utc()), indent=2)+'\n')


def normal(out, smoke):
    seconds, warm, reps = (5, 1, 1) if smoke else (360, 20, 3)
    results = []
    for rep in range(1, reps+1):
        label = ('smoke' if smoke else 'normal')+'-'+str(rep)
        if (out/(label+'.json')).exists():
            raise RuntimeError('refuse to overwrite completed cell')
        rows = []
        with worker(out, label, seconds+warm+4) as w:
            origin, wall = time.monotonic_ns(), time.time_ns()
            max_discontinuity = 0
            for slot in range(seconds+warm):
                due = origin+slot*1_000_000_000
                time.sleep(max(0, (due-time.monotonic_ns())/1e9))
                stamp = time.monotonic_ns()
                max_discontinuity = max(max_discontinuity,
                                       abs((time.time_ns()-wall)-(stamp-origin))/1e6)
                if stamp >= due+1_000_000_000:
                    result = dict(seq=slot+1, usable=False, replies=[], error='generator_miss',
                                  terminal='NOT_ISSUED', elapsed_ms=None, emitted=False)
                else:
                    req = request(w['session'], slot+1)
                    result = exchange(w['port'], w['key'], req)
                    result['emitted'] = True
                result.update(measured=slot>=warm, release_lateness_ms=(stamp-due)/1e6)
                rows.append(result)
                if slot%30==0:
                    print(json.dumps(dict(event='progress', cell=label, slot=slot,
                                          planned=seconds+warm, utc=utc())), flush=True)
            time.sleep(max(0, (origin+(seconds+warm)*1_000_000_000-time.monotonic_ns())/1e9))
            measured = [r for r in rows if r['measured']]
            times = [next(x['elapsed_ms'] for x in r['replies'] if x['reason']=='usable')
                     for r in measured if r['usable']]
            success = sum(r['usable'] for r in measured)
            result = dict(condition=label, scope='F4 standalone native loopback W0 service fixture',
                          revision=REVISION, duration_s=seconds, warmup_requests=warm,
                          scheduled=len(measured), emitted=sum(r['emitted'] for r in measured),
                          useful=success, useful_pct=100*success/len(measured),
                          useful_result_latency_ms=stats(times),
                          all_terminal_latency_ms=stats([r['elapsed_ms'] for r in measured
                                                        if r['elapsed_ms'] is not None]),
                          outcomes=dict(collections.Counter(r['terminal'] for r in measured)),
                          generator_misses=sum(not r['emitted'] for r in measured),
                          max_wall_monotonic_difference_ms=max_discontinuity,
                          service_target_pass=success/len(measured)>=.99 and bool(times)
                              and stats(times)['p95']<=500 and max_discontinuity<100,
                          smoke_only=smoke, end_utc=utc())
            (out/(label+'-requests.jsonl')).write_text(''.join(json.dumps(r)+'\n' for r in rows))
        if w['process'].returncode!=0:
            result['service_target_pass']=False
        result['worker_exit']=w['process'].returncode
        summaries = [json.loads(l) for l in w['log'].read_text().splitlines()
                     if json.loads(l).get('event')=='worker_summary']
        result['worker_summary']=summaries[-1] if summaries else None
        if (not summaries or summaries[-1]['max_executing']>1
                or summaries[-1]['max_connections']>2 or summaries[-1]['active_at_end']!=0):
            result['service_target_pass']=False
        (out/(label+'.json')).write_text(json.dumps(result, indent=2)+'\n')
        print(json.dumps(result), flush=True)
        results.append(result)
    return all(r['service_target_pass'] for r in results)


def faults(out):
    records = []
    for rep in range(1, 4):
        label = 'faults-'+str(rep)
        if (out/(label+'.json')).exists():
            raise RuntimeError('refuse to overwrite completed faults')
        with worker(out, label, 30, faults=True) as w:
            seq = 0
            def req(fault='none'):
                nonlocal seq
                seq += 1
                return request(w['session'], seq, fault)
            def call(q, **kw):
                return exchange(w['port'], w['key'], q, **kw)
            def save(case, value, passed, **details):
                row = dict(repeat=rep, case=case, result=value, passed=bool(passed), **details)
                records.append(row)
                print(json.dumps(dict(event='fault_result', repeat=rep, case=case,
                                      passed=bool(passed))), flush=True)
            positive = call(req())
            save('positive_control', positive, positive['usable'])
            if not positive['usable']:
                raise RuntimeError('fault corpus has no eligible positive control')
            for name in ['wrong_schema', 'wrong_worker', 'bad_token', 'duplicate', 'late']:
                value = call(req(name), observe_ms=400 if name=='late' else 0)
                reasons = [r['reason'] for r in value['replies']]
                expected = (reasons==['usable','duplicate'] if name=='duplicate' else
                            reasons==['expired'] if name=='late' else
                            bool(reasons) and not value['usable'])
                save(name, value, expected)
            for case in ['stale_input', 'wrong_session', 'authority_fields', 'bad_authentication']:
                q = req()
                if case=='stale_input':
                    q['input_age_ms']=1001
                elif case=='wrong_session':
                    q['session']='0'*32
                elif case=='authority_fields':
                    q['motion/permit']='forbidden'
                value = call(q, corrupt=case=='bad_authentication')
                received_denial = bool(value['replies']) or (case=='bad_authentication' and
                    'unauthenticated' in w['log'].read_text())
                save(case, value, not value['usable'] and received_denial)
            for case in ['cancel_after_admission', 'revoke_before_result']:
                event = threading.Event()
                actual = []
                def change():
                    actual.append(time.monotonic_ns())
                    event.set()
                q = req('delay')
                timer = threading.Timer(.05, change)
                timer.start()
                value = call(q, **({'cancelled': event.is_set} if case.startswith('cancel')
                                   else {'revoked': event.is_set}))
                timer.join()
                admitted = [json.loads(l) for l in w['log'].read_text().splitlines()
                            if json.loads(l).get('seq')==q['seq'] and
                            json.loads(l).get('event')=='request_admitted']
                causal = (bool(admitted) and bool(actual) and bool(value['replies'])
                          and admitted[0]['t_ns'] < actual[0] <
                          q['created_ns']+value['replies'][0]['elapsed_ms']*1e6)
                reason = 'cancelled' if case.startswith('cancel') else 'revoked'
                save(case, value, causal and not value['usable'] and
                     value['replies'][0]['reason']==reason,
                     observed_local_change=bool(actual), admitted_before_change=causal)
            first = req('delay')
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
                pending = pool.submit(call, first)
                until = time.monotonic()+1
                while time.monotonic()<until:
                    if any(json.loads(l).get('event')=='request_admitted' and
                           json.loads(l).get('seq')==first['seq']
                           for l in w['log'].read_text().splitlines()):
                        break
                    time.sleep(.001)
                other = call(req())
                completed = pending.result(timeout=2)
                save('busy_without_queue', other,
                     completed['usable'] and other['terminal']=='OVERLOADED',
                     first_completed=completed['usable'])
            crash = call(req('crash'))
            w['process'].wait(timeout=3)
            save('worker_crash', crash, not crash['usable'] and w['process'].returncode==23
                 and 'injected_crash' in w['log'].read_text())
            old_req, old_key = req(), w['key']
        with worker(out, label+'-restored', 3) as fresh:
            denied = exchange(fresh['port'], old_key, old_req)
            fresh_result = exchange(fresh['port'], fresh['key'], request(fresh['session'], 1))
            save('fresh_inference_recovery', fresh_result,
                 not denied['usable'] and fresh_result['usable'], old_request_denied=not denied['usable'])
        subset = [r for r in records if r['repeat']==rep]
        (out/(label+'.json')).write_text(json.dumps(subset, indent=2)+'\n')
    (out/'fault-summary.json').write_text(json.dumps(dict(
        cases=len(records), passed=sum(r['passed'] for r in records),
        scope='F4 fixture corpus only; no F0/F1/security deployment qualification'), indent=2)+'\n')
    return all(r['passed'] for r in records)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', required=True, type=pathlib.Path)
    p.add_argument('--stage', choices=['smoke','normal','faults'], required=True)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    if a.stage=='faults':
        passed = faults(a.out)
    else:
        passed = normal(a.out, a.stage=='smoke')
    if not passed:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
