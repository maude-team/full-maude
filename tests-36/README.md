# Tests for Full Maude 3.6

The non-duplicated specs of `../tests`, collected by `collect-tests.py`
(959 files, 414 kept).  `MANIFEST.tsv` gives, for each spec, its kind, the
file it was copied from, and the duplicates that were not copied.

* `fm/` — Full Maude specs: `fm-parens` (old style, input enclosed in
  parentheses) and `fm-noparens` (already written for 3.6).
* `core/` — Core Maude specs (mostly the manual and book examples), which
  Full Maude 3.6 should also accept, since its input no longer needs
  parentheses.

Duplicates are detected on the content without comments, whitespace,
parentheses, and the lines that load or select Full Maude; when there are
several versions, the one without parentheses is kept.  Of the three editions
of the manual examples (`sample-files-3.0`, `manual/examples271`,
`sample-files-2.7`), only the newest is kept.  The lines that started the old
Full Maude (`load full-maude...`, `select FULL-MAUDE .`, `loop init .`,
`set show loop ...`) were removed from the copies.

* `maude-tests/` — the tests of the Maude repository (`~/git/Maude/tests`),
  with the output of Core Maude in the `.expected` files.  They exercise Core
  Maude features, so they also measure how much of Core Maude Full Maude 3.6
  accepts.

## Running

```sh
./run-tests.py [-j N] [-t SECONDS] [paths]      # Full Maude 3.6 -> out/
./run-baseline.py [-j N] [-t SECONDS] [paths]   # Full Maude 3.5.1 on Maude 3.5.1 -> baseline/
```

Both write one transcript per spec and a `summary.tsv` (status, warnings,
errors).  A status `errors` does not necessarily mean a failure: some specs
test error messages.  Compare with the baseline to find regressions.

## Converting specs

Most `fm/` specs still use parentheses, which 3.6 accepts; they are to be
converted to the new syntax (and checked against the baseline) as part of the
3.6 work.
