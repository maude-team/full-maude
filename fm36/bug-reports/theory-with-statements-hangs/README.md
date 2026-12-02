# A theory with an equation or a rule is never introduced

**Fixed (2026-12-01).** Cause: Core Maude's `metaParse` loops on a strategy theory (`sth`),
and aborts with "Maude internal error" on a strategy module (`smod`), when the unit has a
polymorphic operator (`Universal`) and no `BOOL`, which is how Full Maude parses the
statements of a theory (`eq_=_.`, `rl_=>_.`, and the `_=_` of conditions). Full Maude now
turns such units without strategies into system modules or theories before parsing
(`parseMod`, also applied to the module for conditions, `addInfoConds`). Core Maude
reproduces the abort with `red metaParse(smod ... op '_=_ : 'Universal 'Universal ->
'@Condition@ [poly(1 2) ...] ..., 'c '= 'b, '@Condition@) .` (Maude 2026-11-23), worth
reporting to the Maude developers.

**Full Maude 3.6 loops** when it enters a theory (`fth` or `th`) that has an equation,
a conditional equation or a rule. The same declarations in a module (`fmod`, `mod`) are
introduced at once, and a theory with only sorts, operators and memberships is
introduced. Core Maude and Full Maude 3.5.1 (on Maude 3.5.1) introduce all of them, so
this is a regression of 3.6. It is there in the versions of Nov 27 2026 and Dec 1 2026.

Minimal case, `theory-hangs.fm`:

```maude
fth T is
  sort S .
  ops a b : -> S .
  eq a = b .
endfth
```

```sh
timeout 20 fm36/full-maude fm36/bug-reports/theory-with-statements-hangs/theory-hangs.fm
```

prints nothing after the banner until the time limit (no "Introduced theory T").

## Variants (Full Maude 3.6, 20 s limit; experimental Maude, Dec 2026)

| Unit | Introduced? |
|---|---|
| `fth` with `assoc` `__` and `eq L L = L` (found with MTA's test `poly/idem-semigroup`) | no (hangs) |
| the same `fth` without the equation | yes |
| the same as an `fmod` | yes |
| `fth` with `comm` `__` and `eq L L = L` | no |
| `fth` with `__` without attributes and `eq L L = L` | no |
| `fth` with an `assoc` `f` and a ground equation `eq f(a, b) = a` | no |
| `fth` with constants and `eq a = b` | no |
| `fth` with constants and `ceq a = b if a = b` | no |
| `fth` with constants and `mb a : S` | yes |
| `th` with `assoc` `__` and `eq L L = L` | no |
| `th` with constants and `rl a => b` | no |

So the operator attributes do not matter: any equation or rule in a theory does.
`variants.fm` has some of these cases (load them one by one).

Found on 2026-12-01 while moving MTA into MFE (`tests/mta/poly/idem-semigroup.maude` in
MFE is left out of its tests until this is fixed).

## Fixed (2026-12-01)

Cause: Core Maude (experimental build; 3.5.1 is fine) loops in `metaParse` on a
strategy module with a polymorphic operator and no BOOL.  Full Maude parses the
statements of a theory in such a module (an `smod` plus the polymorphic
`eq_=_.` / `rl_=>_.` operators).  Workaround in `full-maude36.maude`:
`parseMod` turns a strategy module without strategies into the equivalent
system module before parsing.  Core Maude bug: `../maude-smod-poly-metaparse/`.
