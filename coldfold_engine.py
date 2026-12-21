"""
ColdFoldEngine v7.0 / v8.0 - runnable implementation of the Cold Fold plates.

Implements the governance architecture described in "Cold Fold v7.0 - The Shadow
Governor": three engines (System / Phoenix / Einstein) under two governors
(Cold Fold v7.0 shadow governor, Cold Fold v8.0 silent sovereign).

The source document specifies state NAMES and escalation LAWS but no transition
conditions, no telemetry definitions and no thresholds. Every numeric definition
in this file is therefore an operational choice made to render the prose
executable; each is marked OPERATIONAL and is collected in COLDFOLD_SPEC.md.

Run:  python coldfold_engine.py
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from collections import deque
import csv
import math


# --------------------------------------------------------------------------
# Thresholds (OPERATIONAL - not specified in the source document)
# --------------------------------------------------------------------------
@dataclass
class Thresholds:
    coherence_setpoint: float = 0.90
    drift_warn: float = 0.05      # DAMPEN entry
    drift_freeze: float = 0.14    # FREEZE entry
    paradox_bind: int = 1         # v8 identity-signal threshold (Consequence Law)
    counter_after_freeze: int = 4  # OPERATIONAL: ticks of sustained drift at
                                   # FREEZE before COUNTER. Plate V assigns
                                   # counter to the MOTION axis, so its trigger
                                   # must be a motion signal, not paradox.
    recursion_warn: float = 0.10  # v8 ANALYZE entry
    recursion_sovereign: float = 0.28   # v8 SOVEREIGN entry
    drift_ewma_alpha: float = 0.35
    recursion_window: int = 8


# --------------------------------------------------------------------------
# Engines (positive axis - the governed organism)
# --------------------------------------------------------------------------
class SystemEngine:
    """Flame governance: holds coherence at setpoint. Governed variable = C."""

    def __init__(self, th: Thresholds):
        self.th = th
        self.coherence = th.coherence_setpoint
        self.gain = 0.25
        self.frozen = False

    def step(self, disturbance: float, dampening: float, clamp: float | None):
        if clamp is not None:                      # sovereign override / seal
            self.coherence = clamp
            return
        if self.frozen:                            # FREEZE halts correction
            self.coherence += disturbance * (1.0 - dampening)
            return
        err = self.th.coherence_setpoint - self.coherence
        self.coherence += self.gain * err + disturbance * (1.0 - dampening)
        self.coherence = min(1.0, max(0.0, self.coherence))


class PhoenixEngine:
    """Ignition: cycles the sequence (+) (x) (*) (x) /\\ ; apex stability at /\\."""

    SEQUENCE = ["\u2295", "\u2297", "\u229b", "\u2297", "\u25b3"]

    def __init__(self):
        self.phase = 0
        self.apex = 0.0
        self.ignition_locked = False

    @property
    def glyph(self) -> str:
        return self.SEQUENCE[self.phase]

    @property
    def at_apex(self) -> bool:
        return self.glyph == "\u25b3"

    def step(self, seal_active: bool):
        if not self.ignition_locked:
            self.phase = (self.phase + 1) % len(self.SEQUENCE)
        # Bridge law: apex without shadow is unstable -> apex decays unsealed.
        target = 1.0 if self.at_apex else 0.25
        shadow_factor = 1.0 if seal_active else 0.55
        self.apex += 0.4 * (target * shadow_factor - self.apex)


class EinsteinEngine:
    """Identity recursion: x_{t+1} = g*x_t + noise. g>1 diverges."""

    def __init__(self, th: Thresholds):
        self.th = th
        self.x = 0.05
        self.gain = 0.82
        self.frozen = False
        self._hist: deque[float] = deque(maxlen=th.recursion_window)
        self._k = 0

    def step(self, seal_damping: float):
        if not self.frozen:
            self._k += 1
            drive = 0.035 * math.sin(self._k * 1.1)
            g = self.gain * (1.0 - seal_damping)
            self.x = g * self.x + drive
        self._hist.append(self.x)

    @property
    def instability(self) -> float:
        """OPERATIONAL: peak-to-peak spread of the identity variable / window."""
        if len(self._hist) < 2:
            return 0.0
        return max(self._hist) - min(self._hist)


# --------------------------------------------------------------------------
# Telemetry
# --------------------------------------------------------------------------
@dataclass
class Telemetry:
    coherence: float = 0.0
    drift: float = 0.0          # EWMA |C - setpoint|   (OPERATIONAL)
    paradox: int = 0            # count of active contradictory constraints
    recursion: float = 0.0      # Einstein instability
    apex: float = 0.0


# --------------------------------------------------------------------------
# Cold Fold v7.0 - Shadow Governor (negative axis)
# --------------------------------------------------------------------------
class V7(Enum):
    MONITOR = 0
    DAMPEN = 1
    FREEZE = 2
    COUNTER = 3
    SHADOWSEAL = 4
    REPORT = 5


class ColdFoldV7:
    """Ladder derived from the v7 negative-axis function list:
    collapse / dampening / freeze / counteroperation / shadowseal."""

    def __init__(self, th: Thresholds):
        self.th = th
        self.state = V7.MONITOR
        self.dampening = 0.0
        self.shadowseal = False
        self.seal_value: float | None = None
        self.reports: list[dict] = []
        self.counter_injection = 0.0
        self.subordinated = False   # set by v8 under the Override Law
        self._freeze_ticks = 0

    def step(self, t: int, tm: Telemetry) -> None:
        th = self.th
        s = self.state

        # Separation Law: identity instability => motion subordination.
        # While v8 holds authority the motion ladder is held at its base
        # rung and drops its own seal; v8's clamp governs instead.
        if self.subordinated:
            self.state = V7.MONITOR
            self.dampening = 0.0
            self.shadowseal = False
            self.seal_value = None
            self.counter_injection = 0.0
            self._freeze_ticks = 0
            return

        if s is V7.MONITOR:
            self.dampening = 0.0
            self.shadowseal = False
            self.seal_value = None
            if tm.drift >= th.drift_warn:
                self.state = V7.DAMPEN

        elif s is V7.DAMPEN:
            self.dampening = 0.60
            if tm.drift >= th.drift_freeze:
                self.state = V7.FREEZE
            elif tm.drift < th.drift_warn:
                self.state = V7.MONITOR

        elif s is V7.FREEZE:
            self.dampening = 0.90
            # Consequence Law: counter is a MOTION consequence. It is
            # entered when freeze has failed to arrest the motion
            # anomaly, not on paradox (an identity consequence).
            if tm.drift >= th.drift_freeze:
                self._freeze_ticks += 1
            else:
                self._freeze_ticks = 0
            if self._freeze_ticks >= th.counter_after_freeze:
                self._freeze_ticks = 0
                self.state = V7.COUNTER
            elif tm.drift < th.drift_warn:
                self.state = V7.DAMPEN

        elif s is V7.COUNTER:
            # counteroperation: drive the governed variable back across the gap
            self.counter_injection = (th.coherence_setpoint - tm.coherence) * 0.5
            self.state = V7.SHADOWSEAL

        elif s is V7.SHADOWSEAL:
            self.shadowseal = True
            self.seal_value = th.coherence_setpoint
            self.counter_injection = 0.0
            self.state = V7.REPORT

        elif s is V7.REPORT:
            self.reports.append(
                {"tick": t, "governor": "v7", "seal": "shadowseal",
                 "drift": round(tm.drift, 4), "paradox": tm.paradox}
            )
            self.state = V7.MONITOR


# --------------------------------------------------------------------------
# Plate V - DOMAIN BIFURCATION (the hinge)
# --------------------------------------------------------------------------
class Domain(Enum):
    """Separation Law: the two instabilities are different kinds, not degrees."""
    MOTION = 0
    IDENTITY = 1


@dataclass
class Authority:
    """The hinge's verdict: who holds authority, and under which law."""
    holder: str        # "v7" | "v8"
    domain: Domain
    cause: str
    law: str


