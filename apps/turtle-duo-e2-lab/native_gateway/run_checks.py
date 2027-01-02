"""Finite native-only check runner; complete captures stay in a private file."""
import argparse
from contextlib import redirect_stdout, redirect_stderr
import json
import os
from pathlib import Path
import sys
import unittest

# Allow this file to be invoked from the repository root without installation.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True)
    parser.add_argument('--checks', choices=('all', 'gateway'), default='all')
    args = parser.parse_args()
    path = Path(args.out)
    if path.exists(): raise PermissionError('preserve every prior check capture')
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(fd, 'w') as stream, redirect_stdout(stream), redirect_stderr(stream):
        names = ['native_gateway.test_isolated'] if args.checks == 'all' else [
            'native_gateway.test_isolated.Isolation.test_05_real_tls_pair_clock_signed_bytes_and_native_pacing',
            'native_gateway.test_isolated.Isolation.test_10_native_clock_expiry_and_private_configuration']
        suite = unittest.defaultTestLoader.loadTestsFromNames(names)
        result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    print(json.dumps(dict(checks=result.testsRun, failures=len(result.failures), errors=len(result.errors), success=result.wasSuccessful())))
    return 0 if result.wasSuccessful() else 1


if __name__ == '__main__': raise SystemExit(main())
