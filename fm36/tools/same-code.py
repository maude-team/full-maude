#!/usr/bin/env python3
"""Checks that two Maude files have the same code, that is, that they differ
only in their comments and blank space.

  same-code.py OLD NEW

Prints the first difference and exits with status 1 if the code differs.
"""
import re, sys


def code_tokens(text):
    out, depth, i, n = [], 0, 0, len(text)
    buf = []
    while i < n:
        c = text[i]
        if depth:
            depth += c == '('
            depth -= c == ')'
            i += 1
            if depth == 0:
                buf.append(' ')
            continue
        if c == '"':
            j = i + 1
            while j < n and text[j] != '"':
                j += 2 if text[j] == '\\' else 1
            buf.append(text[i:j + 1])
            i = j + 1
            continue
        if text.startswith(('---', '***'), i) and (i == 0 or text[i - 1] in ' \t\n()[]{},'):
            if text[i + 3:i + 4] == '(':
                depth = 1
                i += 4
                continue
            j = text.find('\n', i)
            i = n if j < 0 else j
            continue
        buf.append(c)
        i += 1
    return re.findall(r'"(?:\\.|[^"\\])*"|[^\s()\[\]{},]+|[()\[\]{},]', ''.join(buf))


old = code_tokens(open(sys.argv[1], encoding='utf-8').read())
new = code_tokens(open(sys.argv[2], encoding='utf-8').read())
if old == new:
    print(f'same code ({len(old)} tokens)')
    sys.exit(0)
k = next((i for i, (a, b) in enumerate(zip(old, new)) if a != b), min(len(old), len(new)))
print(f'code differs at token {k}:')
print('  old:', ' '.join(old[max(0, k - 8):k + 8]))
print('  new:', ' '.join(new[max(0, k - 8):k + 8]))
sys.exit(1)
