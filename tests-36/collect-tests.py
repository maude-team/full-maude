#!/usr/bin/env python3
"""Collect the non-duplicated specs of full-maude/tests into tests-36.

Usage: collect_tests.py SRC_TESTS_DIR DEST_DIR [--apply]
Without --apply only prints the plan.
"""
import hashlib, os, re, shutil, sys
from collections import defaultdict

SRC, DEST = sys.argv[1], sys.argv[2]
APPLY = '--apply' in sys.argv

EXCLUDE_DIRS = {'samples', '__pycache__'}
EXCLUDE_FILES = {'run-all-tests.fm', 'trace.maude'}
EXTS = {'.fm', '.maude'}

# successive editions of the Maude manual / book examples: newest first
MANUAL_EDITIONS = ['sample-files-3.0', 'manual/examples271', 'sample-files-2.7']
# preference among the rest, when two files have the same normalized content
PRIORITY = ['pruebas', 'examples', 'bug-reports', 'steven', 'theory-views',
            'strategies', '.', 'sample-files-fm3.2'] + MANUAL_EDITIONS

FM_INPUT = re.compile(
    r'^\s*\(\s*(fmod|mod|omod|fth|th|oth|smod|sth|view|red|reduce|rew|rewrite|frew|'
    r'frewrite|erew|srew|dsrew|search|select|show|set|load|unify|variant|get|match|xmatch|'
    r'narrow|vu-narrow|fvu-narrow|cont|continue|down|parse|make|check|remove|rm|help|'
    r'id-unify|sd|smt-search)\b', re.M)
FM_MARKERS = re.compile(r'^\s*(load\s+\S*full-maude|select\s+FULL-MAUDE|loop\s+init)', re.M | re.I)
COMMENT = re.compile(r'(^|(?<=[\s()\[\]{},]))(---|\*\*\*)(?!\().*$', re.M)


def area(rel):
    d = os.path.dirname(rel) or '.'
    for p in PRIORITY:
        if d == p or d.startswith(p + '/'):
            return p
    return d


def normalize(text):
    text = COMMENT.sub('', text)
    text = FM_MARKERS.sub('', text)
    text = re.sub(r'^\s*set\s+show\s+.*$', '', text, flags=re.M)
    return re.sub(r'[\s()]', '', text)


def kind(text, path):
    if FM_INPUT.search(text):
        return 'fm-parens'
    if path.endswith('.fm') or FM_MARKERS.search(text):
        return 'fm-noparens'
    return 'core'


files = []
for root, dirs, names in os.walk(SRC):
    dirs[:] = [d for d in dirs if d not in EXCLUDE_DIRS]
    for n in names:
        if os.path.splitext(n)[1] not in EXTS or n in EXCLUDE_FILES:
            continue
        full = os.path.join(root, n)
        rel = os.path.relpath(full, SRC)
        if os.path.getsize(full) > 200_000:      # copies of Full Maude itself
            continue
        text = open(full, encoding='utf-8', errors='replace').read()
        files.append(dict(rel=rel, full=full, text=text, area=area(rel),
                          kind=kind(text, rel), mtime=os.path.getmtime(full),
                          h=hashlib.sha1(normalize(text).encode()).hexdigest()))


def rank(f):
    return (f['kind'] == 'fm-parens',             # paren-less versions first
            PRIORITY.index(f['area']) if f['area'] in PRIORITY else 99,
            -f['mtime'])


# 1. identical normalized content
groups = defaultdict(list)
for f in files:
    groups[f['h']].append(f)
kept, dropped = [], []
for g in groups.values():
    g.sort(key=rank)
    kept.append(g[0])
    for f in g[1:]:
        dropped.append((f, g[0], 'same content'))

# 2. manual editions: keep only the newest edition of each file name
by_name = defaultdict(list)
for f in kept:
    if f['area'] in MANUAL_EDITIONS:
        rest = f['rel'].split('/', 1 if f['area'] != 'manual/examples271' else 2)[-1]
        by_name[os.path.splitext(rest)[0]].append(f)
for name, g in by_name.items():
    g.sort(key=lambda f: (MANUAL_EDITIONS.index(f['area']), f['kind'] == 'fm-parens'))
    best_area = g[0]['area']
    for f in g:
        if f['area'] != best_area:
            kept.remove(f)
            dropped.append((f, g[0], 'older manual edition'))


# destination: fm/ for Full Maude specs, core/ for Core Maude specs; the
# subdirectory keeps the origin (manual editions merged into manual/)
def dest(f):
    sub = 'fm' if f['kind'].startswith('fm') else 'core'
    a = f['area']
    if a in MANUAL_EDITIONS:
        origin = 'manual'
        rel = f['rel'][len(a) + 1:]
    elif a == '.':
        origin, rel = 'misc', f['rel']
    else:
        origin, rel = a, f['rel'][len(a) + 1:]
    return os.path.join(sub, origin, rel)


plan = sorted(((dest(f), f) for f in kept), key=lambda x: x[0])
seen = set()
for d, f in plan:
    assert d not in seen, d
    seen.add(d)

counts = defaultdict(int)
for d, f in plan:
    counts[(d.split('/')[0], f['kind'])] += 1
print(f'{len(files)} files, {len(kept)} kept, {len(dropped)} dropped')
for k, v in sorted(counts.items()):
    print(f'  {k[0]:5} {k[1]:12} {v}')
reasons = defaultdict(int)
for _, _, r in dropped:
    reasons[r] += 1
print('  dropped:', dict(reasons))

if APPLY:
    for d, f in plan:
        target = os.path.join(DEST, d)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        shutil.copy2(f['full'], target)
    with open(os.path.join(DEST, 'MANIFEST.tsv'), 'w') as m:
        m.write('file\tkind\tsource\tduplicates (not copied)\n')
        dups = defaultdict(list)
        for f, k, r in dropped:
            dups[k['rel']].append(f"{f['rel']} ({r})")
        for d, f in plan:
            m.write(f"{d}\t{f['kind']}\ttests/{f['rel']}\t{'; '.join('tests/' + x for x in dups[f['rel']])}\n")
else:
    for d, f in plan[:400]:
        print(f"{f['kind']:12} {d:60} <- {f['rel']}")
