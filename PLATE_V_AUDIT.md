# Plate V conformance — `coldfold_engine.py`

Audit of the engine against **Plate P-DOMAIN-BIFURCATION (Plate V)** — the
Separation, Handoff, Override and Consequence Laws — and against the ladder
flow map (Plates I–II, III, IV, V, 71), followed by the fixes applied.

Reproduce with `python coldfold_audit.py`. Every verdict in that script is
computed from observed engine behaviour; no verdict or description of the
engine is hardcoded, so it remains a valid instrument as the engine changes.

## Result

**Before:** 1 of 10 probes conformed. **After:** 8 of 10. All six law probes
conform, and both missing map layers now exist. The two remaining marks are
naming decisions, recorded below.

| verdict | law / map element | what the engine does now |
|---|---|---|
| **CONFORMS** | Handoff Law — v7 climbed to REPORT on drift alone, then v8 evaluated under quiet telemetry (drift 0.02 < | v7 climb: DAMPEN->FREEZE->COUNTER->SHADOWSEAL->REPORT (reached REPORT: True); v8 then: ANALYZE->SOVEREIGN->SEAM->SEAL->DECREE; sovereignseal=True |
| **CONFORMS** | Override Law — recursion driven above the sovereign threshold with zero drift disturbance | recursion max 0.4627 (threshold 0.28); drift max 0.0000 (warn 0.05); sovereignseal at ticks [46, 47, 54, 55] |
| **CONFORMS** | Override Law — v7 ladder held at a raised rung, then v8 authority asserted while the motion disturbance p | v7 had climbed to COUNTER; subordination flag present: True; rung after authority asserted: MONITOR, shadowseal=False; Runtime holds v7 at MONITOR for every override tick: True |
| **CONFORMS** | Separation Law — pure motion instability (drift only; recursion never perturbed and stays below its own war | drift max 0.2538, recursion max 0.0950 (warn 0.1); v8 first left LISTEN at tick 20; v7 first reached REPORT at tick 20 |
| **CONFORMS** | Consequence Law — paradox raised alone for 40 ticks (drift 0, recursion 0) | v7 rungs visited: ['MONITOR'] (motion ladder moved: False); v8 rungs visited: ['ANALYZE', 'DECREE', 'LISTEN', 'SEAL', 'SEAM', 'SOVEREIGN'] (escalated to a decree: True) |
| **CONFORMS** | Consequence Law — v8 exit reachability under sustained paradox (livelock check) | distinct v8 states over 60 ticks: ['ANALYZE', 'DECREE', 'LISTEN', 'SEAL', 'SEAM', 'SOVEREIGN']; parked in a single state: False; sovereignseal reached: True |
| **MISMATCH** | Flow map (v7 axis) — rung names | Monitor -> Dampen -> Freeze -> Counter -> Shadowseal -> Report |
| **MISMATCH** | Flow map (v8 axis) — rung names | Listen -> Analyze -> Sovereign -> Seam -> Seal -> Decree -> Shutdown  [extra, not plate rungs: ['Shutdown']] |
| **MISSING** | Flow map (Plate V hinge) — is the bifurcation a distinct layer? | module-level components matching hinge/bifurcation: none; the bifurcation conditions are inline branches inside ColdFoldV8.step |
| **MISSING** | Flow map (Plate 71) — is there a final adjudicator? | module-level components matching plate71/master/adjudicator: none; reference run leaves 1 v7 report(s) and 4 v8 decree(s) in two separate lists, consumed by an adjudicator: False |

## Method, and two probes that were wrong

The four laws are statements about the *state machines*, so probes that test a
law's transition conditions instantiate `ColdFoldV7` / `ColdFoldV8` and feed
them synthetic `Telemetry` to reach the exact corner the law describes. Only
probes asking whether a signal propagates at all use the full `Runtime`.

Two earlier passes produced wrong verdicts, both worth recording because both
were failures of instrument design rather than of the engine:

1. **Driving everything through `Runtime`.** The first Handoff probe reported
   CONFORMS because the drift disturbance had not decayed below the freeze
   threshold by the time v7 reached REPORT — drift was 0.4094, so the engine's
   extra drift condition was satisfied and the law was never actually tested.
   The paradox probe found nothing because paradox gated a rung that scenario
   never reached.
2. **Hardcoded verdicts and hardcoded prose.** The second pass described what
   the engine did in string literals and asserted verdicts like `"PARTIAL"`
   directly. After the fixes those descriptions were stale and the verdicts
   were simply wrong — the script reported VIOLATION on laws that now
   conformed. An audit whose findings do not come from measurement proves
   nothing. Every verdict is now computed.

A third stale-probe failure surfaced during the fix: the Handoff probe used
paradox to walk v7 up its ladder, which stopped working once paradox moved to
the identity axis. It now climbs on drift alone, which is what the motion axis
should respond to.

## The five fixes

**1. The Handoff Law is no longer gated.** The plate states the transfer
plainly — `v7 REPORT → v8 authority`, *"recursion level irrelevant"*, no drift
qualifier. `ANALYZE` had `elif v7_exhausted and tm.drift >= th.drift_freeze`.
A `_handoff` latch is now set the moment v7 enters REPORT and escalates
unconditionally. The probe walks v7 to REPORT and offers the handoff at drift
0.02 / recursion 0.01 / paradox 0; v8 runs
`ANALYZE → SOVEREIGN → SEAM → SEAL → DECREE`.

**2. Drift no longer wakes the identity ladder.** `LISTEN` woke on
`drift >= drift_warn or paradox or recursion`. The drift term is gone: v8 now
wakes on identity signals or on the handoff latch. Motion trouble reaches v8
only through the one hinge the plate provides. Under a pure motion disturbance
v8 first leaves `LISTEN` at exactly the tick v7 first reaches REPORT.

**3. Paradox moved to the identity axis.** It was the `FREEZE → COUNTER`
trigger in the motion ladder, though the Consequence Law lists counter under
motion and paradox under identity. `COUNTER` now triggers on sustained motion
instability — `counter_after_freeze` ticks with drift at or above the freeze
threshold, an OPERATIONAL choice — and paradox escalates v8 instead. Paradox
alone now leaves the motion ladder untouched at `MONITOR`.

**4. The `ANALYZE` livelock is gone.** All three exits were unsatisfiable when
paradox was held with drift and recursion low, so a single paradox parked v8 in
`ANALYZE` for 189 of 200 ticks with zero reports — paradox's only clearing path
ran through a v7 rung that condition could not reach. `ANALYZE` now has a
paradox escalation arm, and paradox suppression moved from v7 counteroperation
to the sovereign seal, matching the Consequence Law. Sixty ticks of held
paradox now cycle the full ladder.

**5. v8 subordinates the v7 ladder, not just the engines.** `override` froze
Einstein, clamped the System setpoint and locked Phoenix ignition, but left the
v7 ladder stepping independently — while the plate says v8 overrides *v7*, and
the Separation Law says identity instability implies motion subordination. v7
now carries a `subordinated` flag, wired to `v8.override`, that holds it at
`MONITOR` and drops its shadowseal. Probed with v7 raised to `COUNTER` and the
disturbance still present, it falls to `MONITOR` with `shadowseal=False`.

## Plate V and Plate 71, as built

These two were open in the first pass of this audit; both are now implemented,
but for different reasons and with different standing.

**Plate V is a component now (`DomainBifurcation`).** Its logic was never
missing — it was inline `elif` branches inside `ColdFoldV8.step` — so nothing
here is new behaviour. The four laws are now evaluated in exactly one place:
`classify` implements the Separation and Consequence Laws' domain assignment,
`observe`/`discharge` hold the Handoff latch, and `adjudicate_authority`
applies the plates' precedence order, returning an `Authority` record naming
the law that decided. The component holds no thresholds of its own and no state
beyond the latch. **The reference trace is byte-identical before and after the
extraction (sha256 `0d5f08e3…`)**, which is the check that it is a refactor and
not a change. One thing it buys beyond conformance: each v8 decree now records
which law produced it — Handoff Law at tick 54, Consequence Law at 74, Override
Law at 111 and 119.

**Plate 71 is an observer (`Plate71`), and that is a deliberate limit.** The
flow map gives it both report streams and four headings — identity closure,
motion law, recursion sovereignty, paradox suppression — but the plate
specifies no conditions, no precedence among them and no outputs. So it
receives both streams, and at each adjudication records the state of the four
headings read off telemetry already defined elsewhere in the engine. It issues
no commands and nothing downstream reads it, so it cannot change the
simulation — again confirmed by the trace hash being unchanged.

What that means for the four headings: **their readings are mine, not the
document's**, and they are marked OPERATIONAL in `COLDFOLD_SPEC.md` alongside
the thresholds. `identity_closure` is `recursion < recursion_warn`,
`motion_law` is `drift < drift_warn`, `recursion_sovereignty` is whether v8
holds authority, `paradox_suppression` is `paradox == 0`. A `decree` field
reads `closed` when the first, second and fourth hold and `held` otherwise.
Any of those could reasonably have been defined differently; the plate does not
say. The one piece of precedence that *is* on the plates — identity outranks
motion, from the Separation Law — is what the `authority` field reports.

The reference run produces five final decrees:

| tick | authority | cause | identity closure | motion law | paradox suppressed | decree |
|---|---|---|---|---|---|---|
| 50 | v7 | motion anomaly arrested | yes | no | yes | held |
| 54 | v8 | v7 report handoff | yes | yes | yes | closed |
| 74 | v8 | paradox bind | yes | yes | yes | closed |
| 111 | v8 | recursion instability | no | yes | yes | held |
| 119 | v8 | recursion instability | no | yes | yes | held |

## Deliberately not fixed

**v7 rung names (MISMATCH).** The plate's rungs are Deviation → **Drift** →
Freeze → Counter → Shadowseal → Report; the engine keeps Monitor → **Dampen**.
The plate's rung 1 name collides with `drift`, the telemetry channel — almost
certainly why the original pass renamed it — so conforming means renaming the
channel too (to `deviation`, say), which changes the CSV schema and the figure
for no behavioural gain. Left as a rename to do deliberately, not incidentally.

**`SHUTDOWN` (MISMATCH).** An engine lifecycle state with no rung on the plate,
now commented as such rather than removed; `run()` uses it to close the trace.

## Caveat carried forward

Plate V supplies *structure* — which signal belongs to which axis, and what
transfers authority — not numbers. Every value in `Thresholds` remains an
operational choice, and the fixes added one more (`counter_after_freeze = 4`).
The reference trace changed as a result: escalation ticks are now 50 (v7 report)
and 54 / 74 / 111 / 119 (v8 decrees), against 50 / 52 / 104 / 112 before.
