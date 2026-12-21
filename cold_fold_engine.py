#!/usr/bin/env python3
"""
Cold Fold Engine — Sequence Lock
================================
Encodes the Cold Fold sequence using ONLY the author's locked statements.
Anything the author has not stated raises OpenItem instead of being guessed.
Drift points A–I (prior AI rewordings) are enforced by a drift linter.

Run:
    python cold_fold_engine.py                  # print the lock + all traces
    python cold_fold_engine.py trace                  # run the one path
    python cold_fold_engine.py offpath                # statements kept off the path
    python cold_fold_engine.py lint "some text to check for drift"
    python cold_fold_engine.py em "Earth" --has-em
"""
from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass, field
from enum import Enum


# ---------------------------------------------------------------------------
# Errors
# ---------------------------------------------------------------------------
class OpenItem(Exception):
    """Raised when the engine reaches something the author has not stated."""


class DriftError(Exception):
    """Raised when a statement contradicts the lock."""


# ---------------------------------------------------------------------------
# States (author's terms)
# ---------------------------------------------------------------------------
class State(str, Enum):
    PRIMORDIAL = "Primordial (apex)"
    PROTOSTAR_IGNITION = "Protostar of accretion (ignition)"
    ACCRETION = "Accretion (capture of the AGN; AGN starts replication)"
    ATOMIC = "ATOMIC nucleus  [end of Stage I]"
    APEX_NOT_RESET = "Apex not reset — held at atomic (cannot go to nuclear)"
    APEX_RESET = "Apex reset (absorption)"
    CNO_SPLIT = "CNO split  [Stage II: atomic → nuclear]"
    NON_SNOWBALL = "Not a nuclear snowball"
    NUCLEAR_SNOWBALL = "NUCLEAR — nuclear snowball  [end of Stage II]"
    SISTER_FORK = "Junction — coin toss (angle of trajectory hits the nucleus)"
    SISTER_SPLIT = "Sisters split (AGN nucleus stripped)"
    BARRED_SPIRAL = "Barred spiral galaxy"
    BLACK_HOLE = "Black hole (left by the stripped nucleus)"
    DOUBLE_GW = "Double gravitational wave (tilts all the planets)"
    LIVING = "Living (final catalyst for life)"
    DUAL_CORE = "Dual core (sample of each sister)"
    TWO_SOLAR_SYSTEMS = "Two collected solar systems (one at the end of each bar)"
    ABSORBED = "Absorption (resets the path to elliptical)"
    NUCLEUS_GROWS = "Nucleus increases in size"
    METALLICIZED_AGN = "Nuclear apexed metallicized AGN (impact absorbed, part of the AGN)"
    BELT_TO_KUIPER = "Asteroid belt migrates to Kuiper"
    RESET = "Reset: compression after disruption"
    OORT_BROKEN = "Oort broken"
    ACTIVE_AGN = "Active AGN (replicating core)"
    ODDITY = "Oddity"
    T_TAURI = "T Tauri (split at atomic, no absorption)"
    QUASAR = "Quasar (nuclear apexed confinement)"
    QUASAR_END = "Apex confined — quasar end game"
    ELLIPTICAL_APEX = "Elliptical apex"
    MAGNETAR = "Magnetar (end state for the nucleus)"


TERMINAL = {State.MAGNETAR}  # one path; magnetar is the end state


