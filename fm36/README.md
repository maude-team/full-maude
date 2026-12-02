# Full Maude 3.6

Target version for the next release (the 4.0 work in `src/fm4` is on hold;
3.6 is built from it).  Runs on Maude 3.6; developed with the experimental
build at `/Users/duran/Maude/2026-11-23/maude`.

## Files

| File | What it is |
|---|---|
| `full-maude36.maude` | Full Maude itself.  Defines everything, starts nothing, so that other tools (MFE, …) can load it and extend it. |
| `fm-grammar.maude` | The signature of the Full Maude language (loaded by `full-maude36.maude`). |
| `start.maude` | Loads `full-maude36.maude` and starts it with `erew init .` |
| `full-maude` | Launcher script (recommended). |

## Running

```sh
fm36/full-maude [file ...]
```

Loads the given files and then reads commands from the terminal, at the
`Full Maude>` prompt.  The launcher runs Maude with `-allow-files` (needed by
`load`) and passes the current directory to Full Maude, so that relative file
names work.  The Maude binary is `$MAUDE`, or the first `maude` on the `PATH`.
Make sure `MAUDE_LIB` does not point to an older prelude.

Without the launcher: `maude -allow-files fm36/start.maude`; relative file
names are then resolved against `fm36/`, because Maude runs a file from its
own directory.

## Input

Input is read with the standard-stream and file APIs, not with `LOOP-MODE`, so
modules, views and commands need **no enclosing parentheses**:

```maude
fmod NAT-LIST is
  pr NAT .
  ...
endfm

red sum(1 2 3) .
```

* An input may span several lines: tokens are accumulated until they parse
  (the prompt changes to `>` meanwhile).
* Comments are as in Core Maude: `---` / `***` to the end of the line, and
  `---(` … `)` / `***(` … `)` over several lines.
* `load <file>` reads a file of Full Maude input.  Loads nest; a relative name
  is resolved against the directory of the file containing the `load`.  If
  the file does not exist, `<file>.fm` and `<file>.maude` are tried.
* `eof` stops reading the current file; `quit` (or `q`) leaves Full Maude.
* For backwards compatibility, input enclosed in parentheses is still accepted.

## Status (Nov 27 2026)

Implemented, on top of the Full Maude 4 code:

* Input without parentheses (old parenthesized input still accepted), with
  comments, nested `load`/`in`/`sload`, `cd`/`pwd`/`ls`, `eof`, `quit`.
* Core Maude syntax: multi-token operator names (`op _,_`, `op <_;_>`),
  periods inside statements (`L . S`, metarepresented modules), conditions
  with any precedence, empty modules, parameterized constants (`pconst`).
* Module transformers `T[ME, ...](options)`, `TUPLE(n)`, `POWER(n)`, default
  views `@[M]`, `@[M](S)`; the old `TUPLE[n]`/`POWER[n]` were removed.
* Commands: `erew` (through a meta-interpreter), `show path [labels] N`,
  `get [irredundant] variants`, `[filtered] variant unify`,
  `asymmetric variant unify`, `irred unify`, `variant match`, `show mod`,
  `show desugared`, `show sds`, `show kinds`; the `[narrowing]` attribute.
* The Maude library files (`file.maude`, `socket.maude`, `model-checker.maude`,
  ...) are loaded in Core Maude and importable from Full Maude.
* Wildcards and in-line variables in the code of Full Maude (only where the
  behaviour is unchanged; see `tools/var-rewrite.py`), and revised comments.

Everything pending (limitations, bugs, failing tests, dead code) is in
[KNOWN-ISSUES.md](KNOWN-ISSUES.md).  Tests: `../tests-36`.

Tools in `tools/`: `same-code.py` (two files differ only in comments),
`var-rewrite.py` / `var-rewrite-loop.sh` / `wildcard-check.maude` (wildcards and
in-line variables), `delatex-comments.py`, `var-analysis.py`.
