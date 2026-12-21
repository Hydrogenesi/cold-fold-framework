"""
Render coldfold_trace.png from the Cold Fold governance simulation.

Imports the engine from coldfold_engine.py (single source of truth for the
state machines, telemetry and thresholds) and renders the five-panel runtime
trace. Run coldfold_engine.py first, or just run this - it drives the
simulation itself.

Requires: matplotlib.  pypdfium2 is used if present for a vector-exact
PNG; otherwise the PNG is written directly at 300 dpi (visually equivalent,
not byte-identical to the archived figure).
"""
from __future__ import annotations

import os
import sys

# Work regardless of cwd or PYTHONSAFEPATH: the engine sits beside this file.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.chdir(os.path.dirname(os.path.abspath(__file__)))

try:
    import matplotlib as mpl
    import matplotlib.patches as mpatches
    from matplotlib.figure import Figure
except ImportError:
    sys.exit("matplotlib is required:  python -m pip install matplotlib")

from coldfold_engine import Runtime, Thresholds, DEFAULT_SCENARIO

META_GREY = "#888888"


def apply_figure_style():
    mpl.rcParams.update({
        "font.family": "sans-serif",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "figure.dpi": 150,
    })


def panel_letter(ax, letter, dx=-0.19, dy=0.01):
    ax.text(dx, 1.0 + dy, f"({letter})", transform=ax.transAxes,
            fontsize=8, fontweight="bold", va="bottom", ha="left")


def set_frame(ax):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)


def spans(flag):
    """Contiguous [start, end) runs where flag is truthy."""
    out, s = [], None
    for i, v in enumerate(flag):
        if v and s is None:
            s = i
        if not v and s is not None:
            out.append((s, i))
            s = None
    if s is not None:
        out.append((s, len(flag)))
    return out


