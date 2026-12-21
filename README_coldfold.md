# Cold Fold — governance runtime

A runnable implementation of the governance architecture described in
*Cold Fold v7.0 — The Shadow Governor*: three engines (System / Phoenix /
Einstein) operating under two governors — **Cold Fold v7.0**, the shadow
governor, and **Cold Fold v8.0**, the silent sovereign.

![Cold Fold runtime trace]({{artifact:art_38023998-b6d1-4462-85c7-5ed443f46745}})

*Five-panel runtime trace of the reference scenario. (a) system coherence against
its setpoint; (b) coherence drift against the v7 entry thresholds; (c) identity
recursion instability against the v8 entry thresholds, with paradox activity
marked; (d, e) the two governor state ladders. Grey bands are shadowseal,
dark bands sovereignseal.*

## Run it

Double-click **`RUN_COLDFOLD.bat`**. It runs the engine, renders the figure,
re-checks conformance against Plate V, and leaves the outputs in this folder.

It finds an interpreter in three steps: `py` on PATH, then `python` on PATH,
then a conda root install. If your Python lives in conda rather than on PATH,
edit the two lines at the top of the file:

```
set "CONDA_ROOT=C:\python_installs"
set "CONDA_ENV=tf"
```

The activation uses `call "%CONDA_ROOT%\Scripts\activate.bat" %CONDA_ENV%` —
the `call` matters, because without it `activate.bat` ends the batch file and
nothing after it runs. All PATH changes are inside `setlocal`, so they last
only for that run and nothing on your system is modified. The banner prints
which interpreter was chosen, so you can confirm it picked the one you meant.

From a terminal, equivalently:

```
python coldfold_engine.py     # trace + decrees
python make_coldfold_fig.py   # figure
python coldfold_audit.py      # Plate V conformance
```

**Requirements.** Python 3.9 or newer. The engine and the audit use only the
standard library. The figure step needs `matplotlib`; if `pypdfium2` is also
present the PNG is rendered from vector PDF, otherwise directly at 300 dpi. If
the environment you point at lacks matplotlib the launcher says so and names
the exact `pip install` to run.

The three scripts add their own directory to `sys.path` and `chdir` there, so
they work from any working directory and do not depend on `PYTHONPATH`.

## The console

**Double-click `RUN_CONSOLE.bat`** for a live operator console (`coldfold_console.py`).
It drives the engine one tick at a time and shows, as it happens:

- **Telemetry** — coherence against its setpoint, drift against the dampen and
  freeze thresholds, recursion against the analyze and sovereign thresholds,
  plus paradox count, apex and the Phoenix glyph. Each threshold is drawn as a
  marker on its own bar, so you can see how close a channel is to tripping.
- **Both ladders** side by side, current rung lit, with a `v7 SUBORDINATED`
  indicator when v8 holds authority and the motion ladder is being held down.
- **The Plate V hinge** — which domain (MOTION / IDENTITY) the present
  telemetry classifies into, whether the handoff latch is open or LATCHED, the
  three seal lamps (shadowseal / sovereignseal / override), and **which law
  last decided authority**.
- **Plate 71's decrees**, as a running table: tick, authority, cause, deciding
  law, the three headings, and whether the decree closed or is held.

**Inject perturbations live** with the six buttons — drift bleed, drift spike,
withdraw, paradox +1, recursion diverge, recursion calm. Injection goes through
`Runtime.inject()`, the same three channels a scripted scenario uses, so
anything you produce by hand is reproducible as a scenario.

**Move the thresholds while it runs.** The three sliders are the ones that most
change the escalation timeline: `drift_freeze`, `recursion_sovereign`,
`drift_ewma_alpha`. Since every threshold is an invented value, this is the
interactive form of a sweep — drop `drift_freeze` from 0.14 to 0.02 and a
disturbance that previously stopped at `Dampen` will climb the whole ladder to
`Report` and hand off. That is the point: watch which escalations are robust to
the numbers and which are artifacts of them.

Controls: **Run/Pause** (or spacebar), **Step** (or right arrow), **Free run**
(empty scenario, you drive), **Reference scenario** (replays the documented
140-tick run), and a ms/tick speed slider.

`python coldfold_console.py --selftest 125` drives the real timer loop for 125
ticks without a user and prints the resulting state — used to verify the
console in CI-style checks.

