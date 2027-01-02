#!/usr/bin/env python3
"""Build only this bridge; bounded subprocesses; never initialize ROS.

No package installation or source/environment mutation. Temporary binaries are
removed on exit. Linux --linux-binding requires existing Python/pybind11 headers.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import sysconfig
import tempfile

HERE = Path(__file__).resolve().parent


def run(command, *, env=None, timeout=60, display=True):
    result = subprocess.run([str(x) for x in command], env=env, text=True,
                            capture_output=True, timeout=timeout)
    # Keep outputs useful; these commands contain no private inputs.
    if display:
        print(result.stdout, end='')
    print(result.stderr, end='', file=sys.stderr)
    if result.returncode:
        raise RuntimeError(f'{Path(str(command[0])).name} exited {result.returncode}')
    return result.stdout


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--backend', required=True, choices=['test-only'])
    parser.add_argument('--linux-binding', action='store_true')
    parser.add_argument('--sanitizer', choices=['none', 'address,undefined', 'thread'], default='none')
    args = parser.parse_args()
    if args.linux_binding and platform.system() != 'Linux':
        parser.error('real-header check and Linux test binding require Linux')
    compiler = os.environ.get('CXX', 'c++')
    print('Environment:', platform.system(), platform.machine(), platform.python_version())
    print(run([compiler, '--version'], display=False).splitlines()[0])
    print('Source SHA-256:', json.dumps({p.name: hashlib.sha256(p.read_bytes()).hexdigest()
          for p in sorted(HERE.iterdir()) if p.is_file()}, sort_keys=True))
    flags = ['-std=c++17', '-Wall', '-Wextra', '-Werror', '-O1', '-g', '-pthread', '-I', HERE]
    if args.sanitizer != 'none':
        flags += [f'-fsanitize={args.sanitizer}', '-fno-omit-frame-pointer']
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
    env['ASAN_OPTIONS'] = ('detect_leaks=1' if platform.system() == 'Linux'
                           else 'detect_leaks=0') + ':halt_on_error=1'
    env['UBSAN_OPTIONS'] = 'halt_on_error=1:print_stacktrace=1'
    env['TSAN_OPTIONS'] = 'halt_on_error=1'
    with tempfile.TemporaryDirectory(prefix='quillo-hook-test-') as temporary:
        out = Path(temporary)
        run([compiler, *flags, HERE / 'test_core.cpp', '-o', out / 'test_core'])
        run([out / 'test_core'], env=env, timeout=30)
        if args.linux_binding:
            # Header inspection/compilation only: no ROS setup scripts or imports.
            ros = Path('/opt/ros/jazzy/include')
            includes = [item for p in sorted(ros.iterdir()) if p.is_dir() for item in ('-I', p)]
            run([compiler, *flags, *includes, '-c', HERE / 'real_api_check.cpp',
                 '-o', out / 'real_api_check.o'])
            symbols = run(['nm', '-u', out / 'real_api_check.o'], display=False)
            assert not any(name in symbols for name in ('rcl_', 'rmw_'))
            print('PASS: installed RCL/RMW signatures; compile-only object has no setter references')
            # Sanitizers exercise native code separately; do not inject runtimes into Python.
            if args.sanitizer == 'none':
                suffix = sysconfig.get_config_var('EXT_SUFFIX')
                module = out / ('_quillo_hook_test' + suffix)
                run([compiler, *flags, '-shared', '-fPIC',
                     '-I', sysconfig.get_path('include'), '-I', '/usr/include',
                     HERE / 'test_module.cpp', '-o', module])
                symbols = run(['nm', '-u', module], display=False)
                assert not any(name in symbols for name in ('rcl_', 'rmw_', 'zenoh'))
                env['PYTHONPATH'] = str(out)
                run([sys.executable, HERE / 'test_binding.py'], env=env, timeout=30)
                print('Test module SHA-256:', hashlib.sha256(module.read_bytes()).hexdigest())
        print('PASS: isolated checks complete; real integration BLOCKED / not built')


if __name__ == '__main__':
    main()
