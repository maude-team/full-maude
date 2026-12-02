#!/bin/sh
# Rewrites the variables of full-maude36.maude (see var-rewrite.py), excluding
# the statements that Maude does not accept after the rewriting, until the
# result loads without warnings.
#   tools/var-rewrite-loop.sh IN OUT MAUDE
IN=$1; OUT=$2; MAUDE=$3
DIR=$(cd "$(dirname "$0")" && pwd)
WORK=$(mktemp -d)
: > "$WORK/exclude"
for i in 1 2 3 4 5 6 7 8; do
  TMPDIR=$WORK python3 "$DIR/var-rewrite.py" "$IN" --maude "$MAUDE" --out "$OUT" \
     --exclude "$WORK/exclude" --linemap "$WORK/map" > "$WORK/summary"
  printf 'q\n' | env -u MAUDE_LIB "$MAUDE" -no-banner -no-wrap -allow-files "$OUT" 2>&1 \
     | grep -o '^Warning: "[^"]*", line [0-9]*' | sed 's/.*line //' | sort -un > "$WORK/bad"
  n=$(wc -l < "$WORK/bad")
  echo "round $i: $(cat "$WORK/summary"); $n statements rejected"
  [ "$n" -eq 0 ] && break
  python3 - "$WORK" <<'PY'
import sys, bisect
w = sys.argv[1]
kept = [int(x) for x in open(w + '/map').read().split()]
starts = [int(x) for x in open(w + '/map.stmts').read().split()]
ex = set(int(x) for x in open(w + '/exclude').read().split())
for ln in open(w + '/bad').read().split():
    orig = kept[int(ln) - 1]
    i = bisect.bisect_right(starts, orig) - 1
    if i >= 0:
        ex.add(starts[i])
open(w + '/exclude', 'w').write('\n'.join(map(str, sorted(ex))))
PY
done
cp "$WORK/exclude" "$(dirname "$OUT")/var-rewrite-excluded.txt"
