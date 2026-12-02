#!/usr/bin/env python3
"""Rewrites the variables of a Maude file with the 3.6 syntax.

  var-rewrite.py FILE --maude MAUDE [--load FILE] [--out OUT] [--report REPORT]
                 [--no-wildcards] [--no-inline] [--no-unused]

* Wildcards: a variable of a kind that occurs once in a statement (eq, ceq,
  rl, crl), in its left-hand side, as an argument of a prefix operator
  f(..., X, ...), is replaced by _ (a wildcard is a kind variable).  With
  --any-sort, also variables of sorts for which tools/wildcard-check.maude
  says that the matching only changes on terms with no sort; this is not
  safe for Full Maude itself, whose errors are such terms.
* Inline variables: a variable used in a single statement of its module is
  written X:Sort at its first occurrence in that statement, and its
  declaration is removed (only when the sort is a single token).
* Unused variables: declarations of variables used in no statement are removed.

The file named by --load (default: FILE) is loaded in Maude to get the
modules for the check (FILE itself, or a file that loads it).
"""
import argparse, collections, os, re, subprocess, sys, tempfile

ap = argparse.ArgumentParser()
ap.add_argument('file')
ap.add_argument('--maude', required=True)
ap.add_argument('--load')
ap.add_argument('--out')
ap.add_argument('--report')
ap.add_argument('--no-wildcards', action='store_true')
ap.add_argument('--no-inline', action='store_true')
ap.add_argument('--no-unused', action='store_true')
ap.add_argument('--any-sort', action='store_true',
                help='also variables of sorts, when wildcard-check.maude says it is safe')
ap.add_argument('--exclude', help='file with the (0-based) first lines of statements to keep as they are')
ap.add_argument('--linemap', help='file to write, for each output line, its line in the input')
args = ap.parse_args()

HERE = os.path.dirname(os.path.abspath(__file__))
MOD_START = re.compile(r'^(fmod|mod|omod|smod|fth|th|oth|sth)\s+([^\s{]+)')
MOD_END = re.compile(r'^(endfm|endm|endom|endsm|endfth|endth|endoth|endsth)\b')
VARDECL = re.compile(r'^(\s*)(vars?)(\s+)(.*?)(\s+:\s+)(\S+)(\s*\.\s*)$')
STMT = re.compile(r'^\s*(eq|ceq|cq|rl|crl|mb|cmb|sd|csd)\b')
TOKEN = re.compile(r"[^\s()\[\]{},]+")

src = open(args.file, encoding='utf-8').read().split('\n')


# ---------------------------------------------------------------- comments
def code_mask(lines):
    """for each line, the text without comments (multi-line ones included)"""
    out, depth = [], 0
    for line in lines:
        res, i = [], 0
        while i < len(line):
            if depth:
                c = line[i]
                depth += c == '('
                depth -= c == ')'
                res.append(' ')
                i += 1
                continue
            m = re.match(r'(---|\*\*\*)', line[i:])
            if m and (i == 0 or line[i - 1] in ' \t()[]{},'):
                if line[i + 3:i + 4] == '(':
                    depth = 1
                    res.append(' ' * 4)
                    i += 4
                    continue
                res.append(' ' * (len(line) - i))
                break
            if line[i] == '"':                       # string literal
                j = i + 1
                while j < len(line) and line[j] != '"':
                    j += 2 if line[j] == '\\' else 1
                res.append(line[i:j + 1])
                i = j + 1
                continue
            res.append(line[i])
            i += 1
        out.append(''.join(res))
    return out


code = code_mask(src)


# ---------------------------------------------------------------- structure
def parse():
    modules, cur, i = [], None, 0
    while i < len(code):
        line = code[i]
        m = MOD_START.match(line)
        if m and cur is None:
            cur = dict(name=m.group(2), start=i, vars={}, decls=[], stmts=[])
        elif cur is not None and MOD_END.match(line):
            cur['end'] = i
            modules.append(cur)
            cur = None
        elif cur is not None:
            v = VARDECL.match(line)
            if v:
                cur['decls'].append(i)
                for name in v.group(4).split():
                    cur['vars'][name] = (v.group(6), i)
            st = STMT.match(line)
            if st:
                start = i
                while i + 1 < len(code) and not ends_statement(i):
                    i += 1
                cur['stmts'].append((st.group(1), start, i))
        i += 1
    return modules


DECL_KEYWORDS = {'eq', 'ceq', 'cq', 'rl', 'crl', 'mb', 'cmb', 'sd', 'csd', 'var', 'vars', 'op',
                 'ops', 'sort', 'sorts', 'subsort', 'subsorts', 'class', 'classes', 'subclass',
                 'subclasses', 'msg', 'msgs', 'strat', 'strats', 'protecting', 'pr', 'including',
                 'inc', 'extending', 'ex', 'generated-by'}