## What's in the folder

| file | what it is |
|---|---|
| `coldfold_engine.py` | the engines, the two governors, telemetry, thresholds, scenario |
| `make_coldfold_fig.py` | imports the engine and renders the five-panel trace |
| `RUN_COLDFOLD.bat` | double-click runner for all three, conda-aware |
| `coldfold_console.py` | live operator console (tkinter, stdlib only) |
| `RUN_CONSOLE.bat` | double-click launcher for the console |
| `test_console.py` | 11 headless checks on the console |
| `COLDFOLD_SPEC.md` | implementation notes: what came from the document, what didn't |
| `coldfold_audit.py` | Plate V conformance audit (read-only) |
| `PLATE_V_AUDIT.md` | audit findings and the fixes applied |
| `coldfold_conformance.csv` | per-probe verdicts |
| `coldfold_trace.csv` | full 140-tick telemetry of the reference run |
| `coldfold_decrees.csv` | Plate 71 final decrees |
| `coldfold_trace.png` / `.pdf` | the figure |

## The reference run

The default scenario applies a slow coherence bleed at tick 20 and escalates it
at 40, withdraws the disturbance at 62, raises a paradox at 68, then diverges
identity recursion at 85 and again at 110. The governors respond:

| tick | governor | act | cause | telemetry |
|---|---|---|---|---|
| 50 | v7 | shadowseal → report | motion anomaly arrested | drift 0.1297 |
| 54 | v8 | decree | v7 report handoff | recursion 0.0621 |
| 74 | v8 | decree | paradox bind | recursion 0.0698 |
| 111 | v8 | decree | recursion instability | recursion 0.2484 |
| 119 | v8 | decree | recursion instability | recursion 0.3256 |

All six v7 rungs and all six v8 rungs are visited, and each of Plate V's four
laws is exercised once: the handoff at 54, the Consequence Law's identity
escalation at 74, and the Override Law at 111 and 119. The Separation Law shows
as the 16 ticks on which v8 holds authority and v7 is subordinated to `Monitor`.

The run is deterministic — there is no random input anywhere in the engine, so
`coldfold_trace.csv` is reproducible byte-for-byte on any machine
(sha256 `0d5f08e3…`).

## Conformance to Plate V

The engine is audited against Plate P-DOMAIN-BIFURCATION — the Separation,
Handoff, Override and Consequence Laws. All six law probes pass, and both
map layers exist: `DomainBifurcation` (Plate V) is the single place the four
laws are evaluated, and `Plate71` receives both ladders' outputs and issues the
final decree. Run `python coldfold_audit.py` to re-check — 8 of 10 probes
conform; the two remaining are rung-name decisions, not behaviour.

Plate 71's four headings are implementer readings, not the document's: the
plate names identity closure, motion law, recursion sovereignty and paradox
suppression but gives no conditions or outputs for them. See `PLATE_V_AUDIT.md`
and section 6 of `COLDFOLD_SPEC.md`.

## Important caveat on the numbers

The source document specifies state **names** and escalation **laws**. It does
not specify transition conditions, telemetry definitions, or any thresholds.

Every number in the `Thresholds` dataclass is therefore an *operational choice*
made to render the prose executable — not a value derived from the plates:

| threshold | value | what it gates |
|---|---|---|
| `coherence_setpoint` | 0.90 | the System engine's target |
| `drift_warn` | 0.05 | v7 `DAMPEN` entry |
| `drift_freeze` | 0.14 | v7 `FREEZE` entry |
| `paradox_bind` | 1 | v8 identity-signal threshold |
| `counter_after_freeze` | 4 | ticks of sustained drift at `FREEZE` before `COUNTER` |
| `recursion_warn` | 0.10 | v8 `ANALYZE` entry |
| `recursion_sovereign` | 0.28 | v8 `SOVEREIGN` entry |
| `drift_ewma_alpha` | 0.35 | drift smoothing |
| `recursion_window` | 8 | recursion instability window |

They are marked `OPERATIONAL` in the source and catalogued in `COLDFOLD_SPEC.md`,
which separates section by section what was taken from the document from what was
invented to fill a gap. Read that file before treating any tick number above as a
property of Cold Fold rather than a property of these threshold choices. Changing
a threshold changes the escalation timeline; the *ordering* of the escalations is
the part that follows from the document's laws.
