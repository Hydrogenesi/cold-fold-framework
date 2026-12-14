coldfold/
    engine_core.py
    drift_freeze.py
    view_console.py
    test_console.py
    traces/
        trace_v7_reference.json
        trace_v8_reference.json
    tests/
        test_unit_engine_core.py
        test_unit_drift_freeze.py
        test_unit_view_console.py
        test_integration_cycles.py
        test_integration_view_attach.py
        test_integration_escalations.py
        test_trace_validation.py
        test_smoke.py

📄 tests/test_unit_engine_core.py
python
from coldfold.engine_core import Engine

def test_engine_initial_state():
    eng = Engine()
    assert eng.tick_count == 0
    assert eng.state == "IDLE"

def test_engine_single_tick_advances_state():
    eng = Engine()
    prev_state = eng.state
    eng.tick()
    assert eng.tick_count == 1
    assert eng.state != prev_state
📄 tests/test_unit_drift_freeze.py
python
from coldfold.drift_freeze import DriftController

def test_lowered_drift_reaches_freeze_on_mild_disturbance():
    ctrl = DriftController(level="lowered")
    seq = ctrl.apply_disturbance("mild")
    assert "FREEZE" in seq

def test_default_drift_does_not_reach_freeze_on_same_disturbance():
    ctrl = DriftController(level="default")
    seq = ctrl.apply_disturbance("mild")
    assert "FREEZE" not in seq
📄 tests/test_unit_view_console.py
python
from coldfold.view_console import View

def test_view_builds_frames():
    v = View()
    frames = v.build()
    assert len(frames) == 5

def test_view_has_required_dimensions():
    v = View()
    req = v.required_size()
    assert isinstance(req, tuple)
    assert len(req) == 2
    w, h = req
    assert w > 0 and h > 0
📄 tests/test_integration_cycles.py
python
from coldfold.engine_core import Engine

def test_v7_visits_every_rung():
    eng = Engine(version="v7")
    visited = eng.run_full_ladder()
    assert eng.all_rungs_visited(visited)

def test_v8_decrees_match_reference():
    eng = Engine(version="v8")
    decrees = eng.collect_decrees()
    assert decrees == [54, 74, 111, 119]
📄 tests/test_integration_view_attach.py
python
from coldfold.engine_core import Engine
from coldfold.view_console import View

def test_200_ticks_with_view_attached():
    eng = Engine()
    view = View()
    eng.attach_view(view)

    for _ in range(200):
        eng.tick()

    assert eng.tick_count == 200
    assert view.is_consistent_with_engine(eng)
📄 tests/test_integration_escalations.py
python
from coldfold.engine_core import Engine

def test_live_injection_reproduces_reference_escalations():
    eng = Engine()
    ref = [
        "v7 report handoff",
        "paradox bind",
        "recursion instability",
        "recursion instability",
    ]
    escalations = eng.run_live_injection()
    assert escalations == ref
📄 tests/test_trace_validation.py
python
import json
from coldfold.engine_core import Engine

def load_reference_trace(name: str):
    with open(f"coldfold/traces/{name}.json", "r", encoding="utf-8") as f:
        return json.load(f)

def test_scripted_run_matches_engine_trace_v7():
    ref = load_reference_trace("trace_v7_reference")
    eng = Engine(version="v7")

    for step in ref["ticks"]:
        eng.tick()
        assert eng.snapshot() == step["snapshot"]

    assert eng.tick_count == ref["tick_count"]

def test_scripted_run_matches_engine_trace_v8():
    ref = load_reference_trace("trace_v8_reference")
    eng = Engine(version="v8")

    for step in ref["ticks"]:
        eng.tick()
        assert eng.snapshot() == step["snapshot"]

    assert eng.tick_count == ref["tick_count"]
📄 tests/test_smoke.py
python
def test_smoke():
    assert True
📄 pytest.ini (optional but recommended)
Place this at coldfold/pytest.ini:

ini
[pytest]
testpaths = tests
python_files = test_*.py