def ends_statement(i):
    """line i ends a statement: it ends with a period and the next line with
    code starts a declaration or ends the module (as in Core Maude, a period
    followed by anything else is part of the statement)"""
    if not re.search(r'(\s|\]|\))\.\s*$', code[i]):
        return False
    j = i + 1
    while j < len(code) and not code[j].strip():
        j += 1
    if j >= len(code):
        return True
    first = code[j].split()[0]
    return first in DECL_KEYWORDS or bool(MOD_END.match(code[j]))


def stmt_tokens(a, b):
    """tokens of a statement as (line, start, end, text)"""
    toks = []
    for ln in range(a, b + 1):
        for m in TOKEN.finditer(code[ln]):
            toks.append((ln, m.start(), m.end(), m.group()))
    return toks


def lhs_end(kind, a, b):
    """index (in the statement's character stream) separating lhs from rest:
    returns the (line, col) of the first top-level = or =>"""
    sep = '=>' if kind in ('rl', 'crl') else ('=' if kind in ('eq', 'ceq', 'cq') else None)
    if sep is None:
        return None
    depth = 0
    for ln in range(a, b + 1):
        line = code[ln]
        for m in re.finditer(r'[()\[\]]|\S+', line):
            t = m.group()
            if t in '([':
                depth += 1
            elif t in ')]':
                depth -= 1
            elif t == sep and depth <= (1 if kind in ('rl', 'crl') and False else 0):
                return (ln, m.start())
    return None


def parent_op(ln, col):
    """operator and argument position of the argument at (ln, col), if it is an
    argument of a prefix operator f(..., X, ...)"""
    depth, commas = 0, 0
    l, c = ln, col - 1
    while l >= 0:
        line = code[l]
        while c >= 0:
            ch = line[c]
            if ch in ')]}':
                depth += 1
            elif ch in '([{':
                if depth == 0:
                    if ch != '(':
                        return None
                    m = re.search(r"([^\s()\[\]{},]+)$", line[:c])
                    if not m or line[c - 1:c].isspace():
                        return None
                    return (m.group(1), commas + 1)
                depth -= 1
            elif ch == ',' and depth == 0:
                commas += 1
            c -= 1
        l -= 1
        c = len(code[l]) - 1 if l >= 0 else -1
    return None


def neighbours_ok(toks, i):
    """the token is a whole argument: preceded by ( or , and followed by , or )"""
    ln, s, e, t = toks[i]
    before = code[ln][:s].rstrip()
    after = code[ln][e:].lstrip()
    return before[-1:] in ('(', ',') and after[:1] in (',', ')')


# ---------------------------------------------------------------- maude check
def maude_safe(names):
    load = args.load or args.file
    lines = [f"load {os.path.join(HERE, 'wildcard-check.maude')}"]
    for n in names:
        lines.append(f"red in WILDCARD-CHECK : safeWildcards(upModule('{n}, false)) .")
    with tempfile.NamedTemporaryFile('w', suffix='.maude', delete=False) as f:
        f.write('\n'.join(lines) + '\nquit\n')
        tmp = f.name
    env = dict(os.environ)
    env.pop('MAUDE_LIB', None)
    r = subprocess.run([args.maude, '-no-banner', '-no-wrap', '-no-advise', '-allow-files',
                        os.path.abspath(load), tmp], capture_output=True, text=True,
                       stdin=subprocess.DEVNULL, env=env)
    os.unlink(tmp)
    open(os.path.join(tempfile.gettempdir(), 'wildcard-check.out'), 'w').write(r.stdout + r.stderr)
    results = re.findall(r'^result (?:[\w<>{}]+): (.*?)$', r.stdout, re.M)
    out = {}
    blocks = r.stdout.split('==========================================')
    reds = [b for b in blocks if 'safeWildcards(upModule(' in b]
    for n, b in zip(names, reds):
        m = re.search(r'result \S+: (.*)', b, re.S)
        safe = set()
        if m and re.match(r"QidList|NeQidList|TypeList|NeTypeList|Sort|Qid", b.split('result ')[-1]):
            qids = re.findall(r"'([^\s']+)", m.group(1))
            for k in range(0, len(qids) - 2, 3):
                if qids[k + 1].isdigit():
                    safe.add((qids[k], int(qids[k + 1]), qids[k + 2]))
        out[n] = safe
    return out


# ---------------------------------------------------------------- rewriting
modules = parse()
edits = []           # (line, start, end, replacement)
removed = collections.defaultdict(set)   # decl line -> var names to remove
report = []
counts = collections.Counter()

safe = maude_safe([m['name'] for m in modules]) if not args.no_wildcards else {}
excluded = set()
if args.exclude and os.path.exists(args.exclude):
    excluded = set(int(x) for x in open(args.exclude).read().split())