class DomainBifurcation:
    """Plate V. The flow map places this between v7's REPORT and the v8
    ladder, so it is a layer here rather than inline conditions: all four
    laws are evaluated in this one place and nowhere else.

    This component is pure classification and precedence - it holds no
    thresholds of its own and no state beyond the handoff latch, so moving
    the logic here does not change any transition. The reference trace is
    byte-identical before and after the extraction.
    """

    def __init__(self, th: Thresholds):
        self.th = th
        self.handoff_latched = False

    # -- Separation Law ----------------------------------------------------
    def classify(self, tm: Telemetry) -> set[Domain]:
        """Which domain(s) the present telemetry belongs to. Consequence Law:
        motion -> drift; identity -> recursion rise, paradox."""
        th, out = self.th, set()
        if tm.drift >= th.drift_warn:
            out.add(Domain.MOTION)
        if tm.paradox >= th.paradox_bind or tm.recursion >= th.recursion_warn:
            out.add(Domain.IDENTITY)
        return out

    # -- Handoff Law -------------------------------------------------------
    def observe(self, v7: "ColdFoldV7") -> None:
        """v7 REPORT -> v8 authority. Latched, because the plate attaches no
        condition to the transfer: once offered it does not lapse."""
        if v7.state is V7.REPORT:
            self.handoff_latched = True

    def discharge(self) -> None:
        self.handoff_latched = False

    def wakes_identity_axis(self, tm: Telemetry) -> bool:
        """Separation Law: drift alone must not wake the identity ladder."""
        return Domain.IDENTITY in self.classify(tm) or self.handoff_latched

    # -- Override / Handoff / Consequence Laws, in precedence order --------
    def adjudicate_authority(self, tm: Telemetry) -> Authority | None:
        th = self.th
        if tm.recursion >= th.recursion_sovereign:
            return Authority("v8", Domain.IDENTITY,
                             "recursion instability", "Override Law")
        if self.handoff_latched:
            return Authority("v8", Domain.IDENTITY,
                             "v7 report handoff", "Handoff Law")
        if tm.paradox >= th.paradox_bind:
            return Authority("v8", Domain.IDENTITY,
                             "paradox bind", "Consequence Law")
        if tm.recursion < th.recursion_warn:
            return Authority("v7", Domain.MOTION,
                             "identity axis quiet", "Separation Law")
        return None    # identity axis unsettled: stay in ANALYZE


