# A variable declared on the fly cannot be reused without its sort in a condition

**Fixed (2026-12-01):** all the statements of `on-the-fly.fm` are now kept, with the
variables of the conditions resolved.

In Core Maude, a variable declared on the fly in a statement (`X:Nat`) can be written
without its sort in the rest of the statement (`X`). Full Maude 3.6 accepts this in the
lefthand and righthand sides, but not in the condition:

```maude
ceq f(Y:Nat, 0) = 0 if Y = 1 .
```

gives `Warning: Parse error in Y <---*HERE*` (twice), and the statement is **dropped
while the module is still introduced** ("Introduced module ON-THE-FLY"), so the error
is easy to miss. The same happens with a kind (`ceq g(f(Z:[Nat], 0)) = 0 if Z = 1 .`).
Core Maude accepts the module as it is. (Full Maude 3.5.1 does not support the feature
at all: it rejects `eq f(X:Nat, X) = 0 .`.)

`on-the-fly.fm` has the accepted cases (lefthand side, righthand side, a declared
variable in the condition, the sort repeated in the condition) and the two rejected ones:

```sh
fm36/full-maude fm36/bug-reports/on-the-fly-variable-in-condition/on-the-fly.fm
```

The statement's condition seems to be parsed without the variables that the lefthand side
declares on the fly. Workarounds: repeat the sort in the condition (`if Y:Nat = 1`), or
declare the variable with `var`.

Found on 2026-11-27 with MFE's SCC examples (`examples/scc/boolean-sc.maude` in MFE
declares its variables because of this).

## Fixed (2026-12-01)

The condition of a `ceq`, `crl` or `cmb` is parsed separately from the rest of
the statement; the variables of the parsed lefthand and righthand sides are
now added to the variables used to parse the condition (`addVars`).
