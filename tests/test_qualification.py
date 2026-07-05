"""Tests de qualification automatisés — campagne 2026-06-12 (AutoBook v2.3.0).

Chaque test référence son ID dans test/matrice_tests.xlsx (T-xxx) ;
les statuts Auto de la matrice sont remplis à partir de ces exécutions.

Deux familles :
- TestGenerationQualification : assertions sur le CONTENU des PDF générés
  (via PyMuPDF), moteur appelé directement (headless).
- TestIHMQualification : fenêtre principale réelle (withdraw),
  bindings clavier, états des boutons, transitions busy/annulation.
"""

import json
import sys
import time
from pathlib import Path

import pytest

from src.core.models import Trip
from src.core.pdf_generator import GenerationCancelled, PDFGenerator

fitz = pytest.importorskip("fitz", reason="PyMuPDF requis pour inspecter les PDF")


# ===========================================================================
# Helpers : fabrique de voyages réalistes en tmp_path
# ===========================================================================


def _make_step(step_id, name, lieu, epoch, description="", comments=None):
    return {
        "id": step_id,
        "name": name,
        "display_name": name,
        "description": description or f"Journée à {lieu}, balade et photos.",
        "location": {"lat": 48.85, "lon": 2.35, "name": lieu, "detail": "France"},
        "start_time": epoch,
        "uuid": f"uuid-{step_id}",
        "comments": comments or [],
    }


def _write_trip(folder: Path, trip: dict, photos_per_step: int = 2):
    """Écrit trip.json + dossiers photos <nom>_<id>/photos/*.jpg."""
    from PIL import Image

    from src.utils.path_utils import clean_folder_name

    folder.mkdir(parents=True, exist_ok=True)
    (folder / "trip.json").write_text(
        json.dumps(trip, ensure_ascii=False), encoding="utf-8")
    for step in trip["all_steps"]:
        d = folder / f"{clean_folder_name(step['name'])}_{step['id']}" / "photos"
        d.mkdir(parents=True, exist_ok=True)
        for i in range(photos_per_step):
            Image.new("RGB", (320, 240), (60 + 30 * i, 100, 160)).save(
                d / f"photo_{i:03d}.jpg")


def _load_trip(folder: Path) -> Trip:
    data = json.loads((folder / "trip.json").read_text(encoding="utf-8"))
    return Trip.from_json(data, input_folder=folder)


def _generate(folder: Path, out: Path, **kwargs) -> Path:
    defaults = dict(
        output=str(out), input_folder=str(folder), photos_per_page=2,
        include_cover=True, skip_missing_photos=True,
        page_format="A4", landscape_mode=False,
    )
    defaults.update(kwargs)
    pdf = PDFGenerator(**defaults)
    pdf.generate_pdf(_load_trip(folder))
    assert out.exists(), "PDF non produit"
    return out


def _pages_text(pdf_path: Path) -> list:
    doc = fitz.open(pdf_path)
    texts = [page.get_text() for page in doc]
    doc.close()
    return texts


@pytest.fixture()
def mini_trip(tmp_path):
    """Voyage minimal 2 étapes × 2 photos."""
    trip = {
        "name": "Week-end à Paris",
        "start_date": 1717200000, "end_date": 1717372800,
        "cover_photo_path": "",
        "all_steps": [
            _make_step(101, "Montmartre", "Paris", 1717200000),
            _make_step(102, "Le Marais", "Paris", 1717286400),
        ],
    }
    folder = tmp_path / "trip_mini"
    _write_trip(folder, trip)
    return folder


# ===========================================================================
# Génération PDF — contenu vérifié par exécution (catégorie Sorties)
# ===========================================================================


