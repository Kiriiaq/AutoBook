# -*- coding: utf-8 -*-
"""Campagne de validation visuelle (v4b) : produit les PREUVES IMAGES des
points de la matrice jusqu'ici en validation manuelle.

Deux familles de preuves, deposees dans test/screenshots/ :
  2x_*.png : etats IHM captures en conditions reelles (busy, toast, tooltip,
             palette, dialogue, wizard, fenetre 1024x600, bibliotheque peuplee)
  3x_*.png : pages PDF rasterisees (themes, filigrane, reperes pro, typo,
             style photos, glyphes CJK/thai/arabe)

Les verdicts (OK/NOK) sont ensuite portes par inspection visuelle des images
et reportes dans matrice_tests.xlsx (testeur : « Claude (inspection
visuelle IA) »).

NB : ne touche NI a la bibliotheque reelle de l'utilisateur NI a sa config
(bibliotheque temporaire dans un Toplevel, aucune sauvegarde declenchee).
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
TEST_DIR = SCRIPT_DIR.parent
ROOT = TEST_DIR.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

SHOTS = TEST_DIR / "screenshots"
SHOTS.mkdir(exist_ok=True)


def grab(win, name: str, delay: float = 0.35) -> None:
    from PIL import ImageGrab
    win.deiconify()
    win.lift()
    win.attributes("-topmost", True)
    win.focus_force()
    win.update_idletasks()
    win.update()
    time.sleep(delay)
    x, y = win.winfo_rootx(), win.winfo_rooty()
    w, h = win.winfo_width(), win.winfo_height()
    ImageGrab.grab(bbox=(x, y, x + w, y + h)).save(SHOTS / f"{name}.png",
                                                   optimize=True)
    print(f"  [SHOT] {name}.png ({w}x{h})")


def ihm_states() -> None:
    """Etats IHM reels : busy, toast, tooltip, palette, dialogue, wizard,
    1024x600, bibliotheque peuplee."""
    import customtkinter as ctk

    from src.core.project import BookProject, ProjectLibrary
    from src.ui.components.command_palette import CommandPalette
    from src.ui.components.project_library import ProjectLibraryPanel
    from src.ui.components.wizard import WizardWindow
    from src.ui.main_window import AlbumMakerGUI, ModernToolTip

    app = AlbumMakerGUI()
    try:
        nominal = str((TEST_DIR / "inputs" / "input_nominal").resolve())
        app.input_folder.set(nominal)
        app.output_file.set(str(TEST_DIR / "outputs_reels" / "visual_qa.pdf"))
        app.update_idletasks()

        # 20 — Etat busy : Generer remplace par Annuler rouge, boutons proteges
        app._set_busy(True)
        grab(app, "20_etat_busy_footer")
        app._set_busy(False)
        # purge le toast d'annulation eventuel : aucun demande ici

        # 21 — Toast succes visible bas-droite
        app.toasts.success("Projet 'Bangkok 2026' cree avec succes", duration=0)
        grab(app, "21_toast_succes")
        if app.toasts.container is not None:
            app.toasts.container.destroy()
            app.toasts.container = None

        # 22 — Tooltip force (sans timer) sur la case couverture
        tip = ModernToolTip(app.generate_btn,
                            "Genere le PDF complet avec les reglages courants")
        tip._show()
        grab(app, "22_tooltip_generer")
        tip._hide()

        # 23 — Fenetre redimensionnee au minimum supporte (1024x600)
        app.geometry("1024x600")
        app.update_idletasks()
        grab(app, "23_fenetre_1024x600")
        app.geometry("1366x820")
        app.update_idletasks()

        # 24 — Palette de commandes ouverte
        pal = CommandPalette(app, [
            ("Generer l'album courant", lambda: None),
            ("Apercu rapide", lambda: None),
            ("Generer tous les projets prets", lambda: None),
            ("Nouveau projet...", lambda: None),
            ("Ouvrir le dossier de sortie", lambda: None),
        ])
        # La palette s'auto-detruit sur FocusOut : on neutralise ce bind le
        # temps de la seance photo (le comportement lui-meme est teste par
        # T-125 cote logique).
        pal.unbind("<FocusOut>")
        grab(pal, "24_palette_commandes")
        try:
            pal.destroy()
        except Exception:
            pass

        # 25 — Dialogue de saisie inline (preset)
        app._prompt_name_inline(
            "Nouveau preset mise en page",
            "Donne un nom court a ta combinaison (orientation + photos/page).",
            on_validate=lambda n: None)
        # le popup est le dernier Toplevel cree
        popups = [w for w in app.winfo_children()
                  if w.winfo_class() in ("Toplevel", "Ctktoplevel")
                  or "toplevel" in type(w).__name__.lower()]
        if popups:
            grab(popups[-1], "25_dialogue_preset")
            popups[-1].destroy()

        # 26 — Bibliotheque peuplee (3 projets, statuts varies) dans un
        # Toplevel avec une bibliotheque TEMPORAIRE (jamais la vraie)
        import tempfile
        tmp_lib = ProjectLibrary(
            path=Path(tempfile.mkdtemp()) / "lib_visual.json")
        tmp_lib.add(BookProject(name="Bangkok 2026",
                                     source_dir=nominal,
                                     output_path="C:/tmp/bangkok.pdf"))
        p2 = tmp_lib.add(BookProject(name="Mariage Camille"))
        p2.last_status = "done"
        p3 = tmp_lib.add(BookProject(name="Road-trip Ecosse"))
        p3.last_status = "error"
        top = ctk.CTkToplevel(app)
        top.geometry("360x520")
        top.title("Bibliotheque (temoin visuel)")
        panel = ProjectLibraryPanel(top, library=tmp_lib, compact_layout=True)
        panel.pack(fill="both", expand=True)
        panel.refresh()
        grab(top, "26_bibliotheque_3_projets")
        top.destroy()

        # 27/28 — Wizard etapes 3 (format) et 4 (sortie), manquantes de la v4
        wiz = WizardWindow(app, on_finish=lambda s: None, on_cancel=lambda: None)
        wiz.wizard_data["source_dir"] = nominal
        for step, name in [(2, "27_wizard_etape3_format"),
                           (3, "28_wizard_etape4_sortie")]:
            wiz.current_step = step
            wiz._render_step()
            grab(wiz, name)
        wiz.destroy()
    finally:
        app.destroy()


def pdf_evidence() -> None:
    """Genere des PDF cibles puis rasterise les pages probantes en PNG."""
    import fitz

    from src.core.models import Trip
    from src.core.pdf_generator import PDFGenerator

    nominal = TEST_DIR / "inputs" / "input_nominal"
    trip_data = json.loads((nominal / "trip.json").read_text(encoding="utf-8"))

    out_dir = TEST_DIR / "outputs_reels"

    def gen(name: str, steps: int = 1, **kw):
        trip = Trip.from_json(trip_data, input_folder=nominal)
        trip.steps = trip.steps[:steps]
        pdf_path = out_dir / f"visual_{name}.pdf"
        defaults = dict(output=str(pdf_path), input_folder=str(nominal),
                        photos_per_page=2, include_cover=True,
                        page_format="A4", landscape_mode=False)
        defaults.update(kw)
        PDFGenerator(**defaults).generate_pdf(trip)
        return pdf_path

    def rast(pdf_path: Path, page: int, name: str, zoom: float = 1.4):
        doc = fitz.open(pdf_path)
        page_obj = doc[min(page, doc.page_count - 1)]
        pix = page_obj.get_pixmap(matrix=fitz.Matrix(zoom, zoom), alpha=False)
        pix.save(SHOTS / f"{name}.png")
        doc.close()
        print(f"  [PDF ] {name}.png (page {page + 1} de {pdf_path.name})")

    # 30 — T-064 : theme Marine (couleurs bleues attendues)
    p = gen("theme_marine", theme_name="Marine", steps=1)
    rast(p, 0, "30_pdf_theme_marine_cover")
    rast(p, 1, "31_pdf_theme_marine_page")

    # 32 — T-042/T-065 : filigrane CONFIDENTIEL visible en transparence
    p = gen("filigrane", watermark_text="CONFIDENTIEL",
            watermark_opacity=0.4, watermark_font_size=48)
    rast(p, 1, "32_pdf_filigrane")

    # 33 — T-044/T-066/T-067 : reperes coupe + fond perdu + mode livre
    p = gen("pro_print", crop_marks=True, bleed_marks=True, book_mode=True,
            print_margins=True, steps=2)
    rast(p, 1, "33_pdf_reperes_pro_p2")
    rast(p, 2, "34_pdf_reperes_pro_p3")

    # 35 — T-041 : typographie extremes (48/24/14/12)
    p = gen("typo_max", title_font_size=48, subtitle_font_size=24,
            body_font_size=14, caption_font_size=12)
    rast(p, 1, "35_pdf_typo_extremes")

    # 36 — T-043 : style photos (bordure 5px + ombre + rayon 15)
    p = gen("style_photos", photo_border_width=5.0,
            photo_border_color="#8B0000", photo_border_radius=15.0,
            photo_shadow=True)
    rast(p, 2, "36_pdf_style_photos")

    # 37/38/39 — T-071/T-072/T-057 : glyphes japonais / thai / arabe
    for inp, name in [("input_japonais", "37_pdf_glyphes_japonais"),
                      ("input_thai", "38_pdf_glyphes_thai"),
                      ("input_arabe", "39_pdf_glyphes_arabe")]:
        pdf = out_dir / f"{inp}.pdf"
        if pdf.exists():
            rast(pdf, 1, name)

    # 40 — T-054 : caracteres speciaux (accents, emoji, symboles)
    pdf = out_dir / "input_caracteres_speciaux.pdf"
    if pdf.exists():
        rast(pdf, 1, "40_pdf_caracteres_speciaux")
        rast(pdf, 3, "41_pdf_caracteres_speciaux_p4")


if __name__ == "__main__":
    print("— Etats IHM —")
    ihm_states()
    print("— Preuves PDF —")
    pdf_evidence()
    print("Termine :", len(list(SHOTS.glob("2*.png"))) + len(list(SHOTS.glob("3*.png"))),
          "preuves visuelles dans", SHOTS.relative_to(ROOT))
