"""
Conformance audit of coldfold_engine.py against Plate P-DOMAIN-BIFURCATION
(Plate V): the Separation, Handoff, Override and Consequence Laws, plus the
ladder flow map (Plates I-II, III, IV, V, 71).

Every verdict here is COMPUTED from observed engine behaviour - no verdict and
no description of the engine is hardcoded, so this file stays a valid
instrument when the engine changes. Probes that concern a law's transition
conditions drive ColdFoldV7 / ColdFoldV8 directly with synthetic Telemetry,
because the laws are statements about the state machines; probes that concern
whether a signal propagates at all use the full Runtime.

Run:  python coldfold_audit.py     (read-only; changes no engine behaviour)
"""
from __future__ import annotations

import os
import sys
import csv

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.chdir(os.path.dirname(os.path.abspath(__file__)))

import coldfold_engine as ce
from coldfold_engine import (Runtime, Thresholds, Perturbation,
                             ColdFoldV7, ColdFoldV8, Telemetry, V7, V8)

TH = Thresholds()
findings = []


def record(law, probe, required, observed, verdict):
    findings.append({"law": law, "probe": probe, "plate_requires": required,
                     "engine_does": observed, "verdict": verdict})


def tel(drift=0.0, paradox=0, recursion=0.0, coherence=0.90):
    return Telemetry(coherence=coherence, drift=drift, paradox=paradox,
                     recursion=recursion)


def climb_v7_to_report(v7, max_ticks=40):
    """Walk v7 up its ladder on a MOTION signal only, and report the rungs
    visited. Uses drift alone - no paradox - so the climb tests the motion
    axis as Plate V defines it."""
    hot = tel(drift=0.20, coherence=0.70)
    seen = []
    for _ in range(max_ticks):
        v7.step(0, hot)
        seen.append(v7.state.name)
        if v7.state is V7.REPORT:
            break
    return seen


# ---------------------------------------------------------------------------
# PROBE 1 - Handoff Law: "v7 REPORT -> v8 authority (recursion irrelevant)".
# Walk v7 to REPORT on motion signal, then offer the handoff under exactly the
# telemetry the plate declares irrelevant: drift below freeze, recursion below
# warn, no paradox.
# ---------------------------------------------------------------------------
v7a, v8a = ColdFoldV7(TH), ColdFoldV8(TH)
climb = climb_v7_to_report(v7a)
reached_report = v7a.state is V7.REPORT
quiet = tel(drift=0.02, recursion=0.01, paradox=0, coherence=0.895)
v8_seen = []
for _ in range(12):
    v8a.step(0, quiet, v7a)          # v8 observes v7 while v7 sits at REPORT
    v8_seen.append(v8a.state.name)
    if v8a.sovereignseal:
        break
handoff_taken = v8a.sovereignseal or "SOVEREIGN" in v8_seen
record("Handoff Law",
       "v7 climbed to REPORT on drift alone, then v8 evaluated under quiet "
       f"telemetry (drift 0.02 < freeze {TH.drift_freeze}, recursion 0.01 "
       f"< warn {TH.recursion_warn}, paradox 0)",
       "v8 takes authority unconditionally once v7 reaches REPORT - the "
       "plate names no drift or recursion qualifier",
       f"v7 climb: {'->'.join(dict.fromkeys(climb))} "
       f"(reached REPORT: {reached_report}); v8 then: "
       f"{'->'.join(dict.fromkeys(v8_seen))}; sovereignseal="
       f"{v8a.sovereignseal}",
       "CONFORMS" if (reached_report and handoff_taken) else "VIOLATION")

# ---------------------------------------------------------------------------
# PROBE 2 - Override Law: recursion above sovereign threshold escalates
# regardless of drift. Full Runtime, no drift disturbance at all.
# ---------------------------------------------------------------------------
r2 = Runtime(perturbations=[Perturbation(10, "recursion", 1.20)])
r2.run(140)
max_drift = max(x["drift"] for x in r2.trace)
seal_ticks = [x["tick"] for x in r2.trace if x["sovereignseal"]]
record("Override Law",
       "recursion driven above the sovereign threshold with zero drift "
       "disturbance",
       "v8 overrides regardless of drift level",
       f"recursion max {max(x['recursion'] for x in r2.trace):.4f} "
       f"(threshold {TH.recursion_sovereign}); drift max {max_drift:.4f} "
       f"(warn {TH.drift_warn}); sovereignseal at ticks {seal_ticks[:4]}",
       "CONFORMS" if (seal_ticks and max_drift < TH.drift_warn) else "VIOLATION")

