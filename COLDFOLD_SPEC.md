# ColdFoldEngine v7.0 / v8.0 — implementation notes

Companion to `coldfold_engine.py`. The source document (*Cold Fold v7.0 — The
Shadow Governor*) supplies state **names** and escalation **laws** but no
transition conditions, no telemetry definitions, and no thresholds. It also
announces code it does not contain ("Below is the complete, runnable
ColdFoldEngine v7.0"). This file records what was taken from the document, what
had to be invented to make it run, and what the run showed.

## 1. Taken directly from the document

| Document element | Where it lives in the code |
|---|---|
| Two-rail governance: System = positive axis, Cold Fold = negative axis | `SystemEngine` vs `ColdFoldV7` |
| v7 negative-axis functions: collapse, dampening, freeze, counteroperation, shadowseal | `V7` enum + `ColdFoldV7.step` |
| v8 state ladder: LISTEN → ANALYZE → SOVEREIGN → SEAM → SEAL → REPORT → SHUTDOWN | `V8` enum + `ColdFoldV8.step` (verbatim, in order) |
| "Silence is the authority above flame and shadow" | v8 acts only after v7 is exhausted, or above the sovereign threshold |
| Sovereignseal is higher than shadowseal | `Runtime.step` seal resolution — sovereignseal supersedes |
| "Apex without shadow is unstable; shadow without apex is inert" | `PhoenixEngine.step` decays apex when unsealed; seal damping applies only while Phoenix holds △ |
| Phoenix ignition sequence ⊕ ⊗ ⊛ ⊗ △ | `PhoenixEngine.SEQUENCE` |
| "Identity forms; governance binds; shadow preserves" | v7 FREEZE halts `EinsteinEngine` updates; seals damp its recursion gain |
| Three engines, two governors, one sovereign | `Runtime` composition |

## 2. Operational definitions — my choices, not the document's

Nothing in the document defines these. Each is a decision that changes the
runtime's behaviour and should be reviewed:

| Term in the prose | Operational definition used |
|---|---|
| coherence | scalar `C ∈ [0,1]`, first-order servo toward setpoint 0.90 |
| drift | EWMA (α = 0.35) of `|C − setpoint|` |
| paradox | integer count of active contradictory constraints; discharged by counteroperation or a seal |
| recursion instability | peak-to-peak spread of the Einstein identity variable over an 8-tick window |
| apex stability | first-order approach to 1.0 at △, 0.25 elsewhere, scaled 0.55 when unsealed |
| collapse | not modelled as a state; treated as the limit of unarrested drift |
| dampening | multiplicative attenuation of the disturbance term (0.60 in DAMPEN, 0.90 in FREEZE) |
| counteroperation | one-shot injection of `0.5 × (setpoint − C)` |
| shadowseal / sovereignseal | clamp of `C` to setpoint + recursion damping (0.25 / 0.45) |
| seam | bind all three engines to one coherence reference |

Thresholds (all invented, all in `Thresholds`): drift 0.05 → DAMPEN, 0.14 →
FREEZE; paradox ≥ 1 → COUNTER; recursion 0.10 → ANALYZE, 0.28 → SOVEREIGN.

## 3. Transition tables

### Cold Fold v7.0 — shadow governor
The document lists the v7 functions but gives no ladder; this order is derived
from them as an escalation sequence.

| State | Action while in state | Exit condition → next |
|---|---|---|
| MONITOR | no intervention; seals released | drift ≥ 0.05 → DAMPEN |
| DAMPEN | disturbance × 0.40 | drift ≥ 0.14 → FREEZE; drift < 0.05 → MONITOR |
| FREEZE | System correction halted, Einstein frozen, disturbance × 0.10 | paradox ≥ 1 → COUNTER; drift < 0.05 → DAMPEN |
| COUNTER | one-shot counter-injection | unconditional → SHADOWSEAL |
| SHADOWSEAL | clamp C to setpoint; paradox discharged | unconditional → REPORT |
| REPORT | append governance artifact | unconditional → MONITOR |

### Cold Fold v8.0 — silent sovereign
Ladder verbatim from the document; conditions invented.

| State | Action while in state | Exit condition → next |
|---|---|---|
| LISTEN | passive; no override | any of drift ≥ 0.05, paradox ≥ 1, recursion ≥ 0.10 → ANALYZE |
| ANALYZE | classify the anomaly | recursion ≥ 0.28 → SOVEREIGN; v7 in SHADOWSEAL/REPORT **and** drift ≥ 0.14 → SOVEREIGN; all quiet → LISTEN |
| SOVEREIGN | override all engines incl. System; lock Phoenix ignition; clamp Einstein gain | unconditional → SEAM |
| SEAM | bind tri-engine to one reference | unconditional → SEAL |
| SEAL | apply sovereignseal | unconditional → REPORT |
| REPORT | append meta-governance artifact | unconditional → LISTEN |
| SHUTDOWN | terminal; silent authority | — |

## 4. Reference run

Scenario (`DEFAULT_SCENARIO`, 120 ticks): coherence bleed at t=20, escalated at
t=40; paradox injected at t=46; disturbance withdrawn at t=62; Einstein
recursion gain driven to 1.18 at t=78 and released at t=104.

Observed (from `coldfold_trace.csv`):

- Coherence fell to **0.638** at t=46; drift peaked at **0.233** at the same tick.
- v7 walked the full ladder once — DAMPEN (t=24), FREEZE (t=43), COUNTER (t=47),
  SHADOWSEAL (t=48), REPORT (t=49) — emitting **1** shadowseal artifact.
- v8 asserted sovereignty **3** times and emitted 3 artifacts: t=52 (cause:
  shadow governance exhausted), t=104 and t=112 (cause: recursion instability).
- Recursion instability peaked at **0.390** (t=100), above the sovereign threshold.
- Tick counts by state — v7: Monitor 94, Dampen 19, Freeze 4, Counter 1,
  Shadowseal 1, Report 1. v8: Listen 80, Analyze 28, Sovereign 3, Seam 3,
  Seal 3, Report 3.

## 5. Behaviours worth deciding on

Three properties of this implementation follow from the prose as written, not
from bugs, and each needs a design call:

1. **The sovereign fires repeatedly on one event.** Because instability is a
   windowed statistic, clamping the Einstein gain at t=104 does not clear the
   window, so v8 re-asserted at t=112 on residual history. Either the sovereign
   should hold SEAL until the window clears, or ANALYZE should read a
   forward-looking estimate rather than a trailing one.
2. **v8 oscillates between LISTEN and ANALYZE** while v7 is containing an
   anomaly (ticks 24–48). This is consistent with "monitors all governance
   channels", but a real meta-governor would need hysteresis.
3. **Seals mask the fault rather than fix it.** A seal clamps coherence to the
   setpoint while the disturbance is still present, so drift reads zero and v7
   returns to MONITOR — then re-escalates when the seal releases (visible at
   t=51). The document's "collapse-dampening" does not say whether a seal is
   meant to be a fix or a suppression; here it is a suppression.

`collapse` and the cosmogenic-expansion tier mentioned in the document are not
implemented.


---

## 6. Plate V conformance (added after P-DOMAIN-BIFURCATION)

Plate P-DOMAIN-BIFURCATION supplied the first *falsifiable* structural claims
about this architecture, and the engine failed 9 of 10 probes against them.
Five fixes were applied; `coldfold_audit.py` re-checks them and
`PLATE_V_AUDIT.md` records the reasoning. Summary of what changed in the
transition tables of section 3:

| law | before | after |
|---|---|---|
| Handoff | `ANALYZE` escalated on `v7_exhausted AND drift >= drift_freeze` | `_handoff` latch set on v7 `REPORT`, escalates unconditionally |
| Separation | `LISTEN` woke on `drift >= drift_warn` | drift term removed; v8 wakes on identity signals or the handoff latch |
| Separation / Override | `override` bound the three engines only | v7 carries `subordinated`, wired to `v8.override`, holding it at `MONITOR` |
| Consequence | paradox was the `FREEZE → COUNTER` trigger | `COUNTER` triggers on sustained motion instability; paradox escalates v8 |
| Consequence | paradox cleared by v7 `SHADOWSEAL` | paradox suppressed by the sovereign seal |

### New operational choice

| name | value | why it exists |
|---|---|---|
| `counter_after_freeze` | 4 | Plate V assigns counter to the motion axis, so its trigger must be a motion signal. The plate does not say how long freeze must fail before counteroperation, so the dwell is invented. |

### Fixed defect

A single paradox with drift and recursion low parked v8 in `ANALYZE`
permanently — 189 of 200 ticks in the shipped runtime, zero reports issued,
with the only paradox-clearing path unreachable from that state. All three exit
arms were unsatisfiable. The paradox escalation arm removes it.

### Plate V and Plate 71 (added)

`DomainBifurcation` is now the single place the four laws are evaluated, and
`Plate71` receives both ladders' outputs and issues a final decree per
adjudication. Both were verified behaviour-preserving: the reference trace is
byte-identical before and after (sha256 `0d5f08e3…`), because the hinge is a
pure extraction of logic that was already inline and Plate 71 is an observer
that nothing downstream reads.

Plate 71's four headings are OPERATIONAL. The plate names the functions but
gives no conditions, precedence or outputs, so these readings are implementer
choices in exactly the sense the thresholds are:

| heading | reading used | status |
|---|---|---|
| identity closure | `recursion < recursion_warn` | OPERATIONAL |
| motion law | `drift < drift_warn` | OPERATIONAL |
| recursion sovereignty | v8 holds authority | OPERATIONAL |
| paradox suppression | `paradox == 0` | OPERATIONAL |
| `decree` = `closed` | identity closure ∧ motion law ∧ paradox suppression | OPERATIONAL |
| `authority` = identity over motion | Separation Law | **from the plates** |

New side output: `coldfold_decrees.csv`, five decrees for the reference run.

### Still open — deliberately

The v7 rung names also still differ from the plate (Monitor/Dampen against
Deviation/Drift). The plate's rung 1 collides with the `drift` telemetry
channel, so conforming requires renaming the channel and with it the trace
schema — a deliberate change, not an incidental one.