def build_figure(tr):
    apply_figure_style()

    t = [r["tick"] for r in tr]
    coh = [r["coherence"] for r in tr]
    dft = [r["drift"] for r in tr]
    rec = [r["recursion"] for r in tr]
    par = [r["paradox"] for r in tr]
    v7s = [r["v7_state"] for r in tr]
    v8s = [r["v8_state"] for r in tr]
    sh = [r["shadowseal"] for r in tr]
    sv = [r["sovereignseal"] for r in tr]

    C_SYS, C_REC, C_ALARM, C_V7, C_V8 = "#2b6ca3", "#6a3d9a", "#d95f02", "#6e6e6e", "#111111"
    TH = Thresholds()
    V7_ORDER = ["MONITOR", "DAMPEN", "FREEZE", "COUNTER", "SHADOWSEAL", "REPORT"]
    V8_ORDER = ["LISTEN", "ANALYZE", "SOVEREIGN", "SEAM", "SEAL", "DECREE"]

    fig = Figure(figsize=(7.1, 8.6))
    gs = fig.add_gridspec(5, 1, height_ratios=[1.15, 1.0, 1.0, 1.05, 1.05], hspace=0.22)
    axes = [fig.add_subplot(gs[i]) for i in range(5)]
    ax_c, ax_d, ax_r, ax_7, ax_8 = axes
    for ax in axes[:-1]:
        ax.tick_params(labelbottom=False)
    for ax in axes:
        set_frame(ax)
        for a, b in spans(sh):
            ax.axvspan(a, b, color=C_V7, alpha=0.16, lw=0, zorder=0)
        for a, b in spans(sv):
            ax.axvspan(a, b, color=C_V8, alpha=0.30, lw=0, zorder=0)
        ax.set_xlim(0, len(t) - 1)

    # (a) system coherence
    ax_c.axhline(TH.coherence_setpoint, color=META_GREY, ls=":", lw=0.9, zorder=1)
    ax_c.plot(t, coh, color=C_SYS, lw=1.4)
    ax_c.text(2, TH.coherence_setpoint + 0.015, "setpoint 0.90",
              color=META_GREY, fontsize=6, va="bottom")
    imin = coh.index(min(coh))
    ax_c.annotate(f"{min(coh):.2f}", xy=(t[imin], coh[imin]),
                  xytext=(t[imin] + 9, coh[imin] - 0.01), fontsize=6, color=C_SYS,
                  arrowprops=dict(arrowstyle="-", lw=0.6, color=C_SYS))
    ax_c.set_ylabel("System coherence")
    ax_c.margins(y=0.16)
    ax_c.set_title("Shadow governance arrests coherence bleed; "
                   "the sovereign arrests identity recursion", loc="left")

    # (b) coherence drift vs v7 entry thresholds
    ax_d.plot(t, dft, color=C_SYS, lw=1.4)
    for y, lab in ((TH.drift_warn, "Dampen  0.05"), (TH.drift_freeze, "Freeze  0.14")):
        ax_d.axhline(y, color=META_GREY, ls="--", lw=0.8, zorder=1)
        # outside the right spine: a white label box here occludes the
        # trace at the end of the run
        ax_d.text(t[-1] + 2, y, lab, fontsize=6, color=META_GREY,
                  va="center", ha="left", clip_on=False)
    ax_d.set_ylabel("Coherence drift")
    ax_d.margins(y=0.20)

    # (c) identity recursion vs v8 entry thresholds, with paradox markers
    ax_r.plot(t, rec, color=C_REC, lw=1.4)
    for y, lab in ((TH.recursion_warn, "Analyze  0.10"),
                   (TH.recursion_sovereign, "Sovereign  0.28")):
        ax_r.axhline(y, color=META_GREY, ls="--", lw=0.8, zorder=1)
        # outside the right spine: a white label box here occludes the
        # trace at the end of the run
        ax_r.text(t[-1] + 2, y, lab, fontsize=6, color=META_GREY,
                  va="center", ha="left", clip_on=False)
    pt = [ti for ti, p in zip(t, par) if p > 0]
    if pt:
        ax_r.plot(pt, [0.015] * len(pt), marker="v", ms=4.5, ls="none",
                  color=C_ALARM, clip_on=False)
        ax_r.text(pt[0] - 2, 0.21, "paradox active", fontsize=6, color=C_ALARM, ha="right")
        ax_r.annotate("", xy=(pt[0], 0.035), xytext=(pt[0] - 2, 0.215),
                      arrowprops=dict(arrowstyle="-", lw=0.6, color=C_ALARM))
    ax_r.set_ylabel("Identity recursion\ninstability")
    ax_r.margins(y=0.20)

    # (d, e) governor state ladders
    for ax, states, order, col, name in (
            (ax_7, v7s, V7_ORDER, C_V7, "Cold Fold v7.0\n(shadow governor)"),
            (ax_8, v8s, V8_ORDER, C_V8, "Cold Fold v8.0\n(silent sovereign)")):
        ax.step(t, [order.index(s) for s in states], where="post", color=col, lw=1.3)
        ax.set_yticks(range(len(order)))
        ax.set_yticklabels([s.title() for s in order])
        ax.set_ylim(-0.5, len(order) - 0.5)
        ax.set_ylabel(name, fontsize=7)

    ax_8.set_xlabel("Runtime tick")
    ax_8.legend(handles=[mpatches.Patch(color=C_V7, alpha=0.16, label="shadowseal"),
                         mpatches.Patch(color=C_V8, alpha=0.30, label="sovereignseal")],
                loc="upper center", bbox_to_anchor=(0.52, 0.62), frameon=False,
                fontsize=6, handlelength=1.4, ncol=2)
    for ax, L in zip(axes, "abcde"):
        panel_letter(ax, L, dx=-0.19)
    return fig


def main():
    rt = Runtime(perturbations=DEFAULT_SCENARIO)
    tr = rt.run(140)
    rt.write_csv("coldfold_trace.csv")

    fig = build_figure(tr)
    fig.savefig("coldfold_trace.pdf", bbox_inches="tight")
    try:
        import pypdfium2 as pdfium
        page = pdfium.PdfDocument("coldfold_trace.pdf")[0]
        page.render(scale=300 / 72).to_pil().save("coldfold_trace.png")
        route = "via PDF (pypdfium2)"
    except ImportError:
        fig.savefig("coldfold_trace.png", dpi=300, bbox_inches="tight")
        route = "direct PNG at 300 dpi"

    print(f"wrote coldfold_trace.csv  ({len(tr)} ticks)")
    print(f"wrote coldfold_trace.pdf")
    print(f"wrote coldfold_trace.png  [{route}]")
    print(f"v7 reports: {len(rt.v7.reports)}   v8 reports: {len(rt.v8.reports)}")


if __name__ == "__main__":
    main()