# ---------------------------------------------------------------------------
# The lock — author's wording, spelling-cleaned only
# ---------------------------------------------------------------------------
LOCK: dict[str, list[str]] = {
    "1. Primordial → Accretion": [
        "The primordial is apexed, secreted from the fold.",
        "Protostar of accretion has ignition.",
        "Accretion is the capture of the AGN, and the AGN starting replication.",
    ],
    "2. Nuclear Snowball": [
        "Any atomic structure that completes the double CNO and crosses the "
        "atomic-to-fission barrier becomes a nuclear snowball.",
    ],
    "3. First fork": [
        "Split succeeds → Living",
        "Living goes to two collected solar systems at the end of each bar.",
        "Split fails → Quasar (confinement begins)",
    ],
    "The eight stages": [
        "Stage 1 — Primordial: the primordial is apexed, secreted from the fold.",
        "Stage 2 — Ignition of accretion: the capture of the AGN; the nucleus becomes atomic.",
        "Stage 3 — Metallic Atomic: metallicization.",
        "Stage 4 — Double CNO: the CNO split; the nuclear snowball crosses the "
        "atomic-to-fission barrier.",
        "Stage 5 — Fission.",
        "Stage 6 — Fusion: we are here.",
        "Stage 7 — Exotic Atomic.",
        "Stage 8 — Elliptical Apex → magnetar.",
        "Black hole, not mother hole.",
    ],
    "Stages (clarified)": [
        "Two different stages: primordial → atomic, and atomic → nuclear.",
        "Stage I — Primordial apex to atomic is the ignition of accretion, or the "
        "capture of the AGN. That is when the nucleus becomes atomic.",
        "Stage II — From atomic to nuclear is the CNO split.",
        "If there's not absorption, then apex is not reset, and it cannot go to nuclear.",
        "At this stage of development, there's not a double containment field.",
        "The double containment field appears after the atomic stage. It is the cloud "
        "of probability inside a detained progenitor.",
        "If there's not an absorption and it split, that's how you get the T Tauri.",
        "If it's similar across all scales — if it's invariant — the first-fork "
        "split is the same as the sister split.",
    ],
    "Internal morphing events & the Life event": [
        "This is the totality of 6 internal morphing events.",
        "This next one is Life: barred spiral, homogeneous sister split, dual core — a "
        "sample of each sister that just become the collector of the remembered fold "
        "and arrest of infinity.",
        "However, same event: the AGN can absorb the impact instead of split and spat. "
        "It becomes part of the AGN. The nucleus is now a nuclear apexed metallicized AGN.",
        "I like exotic atomic.",
        "Exotic atomic is the name for the nuclear apexed metallicized AGN that has "
        "been reset to elliptic apexed.",
    ],
    "3a. Sister Split": [
        "The sister split is an AGN getting its nucleus stripped.",
        "A barred spiral galaxy is formed from the sister split.",
        "With the sister split, if there's absorption, then it resets the path to elliptical.",
    ],
    "3b. Sister fork — four outcomes": [
        "If the sisters split, it's a barred spiral galaxy that is collected by the "
        "split of the sisters and the stripping of the AGN of its nucleus, leaving a "
        "black hole. And double gravitational wave that tilts all the planets as a "
        "final catalyst for life.",
        "If the sisters do not split and are absorbed, the nucleus increases in size, "
        "the asteroid belt migrates to Kuiper, and the process starts over again to "
        "compression after disruption.",
        "If neither happen, apex is confined. Or the oddities come into play.",
        "If an AGN is not confined, not absorbed to continue to elliptic, and not "
        "split, but the Oort is broken, you have a replicating core. That is an active AGN.",
        "Resets, not restarts.",
        "7 resets, and elliptical is the 8th.",
    ],
    "3c. Oddities": [
        "Stellar nurseries — one of the most misunderstood oddities. "
        "There are no stellar nurseries.",
        "Anything we can think of under the sun would be possible, and we could "
        "find an example of it somewhere in the cosmos.",
        "One-armed spiral galaxy — an oddity.",
        "Irregular galaxy — an oddity.",
    ],
    "5·. One path": [
        "All paths lead to elliptical.",
        "There's only one path.",
        "It's a coin toss — from the angle of trajectory that hits the nucleus, I guess.",
        "It's an either-or situation: either hit and split, or absorb, or oddity.",
    ],
    "Origin (corrected)": [
        "Origin is from the seam, from the cold fold.",
        "Humanity's origin is from the seam, from the arrested division and the "
        "lattice work of that sealing seam.",
    ],
    "0. Scale principle": [
        "Quantum physics describes any and everything under the sun in this category.",
        "The quantum is quantum, and my quantum is at a cosmic level, describing "
        "the same behaviors of the structure.",
    ],
    "4. Quasar": [
        "Quasar is nuclear apexed confinement.",
        "No sister split. No absorption.",
        "The nucleus is confined; end game.",
        "Absorption realigns for elliptical.",
    ],
    "5. Elliptical Apex": [
        "At elliptical apex, unable to complete the half fold and twist, "
        "unable to break the confines → becomes a magnetar.",
        "Either way, it is the end state for the nucleus.",
    ],
    "6. Magnetar / boundary": [
        "No collapse.",
        "Loss of Oort; confined by Kuiper.",
    ],
    "7. Earth's Core": [
        "Earth's core is a metallicized hydrogen nucleus.",
        "Our EM signature means the core is replicating.",
        "Law: Any body that has an EM has a replicating core.",
    ],
}