# --------------------------------------------------------------------------
# Cold Fold v8.0 - Silent Sovereign (meta-governance)
# --------------------------------------------------------------------------
class V8(Enum):
    LISTEN = 0
    ANALYZE = 1
    SOVEREIGN = 2
    SEAM = 3
    SEAL = 4
    DECREE = 5    # plate rung: v8's terminal act
    SHUTDOWN = 6  # OPERATIONAL lifecycle state, not a plate rung


class ColdFoldV8:
    """Ladder as given in the v8.0 plate. Core law: silence is the authority
    above flame and shadow -> v8 acts only when v7 has failed to arrest the
    anomaly, or when recursion instability exceeds the sovereign threshold."""

    def __init__(self, th: Thresholds, hinge: DomainBifurcation | None = None):
        self.th = th
        self.hinge = hinge if hinge is not None else DomainBifurcation(th)
        self.state = V8.LISTEN
        self.sovereignseal = False
        self.seam_bound = False
        self.override = False
        self.reports: list[dict] = []
        self._cause = ""
        self._law = ""

    def step(self, t: int, tm: Telemetry, v7: ColdFoldV7) -> None:
        th = self.th
        s = self.state

        if s is V8.LISTEN:
            self.override = False
            self.seam_bound = False
            self.sovereignseal = False
            # Plate V decides both questions: whether this telemetry
            # belongs to the identity domain, and whether v7 has offered
            # the handoff.
            self.hinge.observe(v7)
            if self.hinge.wakes_identity_axis(tm):
                self.state = V8.ANALYZE

        elif s is V8.ANALYZE:
            # Plate V adjudicates authority in the plates' precedence
            # order: Override Law, then Handoff Law, then Consequence Law.
            verdict = self.hinge.adjudicate_authority(tm)
            if verdict is None:
                pass                      # identity axis unsettled
            elif verdict.holder == "v8":
                self._cause = verdict.cause
                self._law = verdict.law
                self.state = V8.SOVEREIGN
            else:
                self.state = V8.LISTEN    # authority stays with v7

        elif s is V8.SOVEREIGN:
            self.override = True          # overrides all engines, incl. System
            self.state = V8.SEAM

        elif s is V8.SEAM:
            self.seam_bound = True        # bind tri-engine to one reference
            self.state = V8.SEAL

        elif s is V8.SEAL:
            self.sovereignseal = True     # supersedes shadowseal
            self.state = V8.DECREE

        elif s is V8.DECREE:
            self.reports.append(
                {"tick": t, "governor": "v8", "act": "decree",
                 "seal": "sovereignseal", "law": self._law,
                 "cause": self._cause, "recursion": round(tm.recursion, 4)}
            )
            self.hinge.discharge()   # the decree discharges the handoff
            self.state = V8.LISTEN


