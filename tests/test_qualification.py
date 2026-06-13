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
        """T-104 (B-15) : exactement 2 pages blanches en fin d'album.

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


@pytest.fixture(scope="class")
def app(request):
    """Instancie AlbumMakerGUI une fois pour la classe (fenêtre cachée)."""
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
    request.cls.startup_s = time.perf_counter() - t0
    gui.withdraw()
    yield gui
    try:
        gui.destroy()
    except Exception:
        pass


@pytest.mark.usefixtures("app")
class TestIHMQualification:

    # T-086 : démarrage. Rempli par la fixture.
    startup_s = None

    def test_startup_under_10s(self, app):
        """T-086 : fenêtre principale construite en moins de 10 s."""
        assert self.startup_s is not None and self.startup_s < 10.0, \
            f"Construction IHM : {self.startup_s:.1f}s"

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
        """T-016..020 / T-028 / T-029 / T-090 / T-101 / T-115 :
        chaque raccourci est enregistré via bind_all (bindtag 'all',
        insensible au focus)."""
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
        """T-014/T-015 (structure) : 3 onglets d'aperçu + navigation."""
        pane = app.preview_pane
        assert len(pane._tab_buttons) == 3
        assert pane.canvas.winfo_exists()
        pane._select_tab(1)
        assert pane._current_tab == 1
        pane._select_tab(0)