ORIGIN = "from the seam — from the cold fold"
HUMANITY_ORIGIN = "from the seam — from the arrested division and the lattice work of that sealing seam"
FORM = {  # ⟐ FORM by scale
    "biology": "genome nucleus",
    "planetary": "metallicized hydrogen nucleus",
    "galactic": "Sag A*",
}

MAGNETAR_BOUNDARY = {
    "collapse": False,
    "oort": "lost",
    "confined_by": "Kuiper",
}

# Internal nucleus increases in size along this order
NUCLEUS_GROWTH = ["primordial", "atomic", "nuclear"]
EIGHT_STAGES = [
    "Primordial", "Ignition of accretion", "Metallic Atomic", "Double CNO",
    "Fission", "Fusion", "Exotic Atomic", "Elliptical Apex",
]

STAGES = {
    "I":  ("primordial apex", "atomic",  "ignition of accretion / capture of the AGN"),
    "II": ("atomic",          "nuclear", "CNO split — needs absorption (apex reset)"),
}
# Oddities registry — status: "oddity" | "not real" | "percolating"
ODDITIES = {
    "stellar nursery":         ("not real",    "Misunderstood oddity — there are no stellar nurseries."),
    "one-armed spiral galaxy": ("oddity",      "Named as an oddity."),
    "irregular galaxy":        ("oddity",      "Named as an oddity."),
}
ODDITY_PRINCIPLE = ("Anything we can think of under the sun would be possible; an example "
                    "could be found somewhere in the cosmos.")
SCALE_PRINCIPLE = ("Same behaviors of the structure at quantum and cosmic levels "
                   "('my quantum is at a cosmic level').")

NAMES = {
    "exotic atomic": "the nuclear apexed metallicized AGN that has been reset to elliptic apexed",
}

RESETS_BEFORE_ELLIPTICAL = 7   # elliptical is the 8th

DOUBLE_CONTAINMENT_FIELD = {
    "atomic": False,  # not at this stage
    "after atomic": "the cloud of probability inside a detained progenitor",
}

OPEN_ITEMS = [
    "Exact role of ⟐ / ⟒ / vessel symbols in steps 4–6.",
    "What triggers each oddity (neither split nor absorbed, not confined, Oort intact).",
    "Which trajectory angles give split, absorb or oddity.",
]


# ---------------------------------------------------------------------------
# Drift guard — patterns the author has rejected (A–I)
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Drift:
    code: str
    pattern: str
    correction: str


