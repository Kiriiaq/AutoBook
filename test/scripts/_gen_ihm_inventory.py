# -*- coding: utf-8 -*-
"""Inventaire EXHAUSTIF de l'IHM AutoBook par introspection (campagne v4).

Instancie la vraie fenetre principale (+ wizard), parcourt recursivement
l'arbre de widgets et enumere CHAQUE element interactif :
  - boutons  : libelle, etat, commande cablee (oui/non)
  - champs   : placeholder/textvariable
  - listes   : options reelles (CTkOptionMenu / CTkSegmentedButton)
  - cases    : libelle, variable, etat
  - sliders  : bornes, variable, etat
  - onglets  : noms

Sorties :
  - test/ihm_inventory.json   (source de verite pour tests + HTML)
  - test/screenshots/*.png    (capture de chaque onglet + wizard)

Usage :
  python test/scripts/_gen_ihm_inventory.py             # inventaire + screenshots
  python test/scripts/_gen_ihm_inventory.py --no-shots  # inventaire seul

NB : execute dans SON PROPRE process (interpreteur Tcl vierge). Les captures
necessitent un bureau ouvert ; la fenetre est forcee au premier plan
(deiconify + lift + topmost + focus) avant chaque capture — sans quoi on
capture une autre fenetre (piege verifie en pratique).
"""
from __future__ import annotations

import json
import sys
import time
from datetime import datetime
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
TEST_DIR = SCRIPT_DIR.parent
ROOT = TEST_DIR.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

INVENTORY_JSON = TEST_DIR / "ihm_inventory.json"
SHOTS_DIR = TEST_DIR / "screenshots"

# Classes considerees comme interactives (CTk + tk de base)
INTERACTIVE = {
    "CTkButton": "button",
    "CTkEntry": "entry",
    "CTkOptionMenu": "optionmenu",
    "CTkComboBox": "combobox",
    "CTkCheckBox": "checkbox",
    "CTkSwitch": "switch",
    "CTkSlider": "slider",
    "CTkSegmentedButton": "segmented",
    "CTkTextbox": "textbox",
    "CTkTabview": "tabview",
    "Button": "tk_button",
    "Entry": "tk_entry",
}


def _get(widget, attr, default=None):
    try:
        v = getattr(widget, attr, default)
        return v() if callable(v) and attr.startswith("winfo") else v
    except Exception:
        return default


def _cget(widget, key, default=None):
    try:
        return widget.cget(key)
    except Exception:
        return default


def describe(widget, path):
    """Retourne un dict descriptif pour un widget interactif, sinon None."""
    cls = type(widget).__name__
    kind = INTERACTIVE.get(cls)
    if kind is None:
        return None
    d = {"kind": kind, "class": cls, "path": path}

    text = _cget(widget, "text")
    if text:
        d["text"] = str(text)[:80]

    state = _cget(widget, "state")
    if state is None:
        state = getattr(widget, "_state", None)
    if state is not None:
        d["state"] = str(state)

    if kind in ("button", "tk_button"):
        cmd = _cget(widget, "command")
        if cmd is None:
            cmd = getattr(widget, "_command", None)
        d["command_wired"] = bool(cmd)
    elif kind == "optionmenu":
        d["values"] = list(getattr(widget, "_values", []) or [])
    elif kind == "combobox":
        d["values"] = list(getattr(widget, "_values", []) or [])
    elif kind == "segmented":
        d["values"] = list(getattr(widget, "_value_list", []) or [])
    elif kind == "slider":
        d["from"] = getattr(widget, "_from_", None)
        d["to"] = getattr(widget, "_to", None)
    elif kind == "entry":
        ph = getattr(widget, "_placeholder_text", None)
        if ph:
            d["placeholder"] = str(ph)[:60]
    elif kind == "tabview":
        d["tabs"] = list(getattr(widget, "_name_list", []) or [])
    return d


def walk(widget, path="root", out=None, depth=0):
    """Parcours recursif de l'arbre Tk ; collecte les widgets interactifs."""
    if out is None:
        out = []
    if depth > 40:
        return out
    desc = describe(widget, path)
    if desc is not None:
        out.append(desc)
    try:
        children = widget.winfo_children()
    except Exception:
        children = []
    for i, child in enumerate(children):
        cls = type(child).__name__
        walk(child, f"{path}/{cls}[{i}]", out, depth + 1)
    return out


