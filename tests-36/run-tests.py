#!/usr/bin/env python3
"""Runs the specs of tests-36 through Full Maude 3.6.

  run-tests.py [-j N] [-t SECONDS] [--maude PATH] [--smoke] [PATH ...]

--smoke runs the specs listed in smoke.txt.  Results are merged into
out/summary.tsv, and only the specs whose status changed are printed.

Each spec (all the .fm and .maude files under the given paths, by default fm/
and core/) is loaded with fm36/full-maude, with an empty standard input.  The
transcript goes to out/<spec>.out, and a summary to out/summary.tsv: per spec,
its status (ok, errors, crash, timeout) and the number of warnings and errors
in the transcript; crash is a stack overflow or an internal error of Maude.
The Maude binary is --maude, or $MAUDE, or the experimental build.
"""
import argparse, os, re, signal, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
FM = os.path.join(HERE, '..', 'fm36', 'full-maude')
DEFAULT_MAUDE = '/Users/duran/Maude/2026-11-23/maude'

ap = argparse.ArgumentParser()
ap.add_argument('-j', type=int, default=3)
ap.add_argument('-t', type=int, default=120)
ap.add_argument('--maude', default=os.environ.get('MAUDE', DEFAULT_MAUDE))
ap.add_argument('--smoke', action='store_true')
ap.add_argument('paths', nargs='*')
args = ap.parse_args()
if args.smoke:
    args.paths += [l.strip() for l in open(os.path.join(HERE, 'smoke.txt'))
                   if l.strip() and not l.startswith('#')]
elif not args.paths:
    args.paths = ['fm', 'core']

specs = []
for p in args.paths:
    p = os.path.join(HERE, p) if not os.path.isabs(p) else p
    if os.path.isfile(p):
        specs.append(p)
    for root, _, names in os.walk(p):
        specs += [os.path.join(root, n) for n in names if n.endswith(('.fm', '.maude'))
                  and not os.path.islink(os.path.join(root, n))]   # links: files loaded by specs
specs.sort()

env = dict(os.environ, MAUDE=args.maude)
env.pop('MAUDE_LIB', None)          # an older MAUDE_LIB forces the wrong prelude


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
    out = os.path.join(HERE, 'out', rel + '.out')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    try:
        r = run_group([FM, os.path.basename(spec)], cwd=os.path.dirname(spec),
                           stdin=subprocess.DEVNULL,
                           timeout=args.t, env=env)
        text = r.stdout + r.stderr
        status = None
    except subprocess.TimeoutExpired as e:
        text = (e.stdout or b'').decode(errors='replace') if isinstance(e.stdout, bytes) else (e.stdout or '')
        status = 'timeout'
    open(out, 'w').write(text)
    warnings = len(re.findall(r'^\s*Warning:', text, re.M))
    errors = len(re.findall(r'^\s*Error:', text, re.M))
    if status is None:
        # a crash (stack overflow, internal error) prints no Warning/Error line
        if re.search(r'^(Fatal error|Maude internal error)', text, re.M):
            status = 'crash'
        else:
            status = 'ok' if warnings + errors == 0 else 'errors'
    return rel, status, warnings, errors


with ThreadPoolExecutor(args.j) as ex:
    results = list(ex.map(run, specs))

summary = os.path.join(HERE, 'out', 'summary.tsv')
old = {}
if os.path.exists(summary):
    for l in open(summary).read().split('\n')[1:]:
        if l:
            f = l.split('\t')
            old[f[0]] = f[1:]
new = dict(old)
for r in results:
    new[r[0]] = list(map(str, r[1:]))
with open(summary, 'w') as s:
    s.write('spec\tstatus\twarnings\terrors\n')
    for k in sorted(new):
        s.write('\t'.join([k] + new[k]) + '\n')

counts = {}
for rel, st, w, e in results:
    counts[st] = counts.get(st, 0) + 1
    o = old.get(rel)
    if o is None:
        print(f'NEW   {rel}: {st}')
    elif o[0] != st:
        print(f'{"FIXED" if st == "ok" else "BROKE"} {rel}: {o[0]} -> {st}')
print(f'{len(results)} specs: ' + ', '.join(f'{v} {k}' for k, v in sorted(counts.items())))
