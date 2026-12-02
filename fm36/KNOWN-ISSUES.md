# FM 3.6: known issues

Open items before the release.  Fixed items are documented in code comments.

## Test status (2026-12-02)

`tests-36/run-tests.py` (Maude `~/Maude/2026-11-23/maude`) vs. FM 3.5.1
(`run-baseline.py`); per-spec results in `tests-36/out/summary.tsv`.

| Suite | Specs | 3.6 ok | 3.5.1 ok |
|---|---|---|---|
| fm/ | 137 | 87 | 61 |
| core/ | 277 | 199 | 205 |
| maude-tests/ | 245 | 169 | 180 |

Total: 455 ok, 194 errors, 2 crashes, 8 timeouts.  53 specs pass only in 3.6,
44 only in 3.5.1 (below).  "ok" = no warnings/errors; outputs not compared.
Most 3.5.1-only passes are Core Maude features: in 3.5.1, input without
parentheses went to Core Maude.

## Regressions (pass in 3.5.1, fail in 3.6)

* **Hangs / crashes** (all fine in 3.5.1):
  * `russian-dolls`, `russianDollsFlat`, `russianDollsFlatProc`, `metaMeta`:
    timeout.  A module whose statements mention its own `['M]` never
    finishes: `solveUps` evaluates `M` while compiling it.  Needs a Core
    database entry, or at least an error.
  * `core/pruebas/gen-tree.maude`: stack overflow.
  * `viewRecursionMay2019` (fails in both, but crashes now): a view
    defined in terms of itself recurses forever; Core Maude gives an error.
  * `parameterizedConstant`, `pconst4`: timeout (pconst with parameterized
    views).
* **Unsupported Core commands** (`debug`, `resume`, `loop`, `sred`,
  `continue`): counters, debug, metaPrettyPrint, sreduce,
  objectMessageOct2018, srewrite, StrategyLanguage/parameterization.
  Decide whether to support or accept.
* **Grammar gaps**: `generated-by` (metaGeneratedBy, generatedByFebruary2023),
  kindNameDecember2022, opRenamingParseErrorMarch2023, operatorNames (op
  mapping in a view), parameterizedView, narrow2, diophantine
  (`natSystemSolve`), parameterizedPolymorphicConstantMarch2023.
* **Parse errors in user modules**: buying-strats, vending-machine-io,
  mini-maude-syntax, mini-maude-metainterpreter, fm `unification.maude`,
  ucm flatMap, fractals, recfns.
* **Other**:
  * metaUp2: ambiguity.
  * polymorphicParsingBugsNovember2020: unreduced `getMsg`.
  * StrategyLanguage/metalevel: `upModule('M, false)` of an FM module whose
    import only FM knows.
  * capra: `BINFUN{Iterable, TRIV}` not in database.
  * insertion-sort: "Incorrect parameter" (`X :: STRICT-TOTAL-ORDER + DEFAULT`).
  * blocks-world, die-hard: "the last search has no solution N" (see
    `show path` below).
  * id-unification-example, non-associative-ex, metaModuleCacheJune2018,
    moduleViewBadWarningFebruary2023, renamingInstantiationMarch2023: not
    yet looked at.
  * vistas-parametrizadas: uses the removed `Tuple` view (expected).

## Other open bugs

* `set include BOOL/TRUTH-VALUE off` has no effect: `smt.maude` is loaded
  inside FM's `TRUTH-VALUE on` block and ends with `set include BOOLEAN on`.
  Possible fix (untested): load it outside that block.
* With `set include BOOL off` and a user `Bool`,
  `ceq not(TB) ::Bool = tt if TB ::Bool = tt /\ TC ::Bool = tt .` is ambiguous
  (Core Maude parses it).  From scc/code/boolean-sc.maude.
* `rm ids NOPE .` (nonexistent module) leaves the input unprocessed.
* `(show module DATABASE .)`: "not in database" (its imports use a renamed
  `TUPLE(2){...}`; `evalCoreModule`'s fallback misses it).
* Meta-level reductions (`red metaSearch(...)` etc.) still often give "Result
  cannot be printed" / "Incorrect command".
* pconst: fails with parameterized views and in pconst, parameterizedConstant*.
* Kind variables in substitutions print as `X:`[S`]`.
* `show all` of a parameterized module omits the parameters.
* `fm36/full-maude` does not unset `MAUDE_LIB` (an old value crashes Maude
  while loading FM).

## Suspicious code (`full-maude36.maude`, lines as of Nov 27)

| Line | Where | Issue |
|---|---|---|
| 502 | `getSorts(K:Kind)` | Loops on a kind with >1 sort (tested). |
| 5537 | `solveBubbles` for `sd` | Passes `Strat2?` where `Strat1?` is meant. |
| 5545 | `sd` / `csd` | Parse lhs with different functions. |
| 8033 | `applyMapsToStrategies` | Drops all but the first strategy. |
| 9271 | `applyMapsToTerm(SRS, V)` | Builds `V.Sort` instead of `V:Sort`. |
| 9050 | `treatPar2`, `treatParAux*` | Never defined; strategy maps ignored when the view target is a theory. |
| 9573 | `fixMaps2` | Matches `class` where `attr` is meant. |
| 11318 | `parseDecl` | `'op_:_@_` where `'strat_:_@_` is meant. |
| 10259 | `kindOfModule` | May return `'smod`; `greaterLowest` has no case. |
| 11930 | `eMetaPrettyPrint` op-hook | Always prints `~>`. |
| 12381 | view pretty-printing | Sort maps under `OMS =/= none` (should be `SMS`). |
| 4060 | `getTermModule` | Overlapping equations (non-deterministic). |
| 7331 | `pseudoMatch2` | `none` = failure and empty substitution. |
| 14702 | `c-nonlinearAux` | Never recurses into argument sorts. |
| 15167 | `removeLonelyAssocs` | Messages end in `` '`) `` not `'\n`. |
| 15506 | `[show-module]` | Error case uses `nil` for `nilTermList`. |
| 15820 | `[load]` | Unused `parseModExp` condition may block it. |
| 15484 | `[select]` | Does not check the module exists. |

Dead code: `rmVariantAttrs`, `STRAT-GRAMMAR`, `includeBOOL`, `modAffdAux`,
`checkModule`, `isRegular`, `linear`, `specialAttr`, `EFlags`; duplicated
`lhs`/`rhs` equations; overlapping `axCohComplete` equations.  About 380
lines of commented-out code (largest: UNION-EXPR ~10353, FM-COMMAND-PROCESSING
~13087 and ~14068, FM-INST-EXPR-EVALUATION ~8454 and ~9020).

## Limitations (by design)

* `show path N`: N is a solution number, not a state number.
* A period ends a statement only before a declaration keyword, end of unit,
  `)` or end of input; `L . op` is taken as an end.
* Default views `@[M]` with free parameters are unsupported.
* `show desugared` = `show module`; `id-unify` = `unify`.
* Ignored with an advisory: `set print/trace/show`, `trace`, `break`,
  `print`, `profile`.  Unsupported: debugger, `loop`, `sred`.
* Removed: `TUPLE[n]`/`POWER[n]` (use `TUPLE(n)`), predefined view `Tuple`
  (use `@[TUPLE(2){A, B}]`).
* Operator names containing a `:` token must be parenthesized.
* Relative file names are relative to where `fm36/full-maude` is run;
  `load`/`cd`/`ls` need `-allow-files`/`-allow-dir`.