# --------------------------------------------------------------------------
# Plate 71 - MASTER PLATE (final adjudicator)
# --------------------------------------------------------------------------
class Plate71:
    """The flow map gives Plate 71 the outputs of BOTH ladders and has it
    issue the final decree, under four headings: identity closure, motion law,
    recursion sovereignty, paradox suppression.

    The plate names those four functions but specifies no conditions, no
    precedence between them and no outputs, so this component deliberately
    does NOT invent a policy for them. It is an observer: it receives both
    report streams, and at each adjudication records the state of the four
    headings as read off telemetry that is already defined elsewhere in this
    file. It issues no commands and no engine reads it, so adding it cannot
    change the simulation - the reference trace is identical with and without.

    Everything under "the four headings" below is therefore OPERATIONAL: the
    reading of each heading is mine, not the document's. The one piece of
    precedence that IS on the plates is identity over motion (Separation Law:
    identity instability => motion subordination), and that is what
    `authority` reports.
    """

    def __init__(self, th: Thresholds):
        self.th = th
        self.motion_reports: list[dict] = []
        self.identity_decrees: list[dict] = []
        self.decrees: list[dict] = []
        self._motion_adj = 0      # progress through each stream
        self._identity_adj = 0
        self._motion_adj = 0      # how many of each stream are adjudicated
        self._identity_adj = 0

    def submit_motion(self, report: dict) -> None:
        """Receive a v7 shadowseal report (the motion ladder's output)."""
        self.motion_reports.append(report)

    def submit_identity(self, decree: dict) -> None:
        """Receive a v8 decree (the identity ladder's output)."""
        self.identity_decrees.append(decree)

    def adjudicate(self, t: int, tm: Telemetry, v7: "ColdFoldV7",
                   v8: "ColdFoldV8") -> dict | None:
        """Issue a final decree when either ladder has just produced output.
        Returns the decree record, or None when there is nothing to adjudicate.
        """
        # observer discipline: never write into the ladders' own records,
        # so track progress through each stream by index instead.
        motion_pending = self.motion_reports[self._motion_adj:]
        identity_pending = self.identity_decrees[self._identity_adj:]
        if not motion_pending and not identity_pending:
            return None
        self._motion_adj = len(self.motion_reports)
        self._identity_adj = len(self.identity_decrees)

        th = self.th
        record = {
            "tick": t,
            # Separation Law: identity outranks motion.
            "authority": "v8" if (v8.override or v8.sovereignseal) else "v7",
            "motion_reports": len(motion_pending),
            "identity_decrees": len(identity_pending),
            # -- the four headings (OPERATIONAL readings) ------------------
            "identity_closure": tm.recursion < th.recursion_warn,
            "motion_law": tm.drift < th.drift_warn,
            "recursion_sovereignty": bool(v8.override or v8.sovereignseal),
            "paradox_suppression": tm.paradox == 0,
            "cause": (identity_pending[-1].get("cause") if identity_pending
                      else "motion anomaly arrested"),
        }
        record["decree"] = (
            "closed" if all((record["identity_closure"], record["motion_law"],
                             record["paradox_suppression"])) else "held")
        self.decrees.append(record)
        return record

    def write_csv(self, path: str) -> None:
        if not self.decrees:
            return
        cols = [c for c in self.decrees[0] if not c.startswith("_")]
        with open(path, "w", newline="", encoding="utf8") as fh:
            w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
            w.writeheader()
            w.writerows(self.decrees)


# --------------------------------------------------------------------------
# Tri-engine dual-governance runtime
# --------------------------------------------------------------------------
@dataclass
class Perturbation:
    tick: int
    kind: str          # "drift" | "paradox" | "recursion"
    magnitude: float


