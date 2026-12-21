import sys; sys.path.insert(0, ".")
import cold_fold_engine as e
L = ["# ATUM ATOM ADAM", "### Cold Fold → Elliptical", "",
     "Generated from `cold_fold_engine.py` (LOCK). Author's statements only — edit the engine, then regenerate.", "", "---", ""]
for sec, lines in e.LOCK.items():
    L.append(f"## {sec}")
    L += [f"- {s}" for s in lines]
    L.append("")
L += ["## Origin & Form", f"- **ORIGIN** → {e.ORIGIN}", f"- **Humanity's origin** → {e.HUMANITY_ORIGIN}",
      "- **⟐ FORM** → " + " · ".join(f"{v} at {k}" for k, v in e.FORM.items()), ""]
L += ["## Oddities registry", "| Oddity | Status | Note |", "|---|---|---|"]
L += [f"| {('no ' + k) if s == 'not real' else k} | {s} | {n} |" for k, (s, n) in e.ODDITIES.items()]
L += ["", "---", "", "### Open — not yet stated"] + [f"- {o}" for o in e.OPEN_ITEMS] + [""]
open("ATUM_ATOM_ADAM.md", "w", encoding="utf-8").write("\n".join(L))
