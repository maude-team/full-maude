#!/usr/bin/env python3
"""Runs the specs of tests-36 through Full Maude 3.5.1 (src/fm3/full-maude351.maude
on Maude 3.5.1), to compare with Full Maude 3.6 (see run-tests.py).  Output goes
to baseline/<spec>.out and baseline/summary.tsv.

  run-baseline.py [-j N] [-t SECONDS] [--maude PATH] [PATH ...]
"""
import argparse, os, re, signal, subprocess
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
FM351 = os.path.join(HERE, '..', 'src', 'fm3', 'full-maude351.maude')
ap = argparse.ArgumentParser()
ap.add_argument('-j', type=int, default=6)
ap.add_argument('-t', type=int, default=120)
ap.add_argument('--maude', default='/Users/duran/Maude/Maude-3.5.1/maude')
ap.add_argument('paths', nargs='*', default=['fm', 'core'])
args = ap.parse_args()

specs = []
for p in args.paths:
    p = os.path.join(HERE, p)
    if os.path.isfile(p):
        specs.append(p)
    for root, _, names in os.walk(p):
        specs += [os.path.join(root, n) for n in names if n.endswith(('.fm', '.maude'))]
specs.sort()
env = dict(os.environ)
env.pop('MAUDE_LIB', None)


def run_group(cmd, timeout, **kw):
    """subprocess.run in a new process group, killed as a whole on timeout
    (so that no Maude process is left running)"""
    p = subprocess.Popen(cmd, start_new_session=True, stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE, text=True, **kw)
    try:
        out, err = p.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL)
        out, err = p.communicate()
        raise subprocess.TimeoutExpired(cmd, timeout, output=out)
    return subprocess.CompletedProcess(cmd, p.returncode, out, err)


def run(spec):
    rel = os.path.relpath(spec, HERE)
    out = os.path.join(HERE, 'baseline', rel + '.out')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    status = None
    try:
        r = run_group([args.maude, '-no-banner', '-batch', FM351, spec],
                           cwd=os.path.dirname(spec), stdin=subprocess.DEVNULL,
                           timeout=args.t, env=env)
        text = r.stdout + r.stderr
    except subprocess.TimeoutExpired as e:
        text = e.stdout.decode(errors='replace') if isinstance(e.stdout, bytes) else (e.stdout or '')
        status = 'timeout'
    open(out, 'w').write(text)
    w = len(re.findall(r'^\s*Warning:', text, re.M))
    e = len(re.findall(r'^\s*Error:', text, re.M))
    return rel, status or ('ok' if w + e == 0 else 'errors'), w, e


with ThreadPoolExecutor(args.j) as ex:
    results = list(ex.map(run, specs))
with open(os.path.join(HERE, 'baseline', 'summary.tsv'), 'w') as s:
    s.write('spec\tstatus\twarnings\terrors\n')
    for r in results:
        s.write('\t'.join(map(str, r)) + '\n')
counts = {}
for _, st, _, _ in results:
    counts[st] = counts.get(st, 0) + 1
print(f'{len(results)} specs: ' + ', '.join(f'{v} {k}' for k, v in sorted(counts.items())))