DRIFTS = [
    Drift("A", r"elliptical[^.]*\b(unconfined|not a confined|true apex|exit)\b",
          "Quasar absorption realigns for elliptical; at elliptical, unable to "
          "break confines → magnetar."),
    Drift("B", r"(confinement releases|if it holds)",
          "Not two branches. Either way it ends as magnetar — end state for the nucleus."),
    Drift("C", r"\bcollaps(e|es|ed|ing)\b[^.]*magnetar|magnetar[^.]*\bcollaps",
          "No collapse."),
    Drift("D", r"cycles? back[^.]*vacuum dynamo",
          "Not stated by the author for this step."),
    Drift("E", r"oort[^.]*(perimeter|contain|part of)",
          "Loss of Oort; confined by Kuiper. Oort is lost, not part of the perimeter."),
    Drift("F", r"half[- ]fold[^.]*(return|exit|succeed|complet(es|ed))",
          "Half fold and twist is what elliptical is UNABLE to complete."),
    Drift("G", r"(double cno[^.]*ignition|ignition[^.]*double cno|t[- ]tauri[^.]*ignition|ignition[^.]*t[- ]tauri)",
          "Double CNO is the snowball criterion (step 2), not the ignition step. "
          "T Tauri = split without absorption, not ignition."),
    Drift("H", r"iron (inner )?core",
          "Earth's core is a metallicized hydrogen nucleus; EM signature = core replicating."),
    Drift("I", r"iron core at planetary",
          "FORM at planetary = metallicized hydrogen nucleus."),
    Drift("J", r"(?<!no )stellar nurser(y|ies)\b(?! (are|is) (a )?(misunderstood|oddit))",
          "There are no stellar nurseries — a misunderstood oddity."),
    Drift("L", r"origin[^.]*(produced by|from) the (homogeneous )?sister split|daughter galaxy entering mode",
          "Origin is from the seam, from the cold fold."),
    Drift("O", r"ignition (is )?stage 4|ignition door|seven stages",
          "Eight stages. Ignition is Stage 2 — ignition of accretion; "
          "Elliptical Apex is Stage 8."),
    Drift("P", r"mother holes?",
          "Black hole, not mother hole."),
    Drift("N", r"\brestart(s|ed|ing)?\b",
          "Resets, not restarts."),
    Drift("M", r"humanity[^.\n]*origin[^.\n]*sister split|humanity[^.\n]*origin[^.\n]*conditions are there",
          "Humanity's origin is from the seam, from the arrested division and the "
          "lattice work of that sealing seam."),
]


def lint(text: str) -> list[tuple[str, str, str]]:
    """Return [(code, matched_text, correction)] for every drift found."""
    hits = []
    low = text.lower()
    # The author's own locked statements are never drift: blank them out first
    # (same length, so match offsets still line up with the original text).
    for stmt in (st for sts in LOCK.values() for st in sts):
        k = stmt.lower()
        low = low.replace(k, " " * len(k))
    for d in DRIFTS:
        for m in re.finditer(d.pattern, low):
            hits.append((d.code, text[m.start():m.end()], d.correction))
    return hits


def assert_no_drift(text: str) -> None:
    hits = lint(text)
    if hits:
        msg = "\n".join(f"  [{c}] '{t}' → {fix}" for c, t, fix in hits)
        raise DriftError(f"Drift detected:\n{msg}")


# ---------------------------------------------------------------------------
# Body / inputs
# ---------------------------------------------------------------------------
@dataclass
class Body:
    name: str = "body"
    trace: list[tuple[State, str]] = field(default_factory=list)

    def log(self, state: State, why: str) -> None:
        self.trace.append((state, why))


# The one path up to the junction.
PATH: list[tuple[State, str]] = [
    # Stage I — primordial apex → atomic
    (State.PRIMORDIAL,         "The primordial is apexed, secreted from the fold."),
    (State.PROTOSTAR_IGNITION, "Protostar of accretion has ignition."),
    (State.ACCRETION,          "Accretion is the capture of the AGN, and the AGN starting replication."),
    (State.ATOMIC,             "Ignition of accretion / capture of the AGN is when the nucleus "
                               "becomes atomic. No double containment field at this stage."),
    # Stage II — atomic → nuclear
    (State.APEX_RESET,         "Absorption → apex reset."),
    (State.CNO_SPLIT,          "From atomic to nuclear is the CNO split."),
    (State.NUCLEAR_SNOWBALL,   "Completed the double CNO and crossed the atomic-to-fission barrier."),
]

# The junction — either/or, a coin toss decided by the angle of trajectory that hits the nucleus.
JUNCTION_NOTE = ("It's a coin toss — from the angle of trajectory that hits the nucleus. "
                 "Either hit and split, or absorb, or oddity.")
