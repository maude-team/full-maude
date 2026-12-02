#!/usr/bin/env python3
"""Converts the LaTeX markup of the comments of a Maude file to plain text, and
the one-line comments starting with *** to ----.

  delatex-comments.py IN OUT

Only comment lines (lines whose first non-blank characters are *** or ---)
are changed; separator lines made only of * or - are kept.
"""
import re, sys

src = open(sys.argv[1], encoding='utf-8').read().split('\n')
out = []
for line in src:
    m = re.match(r'^(\s*)(\*\*\*|---+)(.*)$', line)
    if not m or re.fullmatch(r'\s*[*-]+\s*', line) or m.group(3).startswith(('(', '*')):
        out.append(line)
        continue
    indent, mark, text = m.groups()
    t = text
    t = re.sub(r'\\(?:texttt|emph|textit|textbf|textsf|textrm|mathit|mbox)\{([^{}]*)\}', r'\1', t)
    t = re.sub(r'\\verb(.)(.*?)\1', r'\2', t)
    t = t.replace('``', '"').replace("''", '"')
    t = re.sub(r'\\ldots\{?\}?', '...', t)
    t = re.sub(r'\$([^$]*)\$', r'\1', t)
    t = re.sub(r'~', ' ', t)
    t = re.sub(r'\\([_&%#{}$])', r'\1', t)
    t = re.sub(r'\\(?:item)\s*', '- ', t)
    if mark.startswith('***'):
        mark = '----'
    out.append(f'{indent}{mark}{t}')
open(sys.argv[2], 'w', encoding='utf-8').write('\n'.join(out))