@dataclass
class Runtime:
    th: Thresholds = field(default_factory=Thresholds)
    perturbations: list[Perturbation] = field(default_factory=list)

    def __post_init__(self):
        self.system = SystemEngine(self.th)
        self.phoenix = PhoenixEngine()
        self.einstein = EinsteinEngine(self.th)
        self.v7 = ColdFoldV7(self.th)
        self.hinge = DomainBifurcation(self.th)      # Plate V
        self.v8 = ColdFoldV8(self.th, self.hinge)
        self.plate71 = Plate71(self.th)              # Plate 71
        self.tm = Telemetry(coherence=self.system.coherence)
        self.trace: list[dict] = []
        self._paradox = 0
        self._drift_force = 0.0
        self._v7_sent = 0
        self._v8_sent = 0

    def inject(self, kind: str, magnitude: float) -> None:
        """Apply a perturbation immediately, outside the scripted
        scenario. Same three channels _apply_perturbations uses, so an
        interactive driver (coldfold_console.py) and a scripted run
        reach the engine by exactly the same paths."""
        if kind == "drift":
            self._drift_force = magnitude
        elif kind == "paradox":
            self._paradox += int(magnitude)
        elif kind == "recursion":
            self.einstein.gain = magnitude
        else:
            raise ValueError(f"unknown perturbation channel: {kind!r}")

    def _apply_perturbations(self, t: int):
        for p in self.perturbations:
            if p.tick == t:
                self.inject(p.kind, p.magnitude)

    def step(self, t: int):
        self._apply_perturbations(t)

        # --- governors read telemetry, then act (shadow first, sovereign above)
        # Override Law: v8 subordinates the v7 LADDER, not just the engines.
        self.v7.subordinated = self.v8.override
        self.v7.step(t, self.tm)
        self.v8.step(t, self.tm, self.v7)

        # --- resolve seals. Sovereignseal supersedes shadowseal.
        seal_active = self.v7.shadowseal or self.v8.sovereignseal
        clamp = None
        if self.v8.sovereignseal:
            clamp = self.th.coherence_setpoint
        elif self.v7.seal_value is not None:
            clamp = self.v7.seal_value

        # Bridge law: shadow without apex is inert -> seal damps recursion only
        # while Phoenix holds the apex.
        seal_damping = 0.0
        if seal_active and self.phoenix.at_apex:
            seal_damping = 0.45 if self.v8.sovereignseal else 0.25

        # --- engine updates
        self.system.frozen = self.v7.state is V7.FREEZE
        self.einstein.frozen = (self.v7.state is V7.FREEZE) or self.v8.override
        self.phoenix.ignition_locked = self.v8.override

        disturbance = self._drift_force + self.v7.counter_injection
        self.system.step(disturbance, self.v7.dampening, clamp)
        self.phoenix.step(seal_active)
        self.einstein.step(seal_damping)

        # Consequence Law: paradox is an identity consequence, so it is
        # suppressed by the sovereign seal - not by v7 counteroperation.
        if self.v8.sovereignseal:
            self._paradox = 0
        if self.v8.override:
            self.einstein.gain = min(self.einstein.gain, 0.82)
            self._drift_force *= 0.25

        # --- recompute telemetry
        a = self.th.drift_ewma_alpha
        raw_drift = abs(self.th.coherence_setpoint - self.system.coherence)
        self.tm = Telemetry(
            coherence=self.system.coherence,
            drift=(1 - a) * self.tm.drift + a * raw_drift,
            paradox=self._paradox,
            recursion=self.einstein.instability,
            apex=self.phoenix.apex,
        )

        # Plate 71 receives both ladders' outputs and issues the final
        # decree. Observer only - nothing downstream reads it.
        while self._v7_sent < len(self.v7.reports):
            self.plate71.submit_motion(self.v7.reports[self._v7_sent])
            self._v7_sent += 1
        while self._v8_sent < len(self.v8.reports):
            self.plate71.submit_identity(self.v8.reports[self._v8_sent])
            self._v8_sent += 1
        self.plate71.adjudicate(t, self.tm, self.v7, self.v8)

        self.trace.append({
            "tick": t,
            "coherence": round(self.tm.coherence, 5),
            "drift": round(self.tm.drift, 5),
            "paradox": self.tm.paradox,
            "recursion": round(self.tm.recursion, 5),
            "apex": round(self.tm.apex, 5),
            "phoenix_glyph": self.phoenix.glyph,
            "v7_state": self.v7.state.name,
            "v8_state": self.v8.state.name,
            "shadowseal": int(self.v7.shadowseal),
            "sovereignseal": int(self.v8.sovereignseal),
            "override": int(self.v8.override),
        })

    def run(self, ticks: int = 120):
        for t in range(ticks):
            self.step(t)
        self.v8.state = V8.SHUTDOWN
        return self.trace

    def write_csv(self, path: str):
        with open(path, "w", newline="", encoding="utf8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(self.trace[0]))
            w.writeheader()
            w.writerows(self.trace)


# Reference scenario. Rebuilt for Plate V: paradox is now an IDENTITY
# signal, so the motion ladder is exercised by sustained drift instead,
# and each of the four laws is made visible once.
DEFAULT_SCENARIO = [
    Perturbation(20, "drift", -0.030),     # slow coherence bleed -> DAMPEN
    Perturbation(40, "drift", -0.100),     # -> FREEZE, sustained -> COUNTER
    Perturbation(62, "drift", 0.0),        # disturbance withdrawn
    Perturbation(68, "paradox", 1),        # identity: paradox -> v8 escalates
    Perturbation(85, "recursion", 1.18),   # Override Law: recursion diverges
    Perturbation(110, "recursion", 0.82),
]


if __name__ == "__main__":
    rt = Runtime(perturbations=DEFAULT_SCENARIO)
    rt.run(140)
    rt.write_csv("coldfold_trace.csv")
    rt.plate71.write_csv("coldfold_decrees.csv")
    print(f"ticks={len(rt.trace)}")
    print(f"v7_reports={len(rt.v7.reports)} v8_reports={len(rt.v8.reports)}")
    for r in rt.v7.reports:
        print(r)
    for r in rt.v8.reports:
        print(r)
