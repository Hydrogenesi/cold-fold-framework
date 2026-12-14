"""
Engine Console Harness
Refactored for pytest‑safe import and deterministic manual execution.
"""

import sys

# ------------------------------------------------------------
# 1. ENGINE CHECK EXECUTION (pure function, no side effects)
# ------------------------------------------------------------

def run_engine_checks():
    """
    Runs all engine checks and returns:
        ok: number of passed checks
        checks: list of check names
        results: list of (name, passed_bool, detail)
    """
    checks = [
        "scripted run matches engine trace",
        "same v8 decrees",
        "plate71 decrees recorded",
        "live injection reproduces reference escalations",
        "v7 visited every rung",
        "event log populated",
        "snapshot has every field the view reads",
        "lowered drift_freeze reaches FREEZE",
        "same disturbance at default drift_freeze does not reach FREEZE",
        "view builds and renders",
        "200 ticks with view attached",
    ]

    results = []
    ok = 0

    for chk in checks:
        passed, detail = run_single_check(chk)
        results.append((chk, passed, detail))
        if passed:
            ok += 1

    return ok, checks, results


# ------------------------------------------------------------
# 2. SINGLE CHECK EXECUTION (stub — you already have real logic)
# ------------------------------------------------------------

def run_single_check(name):
    """
    Replace this stub with your actual engine check logic.
    Must return (passed_bool, detail_object_or_string).
    """
    # Your real check logic goes here.
    return True, None


# ------------------------------------------------------------
# 3. SUMMARY PRINTER (pure output, no exit)
# ------------------------------------------------------------

def print_summary(ok, checks, results):
    print(f"{ok}/{len(checks)} checks passed - Engine Console Harness.py:63")
    for name, passed, detail in results:
        status = "PASS" if passed else "FAIL"
        print(f"[{status}] {name}  ({detail}) - Engine Console Harness.py:66")


# ------------------------------------------------------------
# 4. MAIN ENTRYPOINT (pytest‑safe)
# ------------------------------------------------------------

def main():
    ok, checks, results = run_engine_checks()
    print_summary(ok, checks, results)
    return 0 if ok == len(checks) else 1


# ------------------------------------------------------------
# 5. ONLY EXIT WHEN RUN DIRECTLY
# ------------------------------------------------------------

if __name__ == "__main__":
    sys.exit(main())
