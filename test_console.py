"""Headless checks on the console: the model must drive the engine by the same
paths a scripted run uses, and the view must build and render without a user."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.chdir(os.path.dirname(os.path.abspath(__file__)))

from coldfold_console import ConsoleModel, build_app
from coldfold_engine import Runtime, DEFAULT_SCENARIO


def run_checks():
    """Run every console check; return a list of (name, passed, detail)."""
    checks = []


    def ck(name, cond, detail=""):
        checks.append((name, bool(cond), detail))


    # 1. scripted mode through the console must equal a plain scripted run
    m = ConsoleModel()
    m.reset(scripted=True)
    for _ in range(140):
        m.step()
    ref = Runtime(perturbations=list(DEFAULT_SCENARIO))
    ref.run(140)
    ck("scripted run matches engine trace",
       [r["coherence"] for r in m.rt.trace] == [r["coherence"] for r in ref.trace],
       f"{len(m.rt.trace)} vs {len(ref.trace)} ticks")
    ck("same v8 decrees",
       [d["cause"] for d in m.rt.v8.reports] == [d["cause"] for d in ref.v8.reports],
       str([d["tick"] for d in m.rt.v8.reports]))
    ck("plate71 decrees recorded", len(m.rt.plate71.decrees) == 5,
       f"{len(m.rt.plate71.decrees)} decrees")

    # 2. free-run + live injection must reproduce the documented escalations
    m2 = ConsoleModel()
    for t in range(140):
        if t == 20:
            m2.inject("drift", -0.030, "bleed")
        if t == 40:
            m2.inject("drift", -0.100, "spike")
        if t == 62:
            m2.inject("drift", 0.0, "withdraw")
        if t == 68:
            m2.inject("paradox", 1, "paradox")
        if t == 85:
            m2.inject("recursion", 1.18, "diverge")
        if t == 110:
            m2.inject("recursion", 0.82, "calm")
        m2.step()
    causes = [d["cause"] for d in m2.rt.v8.reports]
    ck("live injection reproduces reference escalations",
       causes == [d["cause"] for d in ref.v8.reports], str(causes))
    ck("v7 visited every rung",
       {r["v7_state"] for r in m2.rt.trace} ==
       {"MONITOR", "DAMPEN", "FREEZE", "COUNTER", "SHADOWSEAL", "REPORT"})
    ck("event log populated", len(m2.log) >= 11, f"{len(m2.log)} lines")

    # 3. snapshot contract
    s = m2.snapshot()
    need = {"tick", "coherence", "drift", "paradox", "recursion", "v7_state",
            "v8_state", "shadowseal", "sovereignseal", "override", "subordinated",
            "domains", "handoff", "decrees", "th"}
    ck("snapshot has every field the view reads", need <= set(s), str(sorted(need - set(s))))

    # 4. live threshold change must take effect immediately
    m3 = ConsoleModel()
    m3.set_threshold("drift_freeze", 0.02)
    for t in range(60):
        if t == 5:
            m3.inject("drift", -0.05, "mild")
        m3.step()
    reached = {r["v7_state"] for r in m3.rt.trace}
    ck("lowered drift_freeze reaches FREEZE on a mild disturbance",
       "FREEZE" in reached, str(sorted(reached)))

    m4 = ConsoleModel()
    for t in range(60):
        if t == 5:
            m4.inject("drift", -0.05, "mild")
        m4.step()
    ck("same disturbance at default drift_freeze does not reach FREEZE",
       "FREEZE" not in {r["v7_state"] for r in m4.rt.trace},
       str(sorted({r["v7_state"] for r in m4.rt.trace})))

    # 5. the view builds and renders offscreen
    try:
        app = build_app(ConsoleModel())
        app.update_idletasks()
        app.update()
        geo = app.winfo_reqwidth(), app.winfo_reqheight()
        kids = len(app.winfo_children())
        app.destroy()
        ck("view builds and renders", kids > 0, f"{kids} top-level frames, req {geo}")
    except Exception as e:
        ck("view builds and renders", False, f"{type(e).__name__}: {e}")

    # 6. a few hundred stepped ticks with the view attached
    try:
        mm = ConsoleModel()
        app = build_app(mm)
        for _ in range(200):
            mm.step()
        app.update_idletasks()
        app.destroy()
        ck("200 ticks with view attached", mm.t == 200, f"t={mm.t}")
    except Exception as e:
        ck("200 ticks with view attached", False, f"{type(e).__name__}: {e}")
    return checks


def test_console_checks():
    checks = run_checks()
    failed = [f"{n} ({d})" for n, c, d in checks if not c]
    assert not failed, "failed: " + "; ".join(failed)


if __name__ == "__main__":
    checks = run_checks()
    ok = sum(1 for _, c, _ in checks if c)
    print(f"{ok}/{len(checks)} checks passed")
    for name, cond, detail in checks:
        print(f"  [{'PASS' if cond else 'FAIL'}] {name}" + (f"  ({detail})" if detail else ""))
    sys.exit(0 if ok == len(checks) else 1)