# PROBE 2b - does v8 subordinate the v7 LADDER, or only the three engines?
v7b = ColdFoldV7(TH)
climb_b = climb_v7_to_report(v7b, max_ticks=6)      # get v7 up off MONITOR
rung_before = v7b.state.name
has_flag = hasattr(v7b, "subordinated")
if has_flag:
    v7b.subordinated = True
    v7b.step(0, tel(drift=0.20, coherence=0.70))     # disturbance still present
rung_after, seal_after = v7b.state.name, v7b.shadowseal
# and is the flag actually wired to v8.override in the Runtime?
wired = all(x["v7_state"] == V7.MONITOR.name
            for x in r2.trace if x["override"]) and bool(
            [x for x in r2.trace if x["override"]])
subordinated_ok = has_flag and rung_after == V7.MONITOR.name and not seal_after and wired
record("Override Law",
       "v7 ladder held at a raised rung, then v8 authority asserted while "
       "the motion disturbance persists",
       "v8 overrides v7 - the shadow ladder is subordinated, not merely the "
       "three engines (Separation Law: identity instability => motion "
       "subordination)",
       f"v7 had climbed to {rung_before}; subordination flag present: "
       f"{has_flag}; rung after authority asserted: {rung_after}, shadowseal="
       f"{seal_after}; Runtime holds v7 at MONITOR for every override tick: "
       f"{wired}",
       "CONFORMS" if subordinated_ok else "PARTIAL")

# ---------------------------------------------------------------------------
# PROBE 3 - Separation Law: motion instability is not identity instability.
# Pure drift. v8 may only wake through the lawful hinge (v7 REPORT), never on
# raw drift - so compare when v8 woke against when the handoff was offered.
# ---------------------------------------------------------------------------
r3 = Runtime(perturbations=[Perturbation(10, "drift", -0.10),
                            Perturbation(60, "drift", 0.0)])
r3.run(140)
woke = [x["tick"] for x in r3.trace if x["v8_state"] != V8.LISTEN.name]
reports = [x["tick"] for x in r3.trace if x["v7_state"] == V7.REPORT.name]
max_rec3 = max(x["recursion"] for x in r3.trace)
first_wake, first_report = (woke[0] if woke else None), (reports[0] if reports else None)
# conformant iff v8 never woke, or woke only at/after the handoff was offered
sep_ok = (not woke) or (first_report is not None and first_wake >= first_report)
record("Separation Law",
       "pure motion instability (drift only; recursion never perturbed and "
       "stays below its own warn threshold)",
       "drift must not wake the identity ladder; motion trouble reaches v8 "
       "only through the v7 REPORT hinge",
       f"drift max {max(x['drift'] for x in r3.trace):.4f}, recursion max "
       f"{max_rec3:.4f} (warn {TH.recursion_warn}); v8 first left LISTEN at "
       f"tick {first_wake}; v7 first reached REPORT at tick {first_report}",
       "CONFORMS" if sep_ok else "VIOLATION")

# ---------------------------------------------------------------------------
# PROBE 4 - Consequence Law domain assignment.
#   motion   -> drift, freeze, counter, shadowseal
#   identity -> recursion rise, paradox, sovereignseal, decree
# Paradox alone must drive the IDENTITY axis and must not drive the motion one.
# ---------------------------------------------------------------------------
v7c, v8c = ColdFoldV7(TH), ColdFoldV8(TH)
par = tel(paradox=1)
v7_seen, v8_seen4 = [], []
for _ in range(40):
    v7c.step(0, par)
    v8c.step(0, par, v7c)
    v7_seen.append(v7c.state.name)
    v8_seen4.append(v8c.state.name)
v7_moved = set(v7_seen) != {V7.MONITOR.name}
v8_decreed = "DECREE" in v8_seen4 or v8c.sovereignseal
record("Consequence Law",
       "paradox raised alone for 40 ticks (drift 0, recursion 0)",
       "paradox is an IDENTITY consequence: it must escalate the v8 axis to "
       "sovereignseal/decree, and must not drive the v7 motion ladder "
       "(counter is listed as a motion consequence)",
       f"v7 rungs visited: {sorted(set(v7_seen))} (motion ladder moved: "
       f"{v7_moved}); v8 rungs visited: {sorted(set(v8_seen4))} "
       f"(escalated to a decree: {v8_decreed})",
       "CONFORMS" if (v8_decreed and not v7_moved) else "VIOLATION")

