# metaParse on a strategy unit with a polymorphic operator (Core Maude)

For the Maude developers. `crash.maude` defines, at the metalevel, a unit with a sort,
two constants and a polymorphic operator `_=_ : Universal Universal -> @Condition@`, as
a system theory (`th`), a strategy module (`smod`) and a strategy theory (`sth`), and
parses `c = b` in each of them:

| Unit | `metaParse(U, 'c '= 'b, '@Condition@)` |
|---|---|
| `th` | `{'_=_['c.S, 'b.S], '@Condition@}` |
| `smod` | "Maude internal error" (abort) |
| `sth` | does not terminate |

Maude 2026-11-23 (git a47ee0, macOS arm64); the experimental Maude of November 2026
aborts too. Full Maude 3.6 parses the statements of modules and theories this way, and
works around it by turning strategy units without strategies into system modules and
theories before parsing (`parseMod` in `full-maude36.maude`); see
`../theory-with-statements-hangs`.
