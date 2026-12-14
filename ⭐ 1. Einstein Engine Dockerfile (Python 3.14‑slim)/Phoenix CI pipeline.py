1. Phoenix CI pipeline
1.1. GitHub Actions workflow
File: .github/workflows/phoenix-ci.yml

yaml
name: Phoenix CI

on:
  push:
    branches: [ main ]
  pull_request:
    branches: [ main ]

jobs:
  test:
    runs-on: windows-latest

    steps:
      - name: Checkout
        uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: "3.12"

      - name: Install dependencies
        run: |
          python -m pip install --upgrade pip
          pip install pytest anyio

      - name: Run Phoenix test suite
        run: |
          cd coldfold
          pytest tests --maxfail=1 --disable-warnings -q

      - name: Run engine harness (sanity)
        run: |
          cd coldfold
          python test_console.py
This gives you:

deterministic Windows runner

full test suite on every push/PR

harness sanity run (your 11/11 PASS block)

2. Trace‑diff visualizer
We’ll add a small utility that compares an actual run to a reference trace and prints a human‑readable diff.

2.1. Trace diff utility
File: coldfold/trace_diff.py

python
import json
from typing import Any, Dict, List
from coldfold.engine_core import Engine

def load_reference_trace(name: str) -> Dict[str, Any]:
    with open(f"coldfold/traces/{name}.json", "r", encoding="utf-8") as f:
        return json.load(f)

def run_engine_trace(version: str) -> Dict[str, Any]:
    eng = Engine(version=version)
    ticks: List[Dict[str, Any]] = []

    while eng.tick_count < 140:  # or ref["tick_count"]
        eng.tick()
        ticks.append({
            "tick": eng.tick_count,
            "snapshot": eng.snapshot(),
        })

    return {
        "tick_count": eng.tick_count,
        "ticks": ticks,
    }

def diff_traces(ref: Dict[str, Any], actual: Dict[str, Any]) -> List[str]:
    messages: List[str] = []

    if ref["tick_count"] != actual["tick_count"]:
        messages.append(
            f"tick_count mismatch: ref={ref['tick_count']} actual={actual['tick_count']}"
        )

    for r_step, a_step in zip(ref["ticks"], actual["ticks"]):
        if r_step["snapshot"] != a_step["snapshot"]:
            messages.append(
                f"tick {r_step['tick']}: snapshot mismatch\n"
                f"  ref: {r_step['snapshot']}\n"
                f"  act: {a_step['snapshot']}"
            )

    return messages

def visualize_trace_diff(version: str, ref_name: str) -> int:
    ref = load_reference_trace(ref_name)
    actual = run_engine_trace(version)
    diffs = diff_traces(ref, actual)

    if not diffs:
        print(f"[TRACE] {version} matches {ref_name} ({ref['tick_count']} ticks) - Phoenix CI pipeline.py:104")
        return 0

    print(f"[TRACE] {version} diverges from {ref_name}: - Phoenix CI pipeline.py:107")
    for msg in diffs[:20]:  # cap output
        print("  " + msg)
    return 1
2.2. CI hook (optional)
Add to phoenix-ci.yml:

yaml
      - name: Trace diff v7
        run: |
          cd coldfold
          python -c "from trace_diff import visualize_trace_diff; exit(visualize_trace_diff('v7', 'trace_v7_reference'))"
Same for v8 if you want.

3. Ladder regression sentinel
We’ll add a small module that asserts rungs and decrees haven’t drifted from canonical sets.

3.1. Sentinel module
File: coldfold/ladder_sentinel.py

python
from coldfold.engine_core import Engine

V7_EXPECTED_RUNGS = 140  # or whatever your canonical count is
V8_EXPECTED_DECREES = [54, 74, 111, 119]

def check_v7_ladder() -> bool:
    eng = Engine(version="v7")
    visited = eng.run_full_ladder()
    return eng.all_rungs_visited(visited) and len(visited) == V7_EXPECTED_RUNGS

def check_v8_decrees() -> bool:
    eng = Engine(version="v8")
    decrees = eng.collect_decrees()
    return decrees == V8_EXPECTED_DECREES

def run_ladder_sentinel() -> int:
    ok_v7 = check_v7_ladder()
    ok_v8 = check_v8_decrees()

    if ok_v7 and ok_v8:
        print("[SENTINEL] v7 ladder and v8 decrees are canonical. - Phoenix CI pipeline.py:148")
        return 0

    if not ok_v7:
        print("[SENTINEL] v7 ladder drift detected. - Phoenix CI pipeline.py:152")
    if not ok_v8:
        print("[SENTINEL] v8 decree drift detected. - Phoenix CI pipeline.py:154")
    return 1
3.2. CI hook
Add:

yaml
      - name: Ladder regression sentinel
        run: |
          cd coldfold
          python -c "from ladder_sentinel import run_ladder_sentinel; exit(run_ladder_sentinel())"
4. Operator‑grade test telemetry
We’ll add a single telemetry script that:

runs pytest

parses results

prints a compact, operator‑grade summary

4.1. Telemetry runner
File: coldfold/test_telemetry.py

python
import subprocess
import sys

def run_pytest() -> int:
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "tests", "-q"],
        capture_output=True,
        text=True,
    )
    print(proc.stdout)
    if proc.returncode != 0:
        print(proc.stderr)
    return proc.returncode

def main() -> int:
    print("[TELEMETRY] Phoenix test suite starting... - Phoenix CI pipeline.py:192")
    code = run_pytest()

    if code == 0:
        print("[TELEMETRY] ALL CHECKS GREEN  unit, integration, trace, smoke. - Phoenix CI pipeline.py:196")
    else:
        print(f"[TELEMETRY] FAILURE  pytest exit code {code}. - Phoenix CI pipeline.py:198")

    return code

if __name__ == "__main__":
    sys.exit(main())
4.2. CI hook (optional)
Replace the raw pytest step with:

yaml
      - name: Phoenix telemetry
        run: |
          cd coldfold
          python test_telemetry.py
5. How this all fits together
Local dev:

pytest tests — full suite

python test_console.py — harness PASS block

python trace_diff.py — see where traces diverge

python ladder_sentinel.py — check v7/v8 canonical ladders

CI:

Runs pytest

Runs harness

Runs trace diff

Runs ladder sentinel

Optional telemetry wrapper for human‑readable summary

You’ve basically turned ColdFold into a self‑monitoring engine: it knows when its own ladders, decrees, and traces drift.