# PROBE 4b - the ANALYZE livelock: can v8 still leave under sustained paradox?
v8d = ColdFoldV8(TH)
v7d = ColdFoldV7(TH)
states = []
for _ in range(60):
    v8d.step(0, par, v7d)
    states.append(v8d.state.name)
parked = len(set(states)) == 1 and states[0] == V8.ANALYZE.name
record("Consequence Law",
       "v8 exit reachability under sustained paradox (livelock check)",
       "the identity axis must remain able to progress while paradox is held",
       f"distinct v8 states over 60 ticks: {sorted(set(states))}; "
       f"parked in a single state: {parked}; sovereignseal reached: "
       f"{v8d.sovereignseal}",
       "LIVELOCK" if parked else "CONFORMS")

# ---------------------------------------------------------------------------
# PROBE 5 - ladder rung names against the flow map.
# ---------------------------------------------------------------------------
PLATE_V7 = ["Deviation", "Drift", "Freeze", "Counter", "Shadowseal", "Report"]
PLATE_V8 = ["Listen", "Analyze", "Sovereign", "Seam", "Seal", "Decree"]
ENGINE_V7 = [s.name.title() for s in V7]
ENGINE_V8 = [s.name.title() for s in V8]
for axis, plate, engine in (("v7", PLATE_V7, ENGINE_V7), ("v8", PLATE_V8, ENGINE_V8)):
    extra = engine[len(plate):]
    diff = [f"{a}!={b}" for a, b in zip(plate, engine) if a != b]
    record(f"Flow map ({axis} axis)", "rung names",
           " -> ".join(plate),
           " -> ".join(engine) + (f"  [extra, not plate rungs: {extra}]" if extra else ""),
           "CONFORMS" if not diff and not extra else "MISMATCH")

# ---------------------------------------------------------------------------
# PROBE 6 - Plate V as an explicit hinge; Plate 71 as final adjudicator.
# ---------------------------------------------------------------------------
names = dir(ce)
hinge = [n for n in names if any(k in n.lower() for k in ("bifurcat", "hinge", "platev"))]
adjud = [n for n in names if any(k in n.lower() for k in ("plate71", "master", "adjudic"))]
record("Flow map (Plate V hinge)", "is the bifurcation a distinct layer?",
       "Plate V sits between v7 REPORT and the v8 ladder as the hinge that "
       "transfers authority",
       f"module-level components matching hinge/bifurcation: {hinge or 'none'}"
       + ("" if hinge else "; the bifurcation conditions are inline branches "
                           "inside ColdFoldV8.step"),
       "CONFORMS" if hinge else "MISSING")
rt6 = Runtime(perturbations=list(ce.DEFAULT_SCENARIO))
rt6.run(140)
# an adjudicator must exist AND actually consume both streams
p71 = getattr(rt6, "plate71", None)
decrees = getattr(p71, "decrees", []) if p71 is not None else []
got_motion = sum(d.get("motion_reports", 0) for d in decrees)
got_identity = sum(d.get("identity_decrees", 0) for d in decrees)
consumed = (bool(adjud) and bool(decrees)
            and got_motion == len(rt6.v7.reports)
            and got_identity == len(rt6.v8.reports))
headings = ["identity_closure", "motion_law", "recursion_sovereignty",
            "paradox_suppression"]
reported = [h for h in headings if decrees and h in decrees[0]]
record("Flow map (Plate 71)", "is there a final adjudicator?",
       "Plate 71 receives BOTH ladders' outputs and issues the final decree "
       "(identity closure, motion law, recursion sovereignty, paradox "
       "suppression)",
       f"components matching plate71/master/adjudicator: {adjud or 'none'}; "
       f"reference run: {len(rt6.v7.reports)} v7 report(s) and "
       f"{len(rt6.v8.reports)} v8 decree(s) -> {len(decrees)} final decree(s) "
       f"consuming {got_motion} motion + {got_identity} identity; four "
       f"headings reported: {reported}",
       "CONFORMS" if consumed and len(reported) == 4 else "MISSING")


# ---------------------------------------------------------------------------
with open("coldfold_conformance.csv", "w", newline="", encoding="utf8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(findings[0]))
    w.writeheader()
    w.writerows(findings)

tally = {}
for f in findings:
    tally[f["verdict"]] = tally.get(f["verdict"], 0) + 1
print(f"{len(findings)} probes -> " + ", ".join(f"{v} {k}" for k, v in sorted(tally.items())))
for f in findings:
    print(f"\n[{f['verdict']}] {f['law']} - {f['probe']}")
    print(f"   engine: {f['engine_does']}")
print("\nwrote coldfold_conformance.csv")