for mod in modules:
    uses = collections.defaultdict(list)   # var -> list of (stmt index, token index)
    toks_of = []
    for si, (kind, a, b) in enumerate(mod['stmts']):
        toks = stmt_tokens(a, b)
        toks_of.append(toks)
        for ti, (ln, s, e, t) in enumerate(toks):
            if t in mod['vars']:
                uses[t].append((si, ti))
    wildcarded = set()
    if not args.no_wildcards:
        for si, (kind, a, b) in enumerate(mod['stmts']):
            if kind not in ('eq', 'ceq', 'rl', 'crl') or a in excluded:
                continue
            sep = lhs_end(kind, a, b)
            if sep is None:
                continue
            toks = toks_of[si]
            in_stmt = collections.Counter(t for (_, _, _, t) in toks)
            # on-the-fly variables of a kind, X:[S], occurring once, as a
            # whole argument in the left-hand side
            kv = re.compile(r"(?<![\w'@$?:-])([A-Za-z][\w'@$?-]*:\[[^\]\s,()]+\])")
            found = [(ln, m.start(), m.end(), m.group(1))
                     for ln in range(a, b + 1) for m in kv.finditer(code[ln])]
            cnt = collections.Counter(t for (_, _, _, t) in found)
            for (ln, s0, e0, t) in found:
                before = code[ln][:s0].rstrip()[-1:]
                after = code[ln][e0:].lstrip()[:1]
                if cnt[t] == 1 and (ln, s0) < sep and before in ('(', ',') and after in (',', ')'):
                    edits.append((ln, s0, e0, '_'))
                    counts['wildcards (on-the-fly kind variables)'] += 1
            for ti, (ln, s, e, t) in enumerate(toks):
                if t not in mod['vars'] or in_stmt[t] != 1 or (ln, s) >= sep:
                    continue
                if not neighbours_ok(toks, ti):
                    continue
                po = parent_op(ln, s)
                if po is None:
                    continue
                f, pos = po
                sort = mod['vars'][t][0]
                # Only variables of a kind become wildcards (which are kind
                # variables): Full Maude represents errors as terms with no
                # sort (unitError(...) : [Module], ...), and its equations use
                # variables of sorts precisely not to match them.
                if not args.any_sort and not sort.startswith('['):
                    continue
                if args.any_sort and (f, pos, t) not in safe.get(mod["name"], set()):
                    continue
                if True:
                    edits.append((ln, s, e, '_'))
                    wildcarded.add((si, ti))
                    counts['wildcards'] += 1
    # remaining uses
    live = {v: [u for u in us if u not in wildcarded] for v, us in uses.items()}
    for v, (sort, dl) in mod['vars'].items():
        stmts = sorted(set(si for si, _ in live.get(v, [])))
        if not stmts:
            if not args.no_unused or uses.get(v):
                removed[dl].add(v)
                counts['unused' if not uses.get(v) else 'removed after wildcards'] += 1
        elif len(stmts) == 1 and not args.no_inline and re.fullmatch(r'[^\s,]+', sort) \
                and mod['stmts'][stmts[0]][1] not in excluded:
            si, ti = min(u for u in live[v] if u[0] == stmts[0])
            ln, s, e, t = toks_of[si][ti]
            edits.append((ln, s, e, f'{t}:{sort}'))
            removed[dl].add(v)
            counts['inline'] += 1

# apply edits (right to left within each line)
lines = list(src)
by_line = collections.defaultdict(list)
for ln, s, e, r in edits:
    by_line[ln].append((s, e, r))
for ln, es in by_line.items():
    line = lines[ln]
    for s, e, r in sorted(es, reverse=True):
        line = line[:s] + r + line[e:]
    lines[ln] = line
drop = set()
for dl, names in removed.items():
    m = VARDECL.match(lines[dl])
    if not m:
        continue
    keep = [n for n in m.group(4).split() if n not in names]
    if not keep:
        drop.add(dl)
    else:
        kw = 'vars' if len(keep) > 1 else 'var '
        lines[dl] = f"{m.group(1)}{kw}{m.group(3)}{' '.join(keep)}{m.group(5)}{m.group(6)}{m.group(7)}"
kept = [i for i in range(len(lines)) if i not in drop]
lines = [lines[i] for i in kept]
if args.linemap:
    open(args.linemap, 'w').write('\n'.join(map(str, kept)))
stmt_starts = sorted(a for m in modules for (_, a, _) in m['stmts'])
if args.linemap:
    open(args.linemap + '.stmts', 'w').write('\n'.join(map(str, stmt_starts)))

open(args.out or args.file, 'w').write('\n'.join(lines))
summary = ', '.join(f'{v} {k}' for k, v in counts.items())
print(summary)
if args.report:
    open(args.report, 'w').write(summary + '\n')