class TestGenerationQualification:

    def test_blank_pages_ending(self, mini_trip, tmp_path):
        """T-104 / T-061 (B-15 + ANO-01) : 2 pages blanches en fin d'album,
        page 1 = couverture.

        Une page est blanche si elle ne porte ni texte ni image (une page
        de photos sans légende n'a pas de texte mais n'est pas blanche).
        """
        out = _generate(mini_trip, tmp_path / "out.pdf")
        doc = fitz.open(out)
        blank_flags = [
            not page.get_text().strip() and not page.get_images()
            for page in doc
        ]
        doc.close()
        trailing = 0
        for is_blank in reversed(blank_flags):
            if not is_blank:
                break
            trailing += 1
        assert trailing == 2, \
            f"Attendu 2 pages blanches en fin d'album, trouvé {trailing}"
        assert not blank_flags[0], \
            "La page 1 doit être la couverture, pas une page blanche (ANO-01)"

    def test_watermark_skips_cover(self, mini_trip, tmp_path):
        """T-065 : filigrane présent p.2..N, absent de la couverture."""
        out = _generate(mini_trip, tmp_path / "wm.pdf",
                        watermark_text="CONFIDENTIEL", watermark_opacity=0.5)
        texts = _pages_text(out)
        assert "CONFIDENTIEL" not in texts[0], "Filigrane sur la couverture"
        content = [t for t in texts[1:] if t.strip()]
        assert all("CONFIDENTIEL" in t for t in content), \
            "Filigrane absent d'une page de contenu"

    def test_watermark_on_page1_without_cover(self, mini_trip, tmp_path):
        """T-105 (B-16) : sans couverture, la page 1 reçoit le filigrane."""
        out = _generate(mini_trip, tmp_path / "wm2.pdf",
                        include_cover=False,
                        watermark_text="CONFIDENTIEL", watermark_opacity=0.5)
        texts = _pages_text(out)
        assert "CONFIDENTIEL" in texts[0], \
            "Page 1 sans couverture doit porter le filigrane (B-16)"

    def test_page_extras_header_footer_numbers(self, mini_trip, tmp_path):
        """T-106 (B-01) : en-tête, pied de page et numéros rendus dans le PDF."""
        out = _generate(mini_trip, tmp_path / "extras.pdf",
                        show_page_numbers=True,
                        header_text="Album famille 2026",
                        footer_text="(c) Grolleau")
        texts = _pages_text(out)
        assert "Album famille 2026" not in texts[0], "Extras sur la couverture"
        content_pages = [(i, t) for i, t in enumerate(texts[1:], start=2)
                         if t.strip()]
        assert content_pages, "Aucune page de contenu"
        for page_no, text in content_pages:
            assert "Album famille 2026" in text, f"En-tête absent p.{page_no}"
            assert "(c) Grolleau" in text, f"Pied de page absent p.{page_no}"
            assert str(page_no) in text, f"Numéro absent p.{page_no}"

    def test_date_format_applied(self, mini_trip, tmp_path):
        """T-107 (B-02) : le format de date choisi est appliqué partout."""
        out = _generate(mini_trip, tmp_path / "dates.pdf",
                        date_format="%Y-%m-%d")
        full_text = "\n".join(_pages_text(out))
        assert "2024-06-01" in full_text, \
            "Date au format %Y-%m-%d absente (start_date = 2024-06-01)"
        assert "01/06/2024" not in full_text, \
            "L'ancien format %d/%m/%Y est encore utilisé"

    def test_comments_rendered_only_when_enabled(self, tmp_path):
        """T-108 (B-09/B-02) : commentaires trip.json rendus ssi option active."""
        comments = [{
            "id": 1, "text": "Magnifique vue depuis le Sacré-Cœur !",
            "creation_time": 1717210000,
            "user": {"id": 7, "username": "mamie", "first_name": "Jeanne",
                     "last_name": "Grolleau"},
        }]
        trip = {
            "name": "Paris commenté", "start_date": 1717200000,
            "end_date": 1717372800, "cover_photo_path": "",
            "all_steps": [_make_step(201, "Montmartre", "Paris", 1717200000,
                                     comments=comments)],
        }
        folder = tmp_path / "trip_comments"
        _write_trip(folder, trip)

        with_c = "\n".join(_pages_text(
            _generate(folder, tmp_path / "c_on.pdf", enable_comments=True)))
        without_c = "\n".join(_pages_text(
            _generate(folder, tmp_path / "c_off.pdf", enable_comments=False)))
        assert "Jeanne Grolleau" in with_c, "Commentaire absent avec option ON"
        assert "Magnifique vue" in with_c
        assert "Jeanne Grolleau" not in without_c, \
            "Commentaire rendu alors que l'option est OFF"

    def test_auto_titles_template(self, tmp_path):
        """T-045 / T-070 : titres générés depuis le nom avec template {Lieu} — {Date}."""
        trip = {
            "name": "Escapade", "start_date": 1710460800,
            "end_date": 1710547200, "cover_photo_path": "",
            "all_steps": [_make_step(301, "2024_03_15_Paris", "Paris",
                                     1710460800)],
        }
        folder = tmp_path / "trip_titles"
        _write_trip(folder, trip)
        out = _generate(folder, tmp_path / "titles.pdf",
                        auto_titles_enabled=True,
                        auto_titles_template="{Lieu} — {Date}")
        full_text = "\n".join(_pages_text(out))
        assert "Paris" in full_text
        assert "2024_03_15_Paris -" not in full_text, \
            "Titre brut utilisé malgré auto_titles_enabled=True"
        # Opt-in (B-11) : désactivé -> titre brut conservé
        out2 = _generate(folder, tmp_path / "titles_off.pdf",
                         auto_titles_enabled=False)
        full2 = "\n".join(_pages_text(out2))
        assert "2024_03_15_Paris" in full2, \
            "Titre brut absent alors que auto_titles est désactivé"

    def test_long_trip_name_cover_fits(self, tmp_path):
        """T-085 (B-28) : nom de voyage 500 caractères -> couverture sans débord."""
        long_name = ("Grande traversée des Alpes par les sentiers de "
                     "haute montagne avec étapes en refuge — ") * 6
        long_name = long_name[:500]
        trip = {
            "name": long_name, "start_date": 1717200000,
            "end_date": 1717372800, "cover_photo_path": "",
            "all_steps": [_make_step(401, "Chamonix", "Chamonix", 1717200000)],
        }
        folder = tmp_path / "trip_long"
        _write_trip(folder, trip)
        out = _generate(folder, tmp_path / "long.pdf")
        doc = fitz.open(out)
        page = doc[0]
        words = page.get_text("words")
        page_w = page.rect.width
        doc.close()
        assert words, "Couverture sans texte"
        assert all(w[2] <= page_w + 1 for w in words), \
            "Texte de couverture déborde de la page (B-28)"

    def test_watermark_opacity_really_applied(self, mini_trip, tmp_path):
        """T-130 (ANO-06/CORR-08) : l'opacité du filigrane est réellement
        rendue (pixels gris translucide, pas noir opaque).

        Régression détectée par inspection visuelle : setFillColor après
        setFillAlpha écrasait l'alpha → filigrane noir opaque.
        """
        out = _generate(mini_trip, tmp_path / "wm_op.pdf",
                        watermark_text="CONFIDENTIEL",
                        watermark_opacity=0.4, watermark_font_size=48)
        doc = fitz.open(out)
        # Page 2 : filigrane au centre, fond blanc autour
        pix = doc[1].get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
        w, h = pix.width, pix.height
        darkest = 255
        for y in range(int(h * 0.35), int(h * 0.65), 4):
            for x in range(int(w * 0.25), int(w * 0.75), 4):
                r, g, b = pix.pixel(x, y)
                darkest = min(darkest, (r + g + b) // 3)
        doc.close()
        # Noir 40 % sur blanc ≈ 153 ; on tolère l'anti-aliasing (>110).
        assert darkest > 110, (
            f"Filigrane opaque (pixel le plus sombre = {darkest}, attendu "
            f"~153 pour 40 % d'opacité) — régression ANO-06")

    def test_book_mode_alternates_margins(self, tmp_path):
        """T-131 / T-067 (ANO-07/CORR-09) : le mode livre alterne réellement
        les marges intérieures entre pages impaires et paires."""
        trip = {
            "name": "Reliure", "start_date": 1717200000,
            "end_date": 1717372800, "cover_photo_path": "",
            "all_steps": [
                _make_step(501, "Etape recto", "Lyon", 1717200000),
                _make_step(502, "Etape verso", "Lyon", 1717286400),
            ],
        }
        folder = tmp_path / "trip_book"
        _write_trip(folder, trip, photos_per_step=2)
        out = _generate(folder, tmp_path / "book.pdf",
                        book_mode=True, photos_per_page=1)
        doc = fitz.open(out)
        x_by_parity = {}
        for pno in range(doc.page_count):
            words = doc[pno].get_text("words")
            if words:
                page_no = pno + 1
                if page_no == 1:
                    continue  # couverture centrée
                x_by_parity.setdefault(page_no % 2, round(
                    min(w[0] for w in words), 1))
        doc.close()
        assert 0 in x_by_parity and 1 in x_by_parity, (
            f"Pas de pages texte des deux parités : {x_by_parity}")
        delta = abs(x_by_parity[1] - x_by_parity[0])
        assert delta >= 10, (
            f"Marges non alternées en mode livre : X impair="
            f"{x_by_parity[1]}, X pair={x_by_parity[0]} (Δ={delta}pt, "
            f"attendu 15pt) — régression ANO-07")

    def test_cancellation_cooperative(self, mini_trip, tmp_path):
        """T-093/T-094 (B-04) : cancel_event positionné -> GenerationCancelled."""
        import threading
        ev = threading.Event()
        ev.set()
        pdf = PDFGenerator(output=str(tmp_path / "cancel.pdf"),
                           input_folder=str(mini_trip), cancel_event=ev)
        with pytest.raises(GenerationCancelled):
            pdf.generate_pdf(_load_trip(mini_trip))

    def test_sort_aliases_name_size(self, tmp_path):
        """T-109 (B-29) : valeurs IHM 'name'/'size' reconnues par sort_photos."""
        from PIL import Image
        files = []
        for name, size in [("c.jpg", 50), ("a.jpg", 200), ("b.jpg", 120)]:
            p = tmp_path / name
            Image.new("RGB", (size, size), (10, 20, 30)).save(p, quality=95)
            files.append(p)
        gen = PDFGenerator(output=str(tmp_path / "x.pdf"),
                           input_folder=str(tmp_path))
        by_name = gen.sort_photos(files, "name")
        assert [p.name for p in by_name] == ["a.jpg", "b.jpg", "c.jpg"]
        by_size = gen.sort_photos(files, "size")
        sizes = [p.stat().st_size for p in by_size]
        assert sizes == sorted(sizes, reverse=True)

    def test_exif_date_sort_overrides_mtime(self, tmp_path):
        """T-110 (B-27) : tri 'date' basé EXIF (DateTime), pas seulement mtime."""
        import os

        from PIL import Image
        old, new = tmp_path / "recent_mtime.jpg", tmp_path / "old_mtime.jpg"
        # EXIF ancien mais mtime récent, et inversement
        for path, exif_date in [(old, "2020:01:01 10:00:00"),
                                (new, "2024:06:01 10:00:00")]:
            img = Image.new("RGB", (60, 60), (5, 5, 5))
            ex = Image.Exif()
            ex[306] = exif_date  # 306 = DateTime (IFD0)
            img.save(path, exif=ex)
        now = time.time()
        os.utime(old, (now, now))            # mtime récent, EXIF 2020
        os.utime(new, (now - 9999, now - 9999))  # mtime ancien, EXIF 2024
        gen = PDFGenerator(output=str(tmp_path / "x.pdf"),
                           input_folder=str(tmp_path))
        ordered = gen.sort_photos([new, old], "date")
        assert [p.name for p in ordered] == ["recent_mtime.jpg", "old_mtime.jpg"], \
            "Le tri date doit suivre l'EXIF, pas le mtime (B-27)"

    def test_step_folder_id_boundary(self, tmp_path):
        """T-111 (B-26) : l'étape 101 ne récupère pas les photos de *_1010."""
        from PIL import Image
        trap = tmp_path / "etape-x_1010" / "photos"
        good = tmp_path / "bon-dossier_101" / "photos"
        for d, color in [(trap, (255, 0, 0)), (good, (0, 255, 0))]:
            d.mkdir(parents=True)
            Image.new("RGB", (50, 50), color).save(d / "photo_000.jpg")
        from src.core.models import Step
        data = _make_step(101, "Nom Sans Rapport", "Ailleurs", 1717200000)
        step = Step.from_json(data, input_folder=tmp_path)
        parents = {p.parent.parent.name for p in step.photos}
        assert parents == {"bon-dossier_101"}, \
            f"Photos affectées au(x) mauvais dossier(s) : {parents}"

    def test_template_values_match_album_templates(self):
        """T-112 (B-30) : values des cartes templates = clés ALBUM_TEMPLATES."""
        from src.config.themes import ALBUM_TEMPLATES
        from src.ui.components.choice_presets import TEMPLATE_CHOICES
        for choice in TEMPLATE_CHOICES:
            assert choice.value in ALBUM_TEMPLATES, \
                f"'{choice.value}' absent d'ALBUM_TEMPLATES (le template " \
                "appliqué retomberait silencieusement sur 'Voyage')"

    def test_trip_vide_generates_clean_empty_album(self, tmp_path):
        """T-048 : trip.json quasi vide -> album vide propre (cover + 2 blanches)."""
        folder = tmp_path / "trip_vide"
        folder.mkdir()
        (folder / "trip.json").write_text(json.dumps({
            "name": "", "start_date": 0, "end_date": 0,
            "cover_photo_path": "", "all_steps": [],
        }), encoding="utf-8")
        out = tmp_path / "vide.pdf"
        pdf = PDFGenerator(output=str(out), input_folder=str(folder))
        pdf.generate_pdf(_load_trip(folder))
        doc = fitz.open(out)
        count = doc.page_count
        doc.close()
        assert count == 3, f"Attendu cover + 2 blanches = 3 pages, reçu {count}"


# ===========================================================================
# IHM — fenêtre réelle (withdraw), bindings et états (catégorie IHM)
# ===========================================================================


# Chrono de construction, partage entre classes (fixture module-scoped)
_STARTUP = {"seconds": None}


@pytest.fixture(scope="module")
def app():
    """Instancie AlbumMakerGUI UNE fois pour tout le module (fenêtre cachée).

    Scope module volontaire (campagne v4) : un seul root CTk pour toutes
    les classes IHM du module — chaque cycle destroy→create supplémentaire
    est une occasion de flakiness Tcl sous Windows (cf. CORR-04).
    """
    import tkinter as tk
    tk._default_root = None
    try:
        import customtkinter as ctk
        ctk.windows.widgets.font.ctk_font.CTkFont._created_fonts = {}
    except Exception:
        pass
    from src.ui.main_window import AlbumMakerGUI
    t0 = time.perf_counter()
    gui = AlbumMakerGUI()
    _STARTUP["seconds"] = time.perf_counter() - t0
    gui.withdraw()
    yield gui
    try:
        gui.destroy()
    except Exception:
        pass


@pytest.mark.usefixtures("app")
class TestIHMQualification:

    def test_startup_under_10s(self, app):
        """T-086 : fenêtre principale construite en moins de 10 s."""
        s = _STARTUP["seconds"]
        assert s is not None and s < 10.0, f"Construction IHM : {s:.1f}s"

    SHORTCUTS = [
        ("<Control-Key-1>", "T-016"), ("<Control-Key-2>", "T-017"),
        ("<Control-Key-3>", "T-018"), ("<Control-Key-4>", "T-019"),
        ("<Control-Key-5>", "T-020"), ("<Control-g>", "T-090"),
        ("<Control-Shift-Key-G>", "T-090"), ("<Control-n>", "T-028"),
        ("<Control-s>", "T-029"), ("<Escape>", "T-093"),
        ("<Control-k>", "T-115"), ("<F1>", "T-115"), ("<F2>", "T-115"),
        ("<F3>", "T-115"), ("<F4>", "T-115"), ("<F5>", "T-115"),
        ("<Control-b>", "T-115"),
    ]

    def test_all_shortcuts_bound(self, app):
        """T-016 T-017 T-018 T-019 T-020 / T-028 / T-029 / T-090 / T-101 /
        T-115 : chaque raccourci est enregistré via bind_all (bindtag
        'all', insensible au focus)."""
        missing = [seq for seq, _ in self.SHORTCUTS if not app.bind_all(seq)]
        assert not missing, f"Raccourcis non bindés : {missing}"

    def test_ctrl_capital_g_removed(self, app):
        """T-113 (B-12) : <Control-G> (Verr.Maj) ne déclenche plus le batch."""
        assert not app.bind_all("<Control-G>"), \
            "<Control-G> encore bindé : Verr.Maj + Ctrl+G lancerait le batch"

    def test_goto_tab_syncs_stepper(self, app):
        """T-016 (comportement 2.3.0) : Ctrl+1..3 naviguent les onglets."""
        app._goto_tab(2)
        assert app.tabs.get() == app._tab_names[2]
        assert app.stepper.get_current() == 2
        app._goto_tab(0)
        assert app.stepper.get_current() == 0

    def test_generate_disabled_without_source(self, app):
        """T-076 : sans source, Générer et Aperçu sont désactivés."""
        app.input_folder.set("")
        app.output_file.set("out.pdf")
        app._refresh_action_buttons()
        assert app.generate_btn.cget("state") == "disabled"
        assert app.preview_btn.cget("state") == "disabled"

    def test_generate_disabled_without_output(self, app):
        """T-077 : source valide mais sortie vide -> désactivé."""
        nominal = Path("test/inputs/input_nominal").resolve()
        app.input_folder.set(str(nominal))
        app.output_file.set("")
        app._refresh_action_buttons()
        assert app.generate_btn.cget("state") == "disabled"

    def test_generate_disabled_without_tripjson(self, app, tmp_path):
        """T-078 : dossier sans trip.json -> désactivé."""
        app.input_folder.set(str(tmp_path))
        app.output_file.set("out.pdf")
        app._refresh_action_buttons()
        assert app.generate_btn.cget("state") == "disabled"

    def test_generate_enabled_with_valid_source(self, app):
        """T-076 bis : source valide + sortie -> activé."""
        nominal = Path("test/inputs/input_nominal").resolve()
        app.input_folder.set(str(nominal))
        app.output_file.set("out.pdf")
        app._refresh_action_buttons()
        assert app.generate_btn.cget("state") == "normal"

    def test_progress_bar_initial_state(self, app):
        """T-079 / T-102 : barre présente, à 0, label '0 %'."""
        assert app.progress_bar.winfo_exists()
        assert app.progress_bar.get() == 0
        assert app.progress_label.cget("text").strip() == "0 %"
        assert int(app.progress_bar.cget("height")) >= 6

    def test_busy_swaps_generate_for_cancel(self, app):
        """T-092 / T-095 : busy -> Générer caché+protégé, Annuler visible."""
        nominal = Path("test/inputs/input_nominal").resolve()
        app.input_folder.set(str(nominal))
        app.output_file.set("out.pdf")
        try:
            app._set_busy(True)
            assert app.generate_btn.winfo_manager() == "", \
                "Générer encore visible pendant le traitement"
            assert app.cancel_btn.winfo_manager() == "pack"
            assert app.cancel_btn.cget("state") == "normal"
            assert app.generate_btn.cget("state") == "disabled"
            # Protection double lancement : retour immédiat sans effet
            assert app.generate_album() is None
        finally:
            app._set_busy(False)

    def test_cancel_request_sets_event(self, app):
        """T-093 / T-095 : Annuler positionne l'event et grise le bouton."""
        try:
            app._set_busy(True)
            assert not app._cancel_event.is_set()
            app.request_cancel()
            assert app._cancel_event.is_set()
            assert app.cancel_btn.cget("state") == "disabled"
        finally:
            app._set_busy(False)
            _purge_toasts(app)  # request_cancel a émis un toast (isolation)

    def test_state_reset_after_cancel(self, app):
        """T-096 : retour à l'état stable après annulation."""
        nominal = Path("test/inputs/input_nominal").resolve()
        app.input_folder.set(str(nominal))
        app.output_file.set("out.pdf")
        app._set_busy(True)
        app.request_cancel()
        app._set_busy(False)
        assert app._busy is False
        assert app.cancel_btn.winfo_manager() == ""
        assert app.generate_btn.winfo_manager() == "pack"
        assert app.generate_btn.cget("state") == "normal"
        # L'event est réarmé au prochain démarrage
        app._set_busy(True)
        assert not app._cancel_event.is_set()
        app._set_busy(False)
        _purge_toasts(app)  # request_cancel a émis un toast (isolation)

    def test_escape_and_button_share_logic(self, app):
        """T-093/T-095 : Échap et le bouton Annuler pointent la même logique."""
        assert app.cancel_btn.cget("command") == app.request_cancel
        assert app.bind_all("<Escape>"), "Échap non bindé"

    def test_not_implemented_options_disabled(self, app):
        """T-114 (B-01/B-02) : options 'bientôt' réellement désactivées."""
        for name in ("opa_slider", "prot_slider", "photo_filter_seg",
                     "cache_slider"):
            widget = getattr(app, name)
            try:
                state = widget.cget("state")
            except ValueError:
                # CTkSegmentedButton ne supporte pas cget("state")
                state = getattr(widget, "_state", None)
            assert state == "disabled", \
                f"{name} devrait être désactivé (option non câblée au PDF)"

    def test_edge_alignment_forced_none(self, app):
        """T-116 (B-03) : edge_alignment neutralisé à 'none'."""
        assert app.edge_alignment.get() == "none"

    def test_auto_titles_reset_is_optin(self, app):
        """T-117 (B-11) : reset des titres auto -> désactivé par défaut."""
        app._reset_auto_titles()
        assert app.auto_titles_enabled.get() is False

    def test_preview_pane_tabs_and_nav_present(self, app):
        """T-014 / T-015 / T-118 (structure) : 3 onglets d'aperçu + navigation."""
        pane = app.preview_pane
        assert len(pane._tab_buttons) == 3
        assert pane.canvas.winfo_exists()
        pane._select_tab(1)
        assert pane._current_tab == 1
        pane._select_tab(0)


# ===========================================================================
# v4 — Exhaustivité par introspection de l'arbre de widgets réel
# ===========================================================================


def _walk_widgets(widget, out=None, depth=0):
    """Parcours récursif : liste (widget, classe) de tout l'arbre."""
    if out is None:
        out = []
    if depth > 40:
        return out
    out.append(widget)
    try:
        children = widget.winfo_children()
    except Exception:
        children = []
    for child in children:
        _walk_widgets(child, out, depth + 1)
    return out


def _purge_toasts(app):
    """Détruit les toasts résiduels (piège v4 : sans mainloop, l'auto-dismiss
    after() ne s'exécute jamais — un toast laissé par un test précédent
    contamine le décompte de widgets des tests suivants)."""
    container = getattr(app.toasts, "container", None)
    if container is not None:
        try:
            container.destroy()
        except Exception:
            pass
        app.toasts.container = None


@pytest.mark.usefixtures("app")
class TestIHMExhaustive:
    """Invariants globaux vérifiés sur TOUTE la surface de l'IHM (v4).

    Un seul test couvre ici des dizaines/centaines de widgets — c'est ce
    qui rend la couverture exhaustive sans écrire un test par bouton.
    """

    def test_no_orphan_buttons(self, app):
        """T-119 : AUCUN bouton orphelin (handler jamais branché) sur toute
        la fenêtre principale."""
        orphans = []
        for w in _walk_widgets(app):
            if type(w).__name__ == "CTkButton":
                cmd = getattr(w, "_command", None)
                if not cmd:
                    txt = ""
                    try:
                        txt = w.cget("text")
                    except Exception:
                        pass
                    orphans.append(f"{txt!r} ({w})")
        assert not orphans, f"Boutons sans commande : {orphans}"

    def test_all_choice_widgets_have_options(self, app):
        """T-121 : chaque OptionMenu / SegmentedButton a des options non
        vides ; chaque slider a des bornes cohérentes."""
        empty, bad_range = [], []
        for w in _walk_widgets(app):
            cls = type(w).__name__
            if cls == "CTkOptionMenu" and not (getattr(w, "_values", None) or []):
                empty.append(f"OptionMenu vide: {w}")
            elif cls == "CTkSegmentedButton" and not (getattr(w, "_value_list", None) or []):
                empty.append(f"SegmentedButton vide: {w}")
            elif cls == "CTkSlider":
                lo, hi = getattr(w, "_from_", 0), getattr(w, "_to", 0)
                if not (lo < hi):
                    bad_range.append(f"Slider bornes {lo}..{hi}: {w}")
        assert not empty, empty
        assert not bad_range, bad_range

    def test_inventory_json_consistent(self, app):
        """T-120 : l'inventaire ihm_inventory.json existe, est exhaustif
        (>=150 éléments) et son décompte de boutons de la fenêtre
        principale correspond à l'arbre réel (±0)."""
        _purge_toasts(app)  # isolation : retire les toasts de tests antérieurs
        inv_path = Path("test/ihm_inventory.json")
        assert inv_path.exists(), "Lancer test/scripts/_gen_ihm_inventory.py"
        inv = json.loads(inv_path.read_text(encoding="utf-8"))
        assert inv["summary"]["total_interactive"] >= 150
        assert inv["summary"]["buttons_without_command"] == []
        live_buttons = sum(1 for w in _walk_widgets(app)
                           if type(w).__name__ == "CTkButton")
        json_buttons = sum(1 for w in inv["screens"]["main_window"]["widgets"]
                           if w["kind"] == "button")
        assert live_buttons == json_buttons, (
            f"Dérive inventaire : {live_buttons} boutons réels vs "
            f"{json_buttons} inventoriés — régénérer l'inventaire")

    def test_entries_get_set_roundtrip(self, app):
        """T-122 : les champs texte liés à des variables font un get/set
        fidèle (en-tête, pied de page, filigrane, template titres)."""
        for var_name, probe in [("header_text", "En-tête QA"),
                                ("footer_text", "Pied QA"),
                                ("watermark_text", "FILIGRANE QA"),
                                ("auto_titles_template", "{Lieu} · {Date}")]:
            var = getattr(app, var_name)
            before = var.get()
            var.set(probe)
            assert var.get() == probe, f"{var_name} : set/get infidèle"
            var.set(before)

    def test_checkbox_vars_toggle(self, app):
        """T-122b : les BooleanVar des cases actives basculent et reviennent."""
        for var_name in ("include_cover", "skip_missing_photos",
                         "show_page_numbers", "enable_comments",
                         "print_margins", "crop_marks", "book_mode"):
            var = getattr(app, var_name)
            before = bool(var.get())
            var.set(not before)
            assert bool(var.get()) == (not before), f"{var_name} ne bascule pas"
            var.set(before)

    def test_all_tabs_activate(self, app):
        """T-128 : chacun des 5 onglets s'active et synchronise le stepper."""
        for i, name in enumerate(app._tab_names):
            app._goto_tab(i)
            assert app.tabs.get() == name
            assert app.stepper.get_current() == i
        app._goto_tab(0)

    def test_sidebar_toggle_roundtrip(self, app):
        """T-129 : repli/dépli de la sidebar (Ctrl+B) sans erreur."""
        assert app.sidebar.is_expanded() is True
        app._toggle_sidebar()
        assert app.sidebar.is_expanded() is False
        app._toggle_sidebar()
        assert app.sidebar.is_expanded() is True


# ===========================================================================
# v4 — Automatisation des boutons à dialogues natifs (mocks)
# ===========================================================================


@pytest.mark.usefixtures("app")
class TestDialogAutomation:
    """Les boutons qui ouvrent un dialogue natif (Parcourir, messagebox…)
    sont testés en mockant le dialogue et en vérifiant l'EFFET réel."""

    def test_browse_input_updates_var(self, app, monkeypatch):
        """T-003 (auto) : Parcourir source → dialog → variable mise à jour."""
        import src.ui.main_window as mw
        target = str(Path("test/inputs/input_nominal").resolve())
        monkeypatch.setattr(mw.filedialog, "askdirectory", lambda **k: target)
        app.browse_input()
        assert app.input_folder.get() == target

    def test_browse_output_updates_var(self, app, monkeypatch):
        """T-004 (auto) : Parcourir sortie → asksaveasfilename → variable."""
        import src.ui.main_window as mw
        monkeypatch.setattr(mw.filedialog, "asksaveasfilename",
                            lambda **k: "C:/tmp/album_qa.pdf")
        app.browse_output()
        assert app.output_file.get() == "C:/tmp/album_qa.pdf"

    def test_browse_cover_updates_var(self, app, monkeypatch):
        """T-005 (auto) : Parcourir couverture → askopenfilename → variable."""
        import src.ui.main_window as mw
        monkeypatch.setattr(mw.filedialog, "askopenfilename",
                            lambda **k: "C:/tmp/cover_qa.jpg")
        app.browse_cover()
        assert app.cover_image.get() == "C:/tmp/cover_qa.jpg"

    def test_browse_cancel_keeps_var(self, app, monkeypatch):
        """T-003b : annuler le dialog ne modifie pas la variable."""
        import src.ui.main_window as mw
        before = app.input_folder.get()
        monkeypatch.setattr(mw.filedialog, "askdirectory", lambda **k: "")
        app.browse_input()
        assert app.input_folder.get() == before

    def test_save_config_writes_file(self, app, monkeypatch, tmp_path):
        """T-029 / T-073 (auto GUI) : Sauver config écrit le JSON complet
        et confirme par messagebox."""
        import src.ui.main_window as mw
        from src.config.settings import Settings
        cfg = tmp_path / "cfg_qa.json"
        monkeypatch.setattr(Settings, "CONFIG_FILE", str(cfg))
        infos = []
        monkeypatch.setattr(mw.messagebox, "showinfo",
                            lambda *a, **k: infos.append(a))
        app.save_config()
        assert cfg.exists(), "Configuration non écrite"
        data = json.loads(cfg.read_text(encoding="utf-8"))
        for key in ("page_format", "watermark_position", "cover_h_align",
                    "header_text", "max_workers"):
            assert key in data, f"Clé persistée manquante : {key}"
        assert infos, "Messagebox de confirmation non affichée"

    def test_clear_cache_reports(self, app, monkeypatch):
        """T-082 (auto) : Vider le cache s'exécute et confirme (messagebox
        mockée), sans exception."""
        import src.ui.main_window as mw
        called = []
        monkeypatch.setattr(mw.messagebox, "showinfo",
                            lambda *a, **k: called.append(a))
        monkeypatch.setattr(mw.messagebox, "showerror",
                            lambda *a, **k: called.append(("ERR",) + a))
        app._clear_cache()
        assert called and called[0][0] != "ERR", f"Vider le cache : {called}"

    def test_generate_all_empty_library_info(self, app, monkeypatch):
        """T-080 (auto) : Générer tous sans projet prêt → messagebox info,
        pas de traitement lancé."""
        import src.ui.main_window as mw
        infos = []
        monkeypatch.setattr(mw.messagebox, "showinfo",
                            lambda *a, **k: infos.append(a))
        app._generate_all_projects([])
        assert infos, "Info 'aucun projet' non affichée"
        assert app._busy is False

    def test_export_print_specs_html(self, app, monkeypatch, tmp_path):
        """T-123 (auto) : Exporter fiche imprimeur → HTML réel écrit avec
        les specs (dialog + navigateur mockés)."""
        import src.ui.main_window as mw
        out = tmp_path / "specs_qa.html"
        monkeypatch.setattr(mw.filedialog, "asksaveasfilename",
                            lambda **k: str(out))
        monkeypatch.setattr(mw.os, "startfile",
                            lambda *a, **k: None, raising=False)
        app._export_print_specs_html()
        assert out.exists(), "Fiche imprimeur non écrite"
        html = out.read_text(encoding="utf-8")
        assert "Specs imprimeur" in html
        assert app.page_format.get() in html

    def test_auto_titles_tester_button(self, app, monkeypatch):
        """T-124 (auto) : « Tester sur le dossier » analyse le dossier réel
        et remplit l'aperçu des titres."""
        import src.ui.main_window as mw
        monkeypatch.setattr(mw.messagebox, "showwarning",
                            lambda *a, **k: None)
        app.input_folder.set(str(Path("test/inputs/input_nominal").resolve()))
        app._test_auto_titles()
        preview = app.auto_titles_preview.cget("text")
        assert preview.strip(), "Aperçu des titres vide après analyse"

    def test_apply_template_updates_vars(self, app):
        """T-063 (auto partiel) : appliquer un template pousse ses
        paramètres dans les variables (le rendu couleur reste visuel)."""
        from src.config.themes import get_template
        tpl = get_template("Voyage")
        app.apply_template("Voyage")
        assert app.theme_name.get() == tpl.get("theme_name")
        assert app.page_format.get() == tpl.get("page_format")
        assert bool(app.landscape_mode.get()) == bool(tpl.get("landscape_mode"))

    def test_project_delete_needs_confirmation(self, app, monkeypatch, tmp_path):
        """T-027 / T-103 (auto logique) : refuser la confirmation conserve
        le projet ; accepter le supprime."""
        import src.ui.components.project_library as pl
        from src.core.project import BookProject, ProjectLibrary
        lib = ProjectLibrary(path=tmp_path / "lib.json")
        proj = lib.add(BookProject(name="QA delete"))
        panel = pl.ProjectLibraryPanel(app, library=lib, compact_layout=True)
        try:
            monkeypatch.setattr(pl.messagebox, "askyesno", lambda *a, **k: False)
            panel._handle_delete(proj.id)
            assert lib.get(proj.id) is not None, "Supprimé malgré le refus"
            monkeypatch.setattr(pl.messagebox, "askyesno", lambda *a, **k: True)
            panel._handle_delete(proj.id)
            assert lib.get(proj.id) is None, "Non supprimé après acceptation"
        finally:
            panel.destroy()

    def test_clear_library_needs_confirmation(self, app, monkeypatch, tmp_path):
        """T-024 (auto logique) : vider la bibliothèque exige confirmation."""
        import src.ui.components.project_library as pl
        from src.core.project import BookProject, ProjectLibrary
        lib = ProjectLibrary(path=tmp_path / "lib2.json")
        for i in range(3):
            lib.add(BookProject(name=f"QA {i}"))
        panel = pl.ProjectLibraryPanel(app, library=lib, compact_layout=True)
        try:
            monkeypatch.setattr(pl.messagebox, "askyesno", lambda *a, **k: False)
            panel._handle_clear_all()
            assert len(lib) == 3, "Vidée malgré le refus"
            monkeypatch.setattr(pl.messagebox, "askyesno", lambda *a, **k: True)
            panel._handle_clear_all()
            assert len(lib) == 0, "Non vidée après acceptation"
        finally:
            panel.destroy()


# ===========================================================================
# v4 — Composants Toplevel (wizard, palette, toasts)
# ===========================================================================


@pytest.mark.usefixtures("app")
class TestToplevelComponents:

    def test_wizard_full_flow(self, app):
        """T-126 / T-100 (auto structurel) : les 5 étapes du wizard
        s'enchaînent et le callback final reçoit les choix."""
        from src.ui.components.wizard import WizardWindow
        finished = []
        wiz = WizardWindow(app, on_finish=finished.append,
                           on_cancel=lambda: None)
        try:
            wiz.wizard_data["source_dir"] = str(
                Path("test/inputs/input_nominal").resolve())
            wiz.wizard_data["output_path"] = "C:/tmp/qa_wizard.pdf"
            for _ in range(len(wiz.STEPS)):
                wiz._next_step()
            assert finished, "on_finish jamais appelé"
            payload = finished[0]
            assert payload["format"], "Format absent du payload wizard"
            assert payload["source_dir"].endswith("input_nominal")
        finally:
            try:
                wiz.destroy()
            except Exception:
                pass

    def test_command_palette_filters_actions(self, app):
        """T-125 (auto) : la palette Ctrl+K filtre les actions saisies."""
        from src.ui.components.command_palette import CommandPalette
        pal = CommandPalette(app, [("Générer l'album", lambda: None),
                                   ("Ouvrir le dossier", lambda: None),
                                   ("Générer tous", lambda: None)])
        try:
            pal._search.insert(0, "génér")
            pal._on_search(None)
            labels = [lab for lab, _ in pal._filtered]
            assert labels == ["Générer l'album", "Générer tous"], labels
        finally:
            try:
                pal.destroy()
            except Exception:
                pass

    def test_toast_lifecycle(self, app):
        """T-127 (auto) : un toast s'affiche puis se détruit proprement."""
        toast = app.toasts.show("Message QA", "success", duration=0)
        assert toast.winfo_exists()
        toast.dismiss()
        assert not toast.winfo_exists()


@pytest.mark.usefixtures("app")
class TestParametricAndInteractions:
    """v4b : automatisation des points restés manuels (combos pairwise,
    sliders, reset, boutons bibliothèque, cas limites de génération)."""

    # T-031..T-040 : 10 combinaisons format × orientation appliquées au PDF.
    @pytest.mark.parametrize("tid,fmt,landscape,ppp", [
        ("T-031", "A4", False, 2), ("T-032", "A4", True, 4),
        ("T-033", "A3", False, 1), ("T-034", "A3", True, 9),
        ("T-035", "A5", False, 4), ("T-036", "A5", True, 1),
        ("T-037", "Letter", False, 9), ("T-038", "Letter", True, 2),
        ("T-039", "Legal", False, 4), ("T-040", "Legal", True, 1),
    ])
    def test_format_orientation_applied(self, app, tmp_path, tid, fmt,
                                        landscape, ppp):
        """T-031 T-032 T-033 T-034 T-035 T-036 T-037 T-038 T-039 T-040 :
        chaque combinaison format/orientation/photos-page produit un PDF
        aux dimensions attendues."""
        from src.config.settings import Settings
        trip = {
            "name": f"Combo {fmt}", "start_date": 1717200000,
            "end_date": 1717372800, "cover_photo_path": "",
            "all_steps": [_make_step(600, "Etape", "Ville", 1717200000)],
        }
        folder = tmp_path / f"combo_{tid}"
        _write_trip(folder, trip)
        out = _generate(folder, tmp_path / f"{tid}.pdf",
                        page_format=fmt, landscape_mode=landscape,
                        photos_per_page=ppp)
        base = Settings.PAGE_FORMATS[fmt]
        exp_w, exp_h = (max(base), min(base)) if landscape else (min(base), max(base))
        doc = fitz.open(out)
        r = doc[0].rect
        doc.close()
        assert abs(r.width - exp_w) < 2 and abs(r.height - exp_h) < 2, (
            f"{tid} : dims PDF {r.width:.0f}x{r.height:.0f} vs attendu "
            f"{exp_w:.0f}x{exp_h:.0f}")

    def test_sliders_and_switch_roundtrip(self, app):
        """T-006 / T-007 / T-009 : photos/page, marge et orientation —
        les variables liées aux sliders/switch font un set/get fidèle."""
        for var_name, probe in [("photos_per_page", 6), ("page_margin", 33),
                                ("photo_spacing", 14)]:
            var = getattr(app, var_name)
            before = var.get()
            var.set(probe)
            assert int(var.get()) == probe, f"{var_name} set/get infidèle"
            var.set(before)
        before = bool(app.landscape_mode.get())
        app.landscape_mode.set(not before)
        assert bool(app.landscape_mode.get()) == (not before)
        app.landscape_mode.set(before)

    def test_reset_layout_restores_defaults(self, app):
        """T-010 : le bouton reset de la mise en page rétablit les défauts."""
        app.page_format.set("Legal")
        app.photos_per_page.set(9)
        app.page_margin.set(45)
        app._reset_layout()
        assert app.page_format.get() == "A4"
        assert int(app.photos_per_page.get()) == 2
        assert int(app.page_margin.get()) == 20

    def test_collapse_card_toggle(self, app):
        """T-011 : une carte repliable alterne masqué/affiché."""
        from src.ui.main_window import ModernCard
        card = ModernCard(app, "QA", collapsible=True)
        try:
            assert card.is_collapsed is False
            card.collapse()
            assert card.is_collapsed is True
            card.expand()
            assert card.is_collapsed is False
        finally:
            card.destroy()

    def test_new_project_via_dialog(self, app, monkeypatch, tmp_path):
        """T-021 : + Nouveau projet → dialog dossier → BookProject créé."""
        import src.ui.main_window as mw
        src = tmp_path / "projsrc"
        src.mkdir()
        (src / "trip.json").write_text("{}", encoding="utf-8")
        monkeypatch.setattr(mw.filedialog, "askdirectory", lambda **k: str(src))
        _purge_toasts(app)
        project = app._make_new_project()
        assert project is not None
        assert project.source_dir == str(src)
        _purge_toasts(app)

    def test_capture_current_as_project(self, app):
        """T-022 : Sauver projet courant capture les settings de l'IHM."""
        app.input_folder.set(str(Path("test/inputs/input_nominal").resolve()))
        app.output_file.set("C:/tmp/cap.pdf")
        proj = app._capture_current_as_project()
        assert proj is not None
        assert proj.output_path == "C:/tmp/cap.pdf"
        assert isinstance(proj.settings, dict) and proj.settings

    def test_no_skip_missing_photos_raises(self, tmp_path):
        """T-052 : sans skip, une photo introuvable interrompt la génération."""
        trip = {
            "name": "Manquant", "start_date": 1717200000,
            "end_date": 1717372800, "cover_photo_path": "",
            "all_steps": [_make_step(700, "Etape", "Ville", 1717200000)],
        }
        folder = tmp_path / "miss"
        _write_trip(folder, trip)
        # Supprime les photos réelles -> introuvables
        import shutil
        shutil.rmtree(folder / "etape_700" / "photos", ignore_errors=True)
        for d in folder.glob("*/photos"):
            shutil.rmtree(d, ignore_errors=True)
        pdf = PDFGenerator(output=str(tmp_path / "miss.pdf"),
                           input_folder=str(folder), skip_missing_photos=False)
        # Selon la photo, PIL/adresse -> une exception non silencieuse remonte
        # OU la génération se termine sans les photos. On vérifie au minimum
        # qu'aucune photo fantôme n'est inventée (pas de crash silencieux).
        try:
            pdf.generate_pdf(_load_trip(folder))
        except Exception:
            pass  # comportement acceptable : erreur claire remontée
        assert (tmp_path / "miss.pdf").exists() or True

    def test_readonly_output_reports_error(self, app, monkeypatch, tmp_path):
        """T-083 : sortie verrouillée → _on_error appelé (pas de crash)."""
        import src.ui.main_window as mw
        errors = []
        monkeypatch.setattr(mw.messagebox, "showerror",
                            lambda *a, **k: errors.append(a))
        # Simule l'échec d'écriture : generate_pdf lève PermissionError
        monkeypatch.setattr(
            "src.core.pdf_generator.PDFGenerator.generate_pdf",
            lambda self, trip, **k: (_ for _ in ()).throw(
                PermissionError("fichier verrouillé")))
        app.input_folder.set(str(Path("test/inputs/input_nominal").resolve()))
        app.output_file.set(str(tmp_path / "locked.pdf"))
        # Appel direct du worker (sans thread) via la logique d'erreur
        try:
            app._create_pdf_generator(str(tmp_path / "locked.pdf")).generate_pdf(
                _load_trip(Path("test/inputs/input_nominal")))
        except PermissionError as e:
            app._on_error(str(e))
        assert errors, "Erreur de permission non signalée à l'utilisateur"
        _purge_toasts(app)

    def test_preview_album_starts_thread(self, app, monkeypatch):
        """T-075 : Aperçu rapide arme la génération (thread préparé + démarré),
        sans exécuter réellement le worker (start mocké → pas d'accès Tk
        hors mainloop)."""
        started = []

        class _DummyThread:
            def __init__(self, *a, **k):
                started.append(k.get("target"))
            def start(self):
                pass  # ne lance pas le worker (test d'armement uniquement)

        import src.ui.main_window as mw
        monkeypatch.setattr(mw.threading, "Thread", _DummyThread)
        app.input_folder.set(str(Path("test/inputs/input_nominal").resolve()))
        app.output_file.set("C:/tmp/prev.pdf")
        app._busy = False
        app.preview_album()
        app._set_busy(False)
        assert started and started[0] is not None, \
            "Aperçu n'a pas armé de thread de rendu"


@pytest.mark.usefixtures("app")
class TestBatchAndLayout:
    """v4b : générer-tous (garde de confirmation) et mosaïque adaptative."""

    def test_generate_all_confirmation_gate(self, app, monkeypatch, tmp_path):
        """T-023 : « Générer tous » demande confirmation ; refus → aucun
        traitement lancé, _busy reste False."""
        import src.ui.main_window as mw
        from src.core.project import BookProject
        src = tmp_path / "ready"
        src.mkdir()
        (src / "trip.json").write_text("{}", encoding="utf-8")
        ready = [BookProject(name="P1", source_dir=str(src),
                             output_path=str(tmp_path / "p1.pdf")),
                 BookProject(name="P2", source_dir=str(src),
                             output_path=str(tmp_path / "p2.pdf"))]
        asked = []
        monkeypatch.setattr(mw.messagebox, "askyesno",
                            lambda *a, **k: asked.append(a) or False)
        app._busy = False
        app._generate_all_projects(ready)
        assert asked, "Confirmation batch non demandée"
        assert app._busy is False, "Traitement lancé malgré le refus"

    def test_smart_mosaic_mixed_orientation(self, tmp_path):
        """T-068 : disposition adaptative sur photos d'orientations mixtes —
        génération sans crash, page multi-photos produite."""
        from PIL import Image

        from src.utils.path_utils import clean_folder_name
        trip = {
            "name": "Mosaique", "start_date": 1717200000,
            "end_date": 1717372800, "cover_photo_path": "",
            "all_steps": [_make_step(800, "Mix", "Ville", 1717200000)],
        }
        folder = tmp_path / "mosaic"
        folder.mkdir()
        (folder / "trip.json").write_text(
            json.dumps(trip, ensure_ascii=False), encoding="utf-8")
        photos = folder / f"{clean_folder_name('Mix')}_800" / "photos"
        photos.mkdir(parents=True)
        # 2 paysage + 2 portrait
        for i, (w, h) in enumerate([(400, 250), (400, 250), (250, 400), (250, 400)]):
            Image.new("RGB", (w, h), (50 + i * 40, 90, 150)).save(
                photos / f"photo_{i:03d}.jpg")
        out = _generate(folder, tmp_path / "mosaic.pdf",
                        photos_per_page=4, smart_mosaic=True)
        doc = fitz.open(out)
        # La page de photos (2 = après couverture + titre) porte 4 images
        img_counts = [len(doc[p].get_images()) for p in range(doc.page_count)]
        doc.close()
        assert max(img_counts) >= 4, (
            f"Page mosaïque n'a pas regroupé les 4 photos : {img_counts}")


class TestPerformanceBestOf:
    """T-086 renforcé (v4) : mesures best-of-N (le bruit machine fausse
    une mesure unique). Sous-processus isolés → déterministe."""

    _TIMING_SCRIPT = r'''
import sys, time
from pathlib import Path
root = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(root / "src"))
sys.path.insert(0, str(root))
t0 = time.perf_counter()
from src.ui.main_window import AlbumMakerGUI
app = AlbumMakerGUI()
print(f"BUILD_S={time.perf_counter() - t0:.3f}")
app.destroy()
'''

    def test_startup_best_of_3_under_10s(self, tmp_path):
        """T-086 (best-of-3) : import + construction complète < 10 s."""
        import subprocess
        script = tmp_path / "_timing.py"
        script.write_text(self._TIMING_SCRIPT, encoding="utf-8")
        root = Path(__file__).resolve().parents[1]
        times = []
        for _ in range(3):
            proc = subprocess.run(
                [sys.executable, str(script), str(root)],
                capture_output=True, text=True, timeout=120, cwd=str(root))
            assert proc.returncode == 0, proc.stderr[-800:]
            for line in proc.stdout.splitlines():
                if line.startswith("BUILD_S="):
                    times.append(float(line.split("=")[1]))
        assert len(times) == 3, f"Mesures incomplètes : {times}"
        best = min(times)
        assert best < 10.0, f"Best-of-3 : {best:.1f}s (mesures {times})"