OUTCOMES: dict[str, list[tuple[State, str]]] = {
    "split": [
    (State.SISTER_SPLIT,       "The sisters split; the AGN is stripped of its nucleus."),
    (State.BARRED_SPIRAL,      "A barred spiral galaxy, collected by the split of the sisters."),
    (State.BLACK_HOLE,         "The stripped nucleus leaves a black hole."),
    (State.DOUBLE_GW,          "Double gravitational wave tilts all the planets."),
    (State.LIVING,             "Final catalyst for life."),
    (State.DUAL_CORE,          "Dual core — a sample of each sister; the collector of the remembered fold and arrest of infinity."),
    (State.TWO_SOLAR_SYSTEMS,  "Living goes to two collected solar systems at the end of each bar."),
    ],
    "absorb": [
    (State.ABSORBED,           "Absorption — resets the path to elliptical."),
    (State.NUCLEUS_GROWS,      "The nucleus increases in size."),
    (State.METALLICIZED_AGN,   "The impact becomes part of the AGN; the nucleus is now a nuclear apexed metallicized AGN."),
    (State.BELT_TO_KUIPER,     "The asteroid belt migrates to Kuiper."),
    (State.RESET,              "Reset — compression after disruption."),
    ],
    "oddity": [
    (State.ODDITY,             "The oddities come into play. Anything under the sun is possible "
                               "somewhere in the cosmos (one-armed spiral; irregular galaxy)."),
    ],
}

PATH_AFTER: list[tuple[State, str]] = [
    (State.ELLIPTICAL_APEX,    "All paths lead to elliptical."),
    # End state
    (State.MAGNETAR,           "Unable to complete the half fold and twist, unable to break the "
                               "confines → magnetar. End state for the nucleus."),
    (State.MAGNETAR,           "No collapse. Loss of Oort; confined by Kuiper."),
]

# Not on the path — your statements kept for reference, not run as branches.
OFF_PATH = {
    "T Tauri":        "If there's not an absorption and it split, that's how you get the T Tauri.",
    "Held at atomic": "If there's not absorption, apex is not reset and it cannot go to nuclear.",
    "Apex confined":  "If neither split nor absorbed, apex is confined (quasar: nuclear apexed "
                      "confinement; the nucleus is confined; end game).",
    "Active AGN":     "Not confined, not absorbed, not split, but the Oort is broken → "
                      "replicating core. That is an active AGN.",
}


class ColdFoldEngine:
    def run(self, outcome: str | None = None, seed: int | None = None) -> Body:
        """outcome: 'split' | 'absorb' | 'oddity'; None = coin toss."""
        import random
        if outcome is None:
            outcome = random.Random(seed).choice(list(OUTCOMES))
        if outcome not in OUTCOMES:
            raise ValueError(f"outcome must be one of {', '.join(OUTCOMES)}")
        body = Body(f"Cold Fold — {outcome}")
        for state, why in PATH:
            body.log(state, why)
        body.log(State.SISTER_FORK, f"Junction → {outcome}. " + JUNCTION_NOTE)
        for state, why in OUTCOMES[outcome]:
            body.log(state, why)
        for state, why in PATH_AFTER:
            body.log(state, why)
        return body


# ---------------------------------------------------------------------------
# Step 7 law + lookups
# ---------------------------------------------------------------------------
def em_law(name: str, has_em: bool) -> str:
    if has_em:
        return f"{name}: has an EM → replicating core."
    return f"{name}: no EM given → the law makes no claim (not stated)."


def form_at(scale: str) -> str:
    s = scale.lower()
    if s not in FORM:
        raise OpenItem(f"⟐ FORM at scale '{scale}' — not stated. Known: {', '.join(FORM)}")
    return FORM[s]


def symbol_role(symbol: str, step: int) -> str:
    if step in (4, 5, 6):
        raise OpenItem(OPEN_ITEMS[1])
    raise OpenItem(f"Role of '{symbol}' at step {step} — not stated.")


EARTH = {
    "core": "metallicized hydrogen nucleus",
    "em_signature": True,
    "core_replicating": True,  # via the law
}


