"""
Cold Fold console - a live operator console for the governance runtime.

Drives coldfold_engine.py one tick at a time and shows, as it happens:
telemetry against every threshold, both governor ladders, the Plate V hinge
(which domain the telemetry belongs to, whether the handoff is latched, and
which law last decided authority), and Plate 71's decrees.

Perturbations can be injected live, and the three thresholds whose values most
change the escalation timeline can be moved while the run continues - so the
console doubles as an interactive version of a threshold sweep.

Requires only the standard library (tkinter). Run:  python coldfold_console.py
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.chdir(os.path.dirname(os.path.abspath(__file__)))

from coldfold_engine import Runtime, Thresholds, DEFAULT_SCENARIO, V7, V8, Domain

# --------------------------------------------------------------------------
# Palette
# --------------------------------------------------------------------------
BG      = "#12161c"
PANEL   = "#1a2027"
EDGE    = "#2c3541"
TEXT    = "#d6dde6"
DIM     = "#7c8896"
C_SYS   = "#4d9bd6"   # motion / system channels
C_REC   = "#a678d8"   # identity / recursion channels
C_ALARM = "#e8863a"   # paradox
C_V7    = "#9aa6b4"   # shadow governor
C_V8    = "#f0f3f7"   # silent sovereign
OK      = "#5fbf8f"
HOLD    = "#d6b24d"

V7_ORDER = ["MONITOR", "DAMPEN", "FREEZE", "COUNTER", "SHADOWSEAL", "REPORT"]
V8_ORDER = ["LISTEN", "ANALYZE", "SOVEREIGN", "SEAM", "SEAL", "DECREE", "SHUTDOWN"]


# --------------------------------------------------------------------------
# Model - no tkinter here, so it can be tested headless
# --------------------------------------------------------------------------
class ConsoleModel:
    """Owns a Runtime and advances it one tick per call."""

    def __init__(self) -> None:
        self.reset(scripted=False)

    def reset(self, scripted: bool = False) -> None:
        perts = list(DEFAULT_SCENARIO) if scripted else []
        self.rt = Runtime(perturbations=perts)
        self.t = 0
        self.scripted = scripted
        self.log: list[str] = []
        self._seen_v7 = 0
        self._seen_v8 = 0

    # -- driving ----------------------------------------------------------
    def step(self) -> dict:
        self.rt.step(self.t)
        self.t += 1
        self._drain_events()
        return self.snapshot()

    def inject(self, kind: str, magnitude: float, label: str = "") -> None:
        self.rt.inject(kind, magnitude)
        self.log.append(f"t={self.t:>4}  inject  {label or kind}")

    def set_threshold(self, name: str, value: float) -> None:
        setattr(self.rt.th, name, value)

    # -- reading ----------------------------------------------------------
    def _drain_events(self) -> None:
        for r in self.rt.v7.reports[self._seen_v7:]:
            self.log.append(f"t={r['tick']:>4}  v7      shadowseal report "
                            f"(drift {r['drift']:.4f})")
        self._seen_v7 = len(self.rt.v7.reports)
        for d in self.rt.v8.reports[self._seen_v8:]:
            self.log.append(f"t={d['tick']:>4}  v8      DECREE - {d['cause']} "
                            f"[{d.get('law', '?')}]")
        self._seen_v8 = len(self.rt.v8.reports)

    def law_by_tick(self) -> dict:
        return {d["tick"]: d.get("law", "") for d in self.rt.v8.reports}

    def snapshot(self) -> dict:
        rt, tm = self.rt, self.rt.tm
        row = rt.trace[-1] if rt.trace else {}
        domains = sorted(d.name for d in rt.hinge.classify(tm))
        return {
            "tick": self.t,
            "coherence": tm.coherence,
            "drift": tm.drift,
            "paradox": tm.paradox,
            "recursion": tm.recursion,
            "apex": tm.apex,
            "glyph": row.get("phoenix_glyph", ""),
            "v7_state": rt.v7.state.name,
            "v8_state": rt.v8.state.name,
            "shadowseal": rt.v7.shadowseal,
            "sovereignseal": rt.v8.sovereignseal,
            "override": rt.v8.override,
            "subordinated": getattr(rt.v7, "subordinated", False),
            "domains": domains,
            "handoff": rt.hinge.handoff_latched,
            "decrees": list(rt.plate71.decrees),
            "n_v7": len(rt.v7.reports),
            "n_v8": len(rt.v8.reports),
            "th": rt.th,
        }


# --------------------------------------------------------------------------
# View
# --------------------------------------------------------------------------
def build_app(model: ConsoleModel):
    import tkinter as tk
    from tkinter import ttk

    root = tk.Tk()
    root.title("Cold Fold - governance console")
    root.configure(bg=BG)
    root.geometry("1180x760")

    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except Exception:
        pass
    style.configure(".", background=PANEL, foreground=TEXT, fieldbackground=PANEL)
    style.configure("TFrame", background=BG)
    style.configure("TLabel", background=BG, foreground=TEXT)
    style.configure("TButton", background=PANEL, foreground=TEXT, borderwidth=1)
    style.map("TButton", background=[("active", EDGE)])
    style.configure("Treeview", background=PANEL, fieldbackground=PANEL,
                    foreground=TEXT, borderwidth=0, rowheight=20)
    style.configure("Treeview.Heading", background=EDGE, foreground=TEXT)

    state = {"running": False, "delay": 120}

    # ---- header -------------------------------------------------------
    head = ttk.Frame(root)
    head.pack(fill="x", padx=10, pady=(10, 4))
    ttk.Label(head, text="COLD FOLD", font=("Consolas", 15, "bold")).pack(side="left")
    tick_lbl = ttk.Label(head, text="tick 0", font=("Consolas", 11), foreground=DIM)
    tick_lbl.pack(side="left", padx=14)
    mode_lbl = ttk.Label(head, text="free run", font=("Consolas", 10), foreground=DIM)
    mode_lbl.pack(side="left")

    btns = ttk.Frame(head)
    btns.pack(side="right")

    def do_toggle():
        state["running"] = not state["running"]
        run_btn.config(text="Pause" if state["running"] else "Run")
        if state["running"]:
            tick_loop()

    def do_step():
        state["running"] = False
        run_btn.config(text="Run")
        model.step()
        redraw()

    def do_reset(scripted=False):
        state["running"] = False
        run_btn.config(text="Run")
        model.reset(scripted=scripted)
        mode_lbl.config(text="reference scenario" if scripted else "free run")
        sync_sliders()
        redraw()

    run_btn = ttk.Button(btns, text="Run", width=7, command=do_toggle)
    run_btn.pack(side="left", padx=2)
    ttk.Button(btns, text="Step", width=6, command=do_step).pack(side="left", padx=2)
    ttk.Button(btns, text="Free run", width=9,
               command=lambda: do_reset(False)).pack(side="left", padx=2)
    ttk.Button(btns, text="Reference scenario", width=18,
               command=lambda: do_reset(True)).pack(side="left", padx=2)

    speed = tk.IntVar(value=120)
    ttk.Label(btns, text="  ms/tick", foreground=DIM).pack(side="left")
    tk.Scale(btns, from_=20, to=400, orient="horizontal", variable=speed,
             bg=BG, fg=DIM, highlightthickness=0, troughcolor=PANEL,
             length=110, showvalue=False,
             command=lambda v: state.update(delay=int(float(v)))).pack(side="left")

    # ---- body ---------------------------------------------------------
    body = ttk.Frame(root)
    body.pack(fill="both", expand=True, padx=10)

    tele = tk.Canvas(body, bg=PANEL, highlightthickness=1,
                     highlightbackground=EDGE, width=430, height=300)
    tele.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
    lad = tk.Canvas(body, bg=PANEL, highlightthickness=1,
                    highlightbackground=EDGE, width=330, height=300)
    lad.grid(row=0, column=1, sticky="nsew", padx=(0, 8))
    hinge = tk.Canvas(body, bg=PANEL, highlightthickness=1,
                      highlightbackground=EDGE, width=360, height=300)
    hinge.grid(row=0, column=2, sticky="nsew")
    body.columnconfigure(0, weight=3)
    body.columnconfigure(1, weight=2)
    body.columnconfigure(2, weight=3)
    body.rowconfigure(0, weight=1)

    # ---- injection + thresholds ---------------------------------------
    ctrl = ttk.Frame(root)
    ctrl.pack(fill="x", padx=10, pady=(8, 4))

    inj = ttk.Frame(ctrl)
    inj.pack(side="left")
    ttk.Label(inj, text="inject", foreground=DIM,
              font=("Consolas", 9)).pack(side="left", padx=(0, 6))
    for label, kind, mag in (
            ("drift bleed", "drift", -0.030),
            ("drift spike", "drift", -0.100),
            ("withdraw", "drift", 0.0),
            ("paradox +1", "paradox", 1),
            ("recursion diverge", "recursion", 1.18),
            ("recursion calm", "recursion", 0.82)):
        ttk.Button(inj, text=label, width=max(9, len(label) + 1),
                   command=lambda k=kind, m=mag, l=label:
                   (model.inject(k, m, l), redraw())).pack(side="left", padx=2)

    thf = ttk.Frame(root)
    thf.pack(fill="x", padx=10, pady=(0, 6))
    ttk.Label(thf, text="thresholds (every value here is an operational choice, "
                        "not from the plates)", foreground=DIM,
              font=("Consolas", 9)).pack(anchor="w")
    slider_row = ttk.Frame(thf)
    slider_row.pack(fill="x")
    sliders = {}
    for name, lo, hi, res in (("drift_freeze", 0.02, 0.40, 0.005),
                              ("recursion_sovereign", 0.05, 0.60, 0.005),
                              ("drift_ewma_alpha", 0.05, 0.95, 0.01)):
        cell = ttk.Frame(slider_row)
        cell.pack(side="left", padx=(0, 18))
        ttk.Label(cell, text=name, foreground=DIM,
                  font=("Consolas", 9)).pack(anchor="w")
        var = tk.DoubleVar(value=getattr(Thresholds(), name))
        sc = tk.Scale(cell, from_=lo, to=hi, resolution=res, orient="horizontal",
                      variable=var, bg=BG, fg=TEXT, highlightthickness=0,
                      troughcolor=PANEL, length=210, font=("Consolas", 8),
                      command=lambda v, n=name: (model.set_threshold(n, float(v)),
                                                 redraw()))
        sc.pack()
        sliders[name] = var

    def sync_sliders():
        for n, v in sliders.items():
            v.set(getattr(model.rt.th, n))

    # ---- decree log ----------------------------------------------------
    low = ttk.Frame(root)
    low.pack(fill="both", expand=True, padx=10, pady=(0, 10))
    ttk.Label(low, text="Plate 71 - final decrees", foreground=DIM,
              font=("Consolas", 9)).pack(anchor="w")
    cols = ("tick", "authority", "cause", "law", "closure", "motion",
            "paradox", "decree")
    tree = ttk.Treeview(low, columns=cols, show="headings", height=6)
    widths = (52, 72, 190, 130, 74, 66, 74, 64)
    for c, w in zip(cols, widths):
        tree.heading(c, text=c)
        tree.column(c, width=w, anchor="w")
    tree.pack(fill="both", expand=True, side="left")
    sb = ttk.Scrollbar(low, orient="vertical", command=tree.yview)
    sb.pack(side="right", fill="y")
    tree.configure(yscrollcommand=sb.set)
    tree.tag_configure("closed", foreground=OK)
    tree.tag_configure("held", foreground=HOLD)

    # ---- drawing helpers ----------------------------------------------
    def bar(cv, x, y, w, h, frac, colour, marks=()):
        cv.create_rectangle(x, y, x + w, y + h, outline=EDGE, fill=BG)
        frac = max(0.0, min(1.0, frac))
        if frac > 0:
            cv.create_rectangle(x, y, x + w * frac, y + h, outline="", fill=colour)
        for mfrac, mlabel in marks:
            mx = x + w * max(0.0, min(1.0, mfrac))
            cv.create_line(mx, y - 3, mx, y + h + 3, fill=DIM, dash=(2, 2))
            cv.create_text(mx, y + h + 11, text=mlabel, fill=DIM,
                           font=("Consolas", 7), anchor="n")

    def redraw():
        snap = model.snapshot()
        th = snap["th"]
        tick_lbl.config(text=f"tick {snap['tick']}")

        # -- telemetry --------------------------------------------------
        tele.delete("all")
        tele.create_text(12, 10, text="TELEMETRY", fill=DIM, anchor="nw",
                         font=("Consolas", 9, "bold"))
        y = 40
        # coherence: plotted around the setpoint
        tele.create_text(12, y, text="coherence", fill=TEXT, anchor="w",
                         font=("Consolas", 9))
        tele.create_text(418, y, text=f"{snap['coherence']:.4f}", fill=C_SYS,
                         anchor="e", font=("Consolas", 9))
        bar(tele, 12, y + 12, 400, 14, snap["coherence"], C_SYS,
            marks=[(th.coherence_setpoint, f"setpoint {th.coherence_setpoint:.2f}")])
        y += 62
        dmax = max(0.32, th.drift_freeze * 1.6)
        tele.create_text(12, y, text="drift  (motion)", fill=TEXT, anchor="w",
                         font=("Consolas", 9))
        tele.create_text(418, y, text=f"{snap['drift']:.4f}", fill=C_SYS,
                         anchor="e", font=("Consolas", 9))
        bar(tele, 12, y + 12, 400, 14, snap["drift"] / dmax, C_SYS,
            marks=[(th.drift_warn / dmax, f"dampen {th.drift_warn:.2f}"),
                   (th.drift_freeze / dmax, f"freeze {th.drift_freeze:.2f}")])
        y += 62
        rmax = max(0.55, th.recursion_sovereign * 1.7)
        tele.create_text(12, y, text="recursion  (identity)", fill=TEXT,
                         anchor="w", font=("Consolas", 9))
        tele.create_text(418, y, text=f"{snap['recursion']:.4f}", fill=C_REC,
                         anchor="e", font=("Consolas", 9))
        bar(tele, 12, y + 12, 400, 14, snap["recursion"] / rmax, C_REC,
            marks=[(th.recursion_warn / rmax, f"analyze {th.recursion_warn:.2f}"),
                   (th.recursion_sovereign / rmax,
                    f"sovereign {th.recursion_sovereign:.2f}")])
        y += 60
        pc = C_ALARM if snap["paradox"] else DIM
        tele.create_text(12, y, text=f"paradox  {snap['paradox']}", fill=pc,
                         anchor="w", font=("Consolas", 9, "bold"))
        tele.create_text(200, y, text=f"apex {snap['apex']:.3f}", fill=DIM,
                         anchor="w", font=("Consolas", 9))
        tele.create_text(418, y, text=snap["glyph"], fill=TEXT, anchor="e",
                         font=("Consolas", 12))

        # -- ladders ----------------------------------------------------
        lad.delete("all")
        lad.create_text(12, 10, text="LADDERS", fill=DIM, anchor="nw",
                        font=("Consolas", 9, "bold"))
        for col, (order, cur, colour, name) in enumerate((
                (V7_ORDER, snap["v7_state"], C_V7, "v7 shadow"),
                (V8_ORDER, snap["v8_state"], C_V8, "v8 sovereign"))):
            x = 18 + col * 160
            lad.create_text(x, 30, text=name, fill=DIM, anchor="nw",
                            font=("Consolas", 8))
            for i, rung in enumerate(order):
                ry = 48 + i * 30
                on = (rung == cur)
                lad.create_rectangle(x, ry, x + 132, ry + 24,
                                     outline=EDGE,
                                     fill=colour if on else BG)
                lad.create_text(x + 8, ry + 12,
                                text=rung.title(), anchor="w",
                                fill=BG if on else DIM,
                                font=("Consolas", 9, "bold" if on else "normal"))
        if snap["subordinated"]:
            lad.create_text(18, 268, text="v7 SUBORDINATED", fill=C_ALARM,
                            anchor="nw", font=("Consolas", 8, "bold"))

        # -- hinge / seals ----------------------------------------------
        hinge.delete("all")
        hinge.create_text(12, 10, text="PLATE V  -  DOMAIN BIFURCATION",
                          fill=DIM, anchor="nw", font=("Consolas", 9, "bold"))
        dm = snap["domains"]
        for i, dname in enumerate(("MOTION", "IDENTITY")):
            active = dname in dm
            col = C_SYS if dname == "MOTION" else C_REC
            hinge.create_rectangle(14 + i * 170, 34, 14 + i * 170 + 158, 64,
                                   outline=EDGE, fill=col if active else BG)
            hinge.create_text(14 + i * 170 + 79, 49, text=dname,
                              fill=BG if active else DIM,
                              font=("Consolas", 9, "bold"))
        hinge.create_text(14, 78, text="handoff latch", fill=DIM, anchor="nw",
                          font=("Consolas", 9))
        hinge.create_text(340, 78,
                          text="LATCHED" if snap["handoff"] else "open",
                          fill=C_ALARM if snap["handoff"] else DIM, anchor="ne",
                          font=("Consolas", 9, "bold"))

        hinge.create_line(14, 102, 346, 102, fill=EDGE)
        hinge.create_text(12, 112, text="SEALS", fill=DIM, anchor="nw",
                          font=("Consolas", 9, "bold"))
        for i, (lbl, on, col) in enumerate((
                ("shadowseal", snap["shadowseal"], C_V7),
                ("sovereignseal", snap["sovereignseal"], C_V8),
                ("override", snap["override"], C_ALARM))):
            yy = 136 + i * 30
            hinge.create_oval(16, yy, 30, yy + 14, outline=EDGE,
                              fill=col if on else BG)
            hinge.create_text(40, yy + 7, text=lbl, anchor="w",
                              fill=TEXT if on else DIM, font=("Consolas", 9))
            hinge.create_text(340, yy + 7, anchor="e",
                              text="ASSERTED" if on else "-",
                              fill=col if on else DIM, font=("Consolas", 8))

        hinge.create_line(14, 232, 346, 232, fill=EDGE)
        hinge.create_text(12, 242, text=f"v7 reports {snap['n_v7']}    "
                                        f"v8 decrees {snap['n_v8']}",
                          fill=DIM, anchor="nw", font=("Consolas", 9))
        laws = model.law_by_tick()
        last_law = laws.get(max(laws), "") if laws else ""
        if last_law:
            hinge.create_text(12, 264, text=f"last authority by: {last_law}",
                              fill=TEXT, anchor="nw", font=("Consolas", 9, "bold"))

        # -- decree table -----------------------------------------------
        if len(tree.get_children()) != len(snap["decrees"]):
            tree.delete(*tree.get_children())
            for d in snap["decrees"]:
                tree.insert("", "end", tags=(d["decree"],), values=(
                    d["tick"], d["authority"], d["cause"],
                    laws.get(d["tick"], ""),
                    "yes" if d["identity_closure"] else "no",
                    "yes" if d["motion_law"] else "no",
                    "yes" if d["paradox_suppression"] else "no",
                    d["decree"]))
            if snap["decrees"]:
                tree.see(tree.get_children()[-1])

    def tick_loop():
        if not state["running"]:
            return
        model.step()
        redraw()
        root.after(state["delay"], tick_loop)

    root.bind("<space>", lambda e: do_toggle())
    root.bind("<Right>", lambda e: do_step())
    redraw()
    # expose the controls so a test or a script can drive the console without
    # synthesising key events (event_generate needs focus, which a headless
    # or unfocused window does not have)
    root.cf = {"toggle": do_toggle, "step": do_step, "reset": do_reset,
               "redraw": redraw, "state": state, "model": model}
    return root


def main(argv: list[str] | None = None) -> None:
    argv = sys.argv[1:] if argv is None else argv
    model = ConsoleModel()
    app = build_app(model)
    if "--selftest" in argv:
        # Drive the real timer loop for N ticks, then quit. Exercises
        # mainloop + after() + the redraw path without a user present.
        n = int(argv[argv.index("--selftest") + 1]) if len(argv) > argv.index("--selftest") + 1 else 150
        model.reset(scripted=True)   # so the run actually escalates
        app.cf["redraw"]()
        app.after(0, app.cf["toggle"])

        def watchdog():
            if model.t >= n:
                print(f"selftest ok: {model.t} ticks, "
                      f"{len(model.rt.plate71.decrees)} decrees, "
                      f"v7={model.rt.v7.state.name} v8={model.rt.v8.state.name}")
                app.destroy()
            else:
                app.after(50, watchdog)

        app.after(50, watchdog)
    app.mainloop()


if __name__ == "__main__":
    main()