def screenshot(win, name: str) -> bool:
    """Capture la fenetre win -> test/screenshots/<name>.png.

    Force le premier plan (lift + topmost + focus) : sans cela, ImageGrab
    capture ce qui se trouve devant (piege verifie).
    """
    try:
        from PIL import ImageGrab
    except ImportError:
        return False
    try:
        win.deiconify()
        win.lift()
        win.attributes("-topmost", True)
        win.focus_force()
        win.update_idletasks()
        win.update()
        time.sleep(0.35)  # laisse le WM composer la fenetre
        x, y = win.winfo_rootx(), win.winfo_rooty()
        w, h = win.winfo_width(), win.winfo_height()
        if w < 50 or h < 50:
            return False
        img = ImageGrab.grab(bbox=(x, y, x + w, y + h))
        SHOTS_DIR.mkdir(parents=True, exist_ok=True)
        img.save(SHOTS_DIR / f"{name}.png", optimize=True)
        win.attributes("-topmost", False)
        return True
    except Exception as exc:
        print(f"  [WARN] capture {name}: {exc}")
        return False


def main() -> int:
    do_shots = "--no-shots" not in sys.argv

    from src.ui.main_window import AlbumMakerGUI

    t0 = time.perf_counter()
    app = AlbumMakerGUI()
    build_s = round(time.perf_counter() - t0, 2)

    inventory = {"generated_at": datetime.now().isoformat(timespec="seconds"),
                 "build_seconds": build_s, "screens": {}, "summary": {}}
    shots = []

    try:
        # ── Fenetre principale : un releve PAR ONGLET (widgets crees d'avance,
        # mais la capture ecran doit montrer chaque onglet actif) ──
        tab_names = list(getattr(app, "_tab_names", []))
        # Inventaire global (l'arbre contient TOUT : sidebar, header, tabs,
        # preview, footer — inclut les 5 onglets meme non actifs)
        all_widgets = walk(app, "main")
        inventory["screens"]["main_window"] = {
            "title": "Fenetre principale (tous panneaux)",
            "widgets": all_widgets,
        }
        if do_shots:
            for i, tname in enumerate(tab_names):
                app._goto_tab(i)
                app.update_idletasks()
                if screenshot(app, f"0{i+1}_onglet_{tname.lower()}"):
                    shots.append(f"0{i+1}_onglet_{tname.lower()}.png")
            app._goto_tab(0)

        # ── Wizard (Toplevel separe, 5 etapes) ──
        from src.ui.components.wizard import WizardWindow
        wiz = WizardWindow(app, on_finish=lambda s: None, on_cancel=lambda: None)
        wiz_widgets = []
        for step in range(len(wiz.STEPS)):
            wiz.current_step = step
            wiz._render_step()
            wiz.update_idletasks()
            step_widgets = walk(wiz, f"wizard[step{step}]")
            wiz_widgets.extend(step_widgets)
            if do_shots and step in (0, 1, 4):  # 3 captures representatives
                screenshot(wiz, f"1{step}_wizard_etape{step+1}")
                shots.append(f"1{step}_wizard_etape{step+1}.png")
        inventory["screens"]["wizard"] = {
            "title": "Assistant premier lancement (5 etapes)",
            "widgets": wiz_widgets,
        }
        wiz.destroy()

        # ── Palette de commandes (Toplevel) ──
        from src.ui.components.command_palette import CommandPalette
        pal = CommandPalette(app, [("Action test", lambda: None)])
        pal_widgets = walk(pal, "palette")
        inventory["screens"]["command_palette"] = {
            "title": "Palette de commandes (Ctrl+K)",
            "widgets": pal_widgets,
        }
        pal.destroy()

    finally:
        try:
            app.destroy()
        except Exception:
            pass

    # ── Synthese chiffree ──
    counts = {}
    orphans = []
    disabled = []
    for screen, data in inventory["screens"].items():
        for w in data["widgets"]:
            counts[w["kind"]] = counts.get(w["kind"], 0) + 1
            if w["kind"] in ("button", "tk_button") and not w.get("command_wired"):
                orphans.append(f"{screen}: {w.get('text', '?')} @ {w['path']}")
            if w.get("state") == "disabled":
                disabled.append(f"{screen}: {w.get('text', w['kind'])}")
    total = sum(counts.values())
    inventory["summary"] = {
        "total_interactive": total,
        "by_kind": dict(sorted(counts.items())),
        "buttons_without_command": orphans,
        "disabled_widgets": disabled,
        "screenshots": shots,
    }

    INVENTORY_JSON.write_text(
        json.dumps(inventory, indent=1, ensure_ascii=False), encoding="utf-8")

    print(f"Inventaire : {total} elements interactifs "
          f"({len(inventory['screens'])} ecrans, build {build_s}s)")
    for k, v in sorted(counts.items()):
        print(f"  {k:12s} {v}")
    print(f"Boutons sans commande : {len(orphans)}")
    for o in orphans:
        print(f"  [ORPHELIN] {o}")
    print(f"Widgets desactives : {len(disabled)}")
    print(f"Captures : {len(shots)} -> {SHOTS_DIR.relative_to(ROOT)}")
    print(f"JSON : {INVENTORY_JSON.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