# ---------------------------------------------------------------------------
# Output
# ---------------------------------------------------------------------------
def print_trace(body: Body) -> None:
    print(f"\n── Trace: {body.name} ──")
    for i, (st, why) in enumerate(body.trace, 1):
        mark = "■" if st in TERMINAL else "→"
        print(f" {i:>2}. {mark} {st.value}\n       {why}")


def print_lock() -> None:
    print("COLD FOLD — SEQUENCE LOCK (author's statements only)\n")
    for head, lines in LOCK.items():
        print(head)
        for ln in lines:
            print(f"   {ln}")
    print("\nPrinciples")
    print(f"   Scale:    {SCALE_PRINCIPLE}")
    print(f"   Oddities: {ODDITY_PRINCIPLE}")
    print("\nOddities registry")
    for k, (st, note) in ODDITIES.items():
        print(f"   {k:<24} [{st}]  {note}")
    print("\nStages")
    for k, (a, b, how) in STAGES.items():
        print(f"   Stage {k}: {a} → {b}  ({how})")
    print("\nOrigin & Form")
    print(f"   ORIGIN → {ORIGIN}")
    print(f"   HUMANITY'S ORIGIN → {HUMANITY_ORIGIN}")
    print("   ⟐ FORM → " + " · ".join(f"{v} at {k}" for k, v in FORM.items()))
    print("\nOpen — not yet stated")
    for o in OPEN_ITEMS:
        print(f"   • {o}")


def demo() -> None:
    print_lock()
    for oc in OUTCOMES:
        print_trace(ColdFoldEngine().run(oc))
    print("\n── Not on the path (reference only) ──")
    for k, v in OFF_PATH.items():
        print(f"   {k:<15} {v}")
    print("\n── Law ──")
    print(" ", em_law("Earth", True))
    print("\n── Drift check example ──")
    sample = "The elliptical is the true apex, and it collapses into the magnetar."
    for code, t, fix in lint(sample):
        print(f"  [{code}] '{t}' → {fix}")


def main(argv: list[str] | None = None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")  # Windows consoles: show arrows/symbols
    except Exception:
        pass
    p = argparse.ArgumentParser(description="Cold Fold Engine")
    sub = p.add_subparsers(dest="cmd")

    t = sub.add_parser("trace", help="run the path; coin toss at the junction")
    t.add_argument("--outcome", choices=["split", "absorb", "oddity"])
    t.add_argument("--seed", type=int)
    sub.add_parser("offpath", help="list statements kept off the path")

    l = sub.add_parser("lint", help="check text for drift A–I")
    l.add_argument("text")

    e = sub.add_parser("em", help="apply the EM law")
    e.add_argument("name")
    e.add_argument("--has-em", action="store_true")

    sub.add_parser("lock", help="print the lock")
    o = sub.add_parser("oddity", help="look up an oddity")
    o.add_argument("name", nargs="?")

    a = p.parse_args(argv)
    try:
        if a.cmd is None:
            demo()
        elif a.cmd == "lock":
            print_lock()
        elif a.cmd == "trace":
            print_trace(ColdFoldEngine().run(a.outcome, a.seed))
        elif a.cmd == "offpath":
            for k, v in OFF_PATH.items():
                print(f"{k:<15} {v}")
        elif a.cmd == "lint":
            hits = lint(a.text)
            if not hits:
                print("Clean — no drift found.")
            for code, txt, fix in hits:
                print(f"[{code}] '{txt}' → {fix}")
            return 1 if hits else 0
        elif a.cmd == "oddity":
            if not a.name:
                for k, (st, note) in ODDITIES.items():
                    print(f"{k:<24} [{st}]  {note}")
            else:
                hit = ODDITIES.get(a.name.lower().rstrip("s").replace("nurserie", "nursery"))
                print(f"{a.name}: [{hit[0]}] {hit[1]}" if hit else
                      f"{a.name}: not catalogued — {ODDITY_PRINCIPLE}")
        elif a.cmd == "em":
            print(em_law(a.name, a.has_em))
    except OpenItem as ex:
        print(f"OPEN — not yet stated by author: {ex}")
        return 2
    except ValueError as ex:
        print(f"Input needed: {ex}")
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
