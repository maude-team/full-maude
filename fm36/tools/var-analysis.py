#!/usr/bin/env python3
"""Analysis of the variables of a Maude source file, for the 3.6 syntax.

  var-analysis.py FILE [--report OUT] [--apply-wildcards OUTFILE]

For each module and each declared variable, it finds:

* wildcard candidates: statements (eq, ceq, rl, crl) whose left-hand side
  contains the variable exactly once and in which the variable occurs nowhere
  else (right-hand side, condition, attributes); the variable can be written
  _ there;
* inline candidates: variables that occur in a single statement of the module;
  their declaration can be removed and the variable written X:Sort in that
  statement (its first occurrence, with the 3.6 on-the-fly scope).

The analysis is syntactic (statements are taken from the keyword to the period
that ends a line), so its results are candidates to be checked: a wildcard is a
kind variable, and replacing a variable of a sort by one changes the matching
when the sort is more specific than the argument of the operator.
"""
import re, sys, collections

KEYWORDS = ('eq', 'ceq', 'rl', 'crl')
MOD_START = re.compile(r'^\s*(fmod|mod|omod|smod|fth|th|oth|sth)\s+(\S+)')
MOD_END = re.compile(r'^\s*(endfm|endm|endom|endsm|endfth|endth|endoth|endsth)\b')
VARDECL = re.compile(r'^\s*vars?\s+(.*?)\s+:\s+(\S+)\s*\.\s*$')
STMT = re.compile(r'^\s*(eq|ceq|rl|crl)\b')
COMMENT = re.compile(r'(^|\s)(---|\*\*\*).*$')
SPLIT = re.compile(r"[\s()\[\]{},]+")


def strip_comment(line):
    return COMMENT.sub('', line)


def tokens(text):
    return [t for t in SPLIT.split(text) if t]


def split_statement(kind, text):
    """lhs and rest (rhs, condition, attributes) of a statement"""
    body = text.strip()[len(kind):]
    body = re.sub(r'^\s*\[[^\]]*\]\s*:', ' ', body)          # label
    sep = '=>' if kind in ('rl', 'crl') else '='
    depth, toks = 0, re.split(r'(\s+|[()])', body)
    for i, t in enumerate(toks):
        if t == '(':
            depth += 1
        elif t == ')':
            depth -= 1
        elif t == sep and depth == 0:
            return ''.join(toks[:i]), ''.join(toks[i + 1:])
    return body, ''


def analyze(path):
    lines = open(path, encoding='utf-8', errors='replace').read().split('\n')
    modules = []
    cur = None
    i = 0
    while i < len(lines):
        line = lines[i]
        m = MOD_START.match(line)
        if m and cur is None:
            cur = dict(name=m.group(2), start=i + 1, vars={}, stmts=[])
        elif cur is not None and MOD_END.match(line):
            cur['end'] = i + 1
            modules.append(cur)
            cur = None
        elif cur is not None:
            s = strip_comment(line)
            v = VARDECL.match(s)
            if v:
                for name in v.group(1).split():
                    cur['vars'][name] = (v.group(2), i + 1)
            st = STMT.match(s)
            if st:
                start, text = i + 1, s
                while not re.search(r'\s\.\s*$|\]\s*\.\s*$', strip_comment(lines[i])) and i + 1 < len(lines):
                    i += 1
                    text += ' ' + strip_comment(lines[i])
                cur['stmts'].append((st.group(1), start, i + 1, text))
        i += 1
    return modules


def main():
    path = sys.argv[1]
    report = sys.argv[sys.argv.index('--report') + 1] if '--report' in sys.argv else None
    out = []
    totals = collections.Counter()
    for mod in analyze(path):
        uses = collections.defaultdict(set)
        wild = []
        for kind, a, b, text in mod['stmts']:
            lhs, rest = split_statement(kind, text)
            lt, rt = tokens(lhs), tokens(rest)
            for v in mod['vars']:
                n = lt.count(v) + rt.count(v)
                if n:
                    uses[v].add(a)
                if lt.count(v) == 1 and rt.count(v) == 0:
                    wild.append((a, v))
        inline = sorted(v for v in mod['vars'] if len(uses[v]) == 1)
        unused = sorted(v for v in mod['vars'] if not uses[v])
        totals['modules'] += 1
        totals['statements'] += len(mod['stmts'])
        totals['wildcards'] += len(wild)
        totals['inline'] += len(inline)
        totals['unused'] += len(unused)
        if wild or inline or unused:
            out.append(f"## {mod['name']} (lines {mod['start']}-{mod['end']})")
            if wild:
                out.append('wildcard candidates: ' + ', '.join(f'{v}@{a}' for a, v in wild))
            if inline:
                out.append('inline candidates (one statement): ' +
                           ', '.join(f"{v}:{mod['vars'][v][0]}@{min(uses[v])}" for v in inline))
            if unused:
                out.append('declared but unused: ' + ', '.join(unused))
            out.append('')
    summary = (f"{totals['modules']} modules, {totals['statements']} statements: "
               f"{totals['wildcards']} wildcard candidates, {totals['inline']} inline candidates, "
               f"{totals['unused']} unused variables")
    text = summary + '\n\n' + '\n'.join(out)
    if report:
        open(report, 'w').write(text)
    print(summary)


if __name__ == '__main__':
    main()
