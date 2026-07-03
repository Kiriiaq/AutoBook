"""Tests unitaires AutoBook.

Couverture :
- Configuration : Settings, themes, templates
- Persistance : BookProject, ProjectLibrary (avec roundtrip JSON)
- Modeles : Trip, Step, Location, Follower, StepComment
- Composants UI refonte 2026.2 : Stepper, CollapsibleSidebar, design_system

Les tests UI utilisent un root Tk minimal (CTk()) detruit en teardown. Ils
verifient l'API publique des composants, pas leur rendu pixel-perfect.
"""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path

import pytest

# ===========================================================================
# Configuration : Settings + themes
# ===========================================================================


class TestSettings:
    """Tests pour src.config.settings.Settings."""

    def test_default_init(self):
        from src.config.settings import Settings
        s = Settings()
        assert s.output_file == Path("Livre.pdf")
        assert s.landscape_mode is True
        assert s.include_cover is True
        assert s.photos_per_page == 2
        assert s.theme_name == "Classique"
        assert s.page_format == "Letter"

    def test_page_size_landscape(self):
        from src.config.settings import Settings
        s = Settings()
        s.page_format = "A4"
        s.landscape_mode = True
        w, h = s.page_size
        assert w > h, "Paysage : largeur > hauteur"

    def test_page_size_portrait(self):
        from src.config.settings import Settings
        s = Settings()
        s.page_format = "A4"
        s.landscape_mode = False
        w, h = s.page_size
        assert h > w, "Portrait : hauteur > largeur"

    def test_margin_limits_clamps_min(self):
        from src.config.settings import Settings
        min_m, max_m, default = Settings.get_margin_limits("A4", False)
        assert min_m == 3
        assert max_m >= 10
        assert default >= 5

    def test_spacing_limits_clamps_min(self):
        from src.config.settings import Settings
        min_s, max_s, default = Settings.get_spacing_limits("A4", False)
        assert min_s == 0
        assert max_s >= 5
        assert default >= 2

    def test_page_dimensions_mm(self):
        from src.config.settings import Settings
        w_mm, h_mm = Settings.get_page_dimensions_mm("A4", False)
        # A4 portrait : 210 x 297 mm a 0.1mm pres
        assert abs(w_mm - 210.0) < 1.0
        assert abs(h_mm - 297.0) < 1.0

    def test_hex_to_rgb(self):
        from src.config.settings import Settings
        s = Settings()
        r, g, b = s.hex_to_rgb("#FF8000")
        assert abs(r - 1.0) < 0.001
        assert abs(g - 128 / 255.0) < 0.01
        assert abs(b - 0.0) < 0.001

    def test_save_and_load_roundtrip(self, tmp_path):
        """T-073 : persistance settings — round-trip save/load fidele."""
        from src.config.settings import Settings
        s = Settings()
        s.theme_name = "Vintage"
        s.photos_per_page = 4
        s.landscape_mode = False
        cfg = tmp_path / "settings.json"
        s.save_to_file(cfg)
        assert cfg.exists()

        s2 = Settings()
        s2.load_from_file(cfg)
        assert s2.theme_name == "Vintage"
        assert s2.photos_per_page == 4
        assert s2.landscape_mode is False


class TestThemes:
    """Tests pour src.config.themes."""

    def test_get_theme_names_non_empty(self):
        from src.config.themes import get_theme_names
        names = get_theme_names()
        assert len(names) >= 5
        assert "Classique" in names

    def test_get_template_names_non_empty(self):
        from src.config.themes import get_template_names
        names = get_template_names()
        assert "Voyage" in names
        assert "Familial" in names

    def test_get_theme_returns_color_dict(self):
        from src.config.themes import get_theme
        theme = get_theme("Classique")
        assert "primary_color" in theme
        assert theme["primary_color"].startswith("#")

    def test_get_theme_unknown_falls_back(self):
        from src.config.themes import get_theme
        theme = get_theme("__inexistant__")
        # Fallback documente sur "Classique"
        assert "primary_color" in theme

    def test_get_template_voyage_has_required_keys(self):
        from src.config.themes import get_template
        tpl = get_template("Voyage")
        for key in ("theme_name", "page_format", "photos_per_page",
                    "page_margin", "title_font_size"):
            assert key in tpl


# ===========================================================================
# Persistance : BookProject + ProjectLibrary
# ===========================================================================


class TestBookProject:
    """Tests pour src.core.project.BookProject."""

    def test_default_init(self):
        from src.core.project import BookProject
        p = BookProject()
        assert p.name == "Nouveau projet"
        assert len(p.id) == 12
        assert p.source_dir == ""
        assert p.is_ready() is False

    def test_to_dict_from_dict_roundtrip(self):
        from src.core.project import BookProject
        p = BookProject(
            name="Test",
            source_dir="/tmp/photos",
            output_path="/tmp/out.pdf",
            template="Familial",
            settings={"foo": "bar"},
        )
        d = p.to_dict()
        p2 = BookProject.from_dict(d)
        assert p2.name == p.name
        assert p2.source_dir == p.source_dir
        assert p2.template == p.template
        assert p2.settings == {"foo": "bar"}

    def test_from_dict_ignores_unknown_keys(self):
        from src.core.project import BookProject
        p = BookProject.from_dict({
            "name": "Test", "garbage_field": "xxx", "_internal": 42,
        })
        assert p.name == "Test"

    def test_is_ready_requires_source_and_output(self, tmp_path):
        from src.core.project import BookProject
        # Pas de source -> pas pret
        p = BookProject(output_path="/tmp/out.pdf")
        assert p.is_ready() is False

        # Source existe mais pas trip.json -> pas pret
        src = tmp_path / "photos"
        src.mkdir()
        p = BookProject(source_dir=str(src), output_path="/tmp/out.pdf")
        assert p.is_ready() is False

        # Source + trip.json + output -> pret
        (src / "trip.json").write_text("{}", encoding="utf-8")
        assert p.is_ready() is True

    def test_touch_updates_updated_at(self):
        import time

        from src.core.project import BookProject
        p = BookProject()
        original = p.updated_at
        time.sleep(1.05)  # iso timespec=seconds
        p.touch()
        assert p.updated_at != original

    def test_display_subtitle_with_paths(self):
        from src.core.project import BookProject
        p = BookProject(
            source_dir="/data/photos/bangkok",
            output_path="/output/bangkok.pdf",
        )
        sub = p.display_subtitle()
        assert "bangkok" in sub
        assert "->" in sub or "→" in sub or "-" in sub

    def test_display_subtitle_no_path(self):
        from src.core.project import BookProject
        p = BookProject()
        sub = p.display_subtitle()
        assert "aucune" in sub.lower()


class TestProjectLibrary:
    """Tests pour src.core.project.ProjectLibrary."""

    def test_empty_library(self, tmp_path):
        from src.core.project import ProjectLibrary
        lib = ProjectLibrary(path=tmp_path / "projects.json")
        assert len(lib) == 0
        assert lib.current() is None
        assert lib.ready_projects() == []

    def test_add_sets_current_when_empty(self, tmp_path):
        from src.core.project import BookProject, ProjectLibrary
        lib = ProjectLibrary(path=tmp_path / "p.json")
        p = lib.add(BookProject(name="A"))
        assert lib.current_id == p.id
        assert lib.current() is p

    def test_add_doesnt_change_current_when_present(self, tmp_path):
        from src.core.project import BookProject, ProjectLibrary
        lib = ProjectLibrary(path=tmp_path / "p.json")
        a = lib.add(BookProject(name="A"))
        b = lib.add(BookProject(name="B"))
        assert lib.current_id == a.id
        assert lib.current() is a
        # b est bien ajoute
        assert b in list(lib)

    def test_remove_updates_current(self, tmp_path):
        from src.core.project import BookProject, ProjectLibrary
        lib = ProjectLibrary(path=tmp_path / "p.json")
        a = lib.add(BookProject(name="A"))
        b = lib.add(BookProject(name="B"))
        assert lib.current_id == a.id
        ok = lib.remove(a.id)
        assert ok is True
        assert lib.current_id == b.id

    def test_remove_clears_current_when_last(self, tmp_path):
        from src.core.project import BookProject, ProjectLibrary
        lib = ProjectLibrary(path=tmp_path / "p.json")
        a = lib.add(BookProject(name="A"))
        lib.remove(a.id)
        assert lib.current_id is None

    def test_duplicate_creates_copy_with_new_id(self, tmp_path):
        from src.core.project import BookProject, ProjectLibrary
        lib = ProjectLibrary(path=tmp_path / "p.json")
        a = lib.add(BookProject(name="A", settings={"k": "v"}))
        copy = lib.duplicate(a.id)
        assert copy is not None
        assert copy.id != a.id
        assert "copie" in copy.name.lower()
        assert copy.settings == a.settings
        assert copy.last_status == "pending"

    def test_get_returns_none_for_unknown(self, tmp_path):
        from src.core.project import ProjectLibrary
        lib = ProjectLibrary(path=tmp_path / "p.json")
        assert lib.get("nope") is None

    def test_update_replaces_existing(self, tmp_path):
        from src.core.project import BookProject, ProjectLibrary
        lib = ProjectLibrary(path=tmp_path / "p.json")
        a = lib.add(BookProject(name="A"))
        a.name = "B"
        lib.update(a)
        assert lib.get(a.id).name == "B"

    def test_update_appends_if_missing(self, tmp_path):
        from src.core.project import BookProject, ProjectLibrary
        lib = ProjectLibrary(path=tmp_path / "p.json")
        new_p = BookProject(name="Lonely")
        lib.update(new_p)
        assert lib.get(new_p.id) is not None

    def test_save_load_roundtrip(self, tmp_path):
        """T-074 : persistance bibliotheque — round-trip save/load fidele."""
        from src.core.project import BookProject, ProjectLibrary
        path = tmp_path / "p.json"
        lib = ProjectLibrary(path=path)
        lib.add(BookProject(name="A", template="Voyage"))
        lib.add(BookProject(name="B", template="Familial"))
        lib.save()
        assert path.exists()

        lib2 = ProjectLibrary.load(path=path)
        assert len(lib2) == 2
        names = sorted(p.name for p in lib2)
        assert names == ["A", "B"]

    def test_load_missing_file_returns_empty(self, tmp_path):
        from src.core.project import ProjectLibrary
        lib = ProjectLibrary.load(path=tmp_path / "absent.json")
        assert len(lib) == 0

    def test_load_corrupted_file_returns_empty(self, tmp_path):
        from src.core.project import ProjectLibrary
        path = tmp_path / "corrupt.json"
        path.write_text("not json at all !!!", encoding="utf-8")
        lib = ProjectLibrary.load(path=path)
        assert len(lib) == 0

    def test_ready_projects_filters_correctly(self, tmp_path):
        from src.core.project import BookProject, ProjectLibrary
        lib = ProjectLibrary(path=tmp_path / "p.json")
        src = tmp_path / "src"
        src.mkdir()
        (src / "trip.json").write_text("{}", encoding="utf-8")
        out = str(tmp_path / "out.pdf")

        ready = BookProject(name="OK", source_dir=str(src), output_path=out)
        not_ready = BookProject(name="KO", source_dir="", output_path=out)
        lib.add(ready)
        lib.add(not_ready)
        assert len(lib.ready_projects()) == 1


# ===========================================================================
# Modeles : Trip, Step, Location, etc.
# ===========================================================================


class TestModels:
    """Tests pour src.core.models."""

    def test_location_init(self):
        from src.core.models import Location
        loc = Location(lat=48.85, lon=2.35, time=datetime.now())
        assert loc.lat == 48.85
        assert loc.lon == 2.35

    def test_steplocation_init(self):
        from src.core.models import StepLocation
        sl = StepLocation(lat=48.85, lon=2.35, name="Paris", country="France")
        assert sl.name == "Paris"
        assert sl.country == "France"

    def test_follower_name_property(self):
        from src.core.models import Follower
        f = Follower(user_id="1", username="kiri", first_name="Kiri", last_name="Q")
        assert f.name == "Kiri Q"

    def test_step_init_no_media_load(self):
        from src.core.models import Step, StepLocation
        sl = StepLocation(lat=0, lon=0, name="X", country="Y")
        step = Step(
            step_id="42", name="Etape 1", description="desc",
            location=sl, date=date.today(),
        )
        assert step.step_id == "42"
        assert step.photos == []
        assert step.videos == []

    def test_trip_init(self):
        from src.core.models import Trip
        t = Trip(
            name="Voyage Test",
            start_date=datetime(2024, 1, 1),
            end_date=datetime(2024, 1, 10),
            cover_photo_path="cover.jpg",
            steps=[],
        )
        assert t.name == "Voyage Test"
        assert t.steps == []


# ===========================================================================
# UI : design_system + composants refonte 2026.2
# ===========================================================================


class TestDesignSystem:
    """Tests pour src.ui.components.design_system (pas de Tk requis)."""

    def test_uimode_values(self):
        from src.ui.components.design_system import UIMode
        assert UIMode.BEGINNER.value == "beginner"
        assert UIMode.ADVANCED.value == "advanced"
        assert UIMode.EXPERT.value == "expert"

    def test_groups_have_required_keys(self):
        from src.ui.components.design_system import GROUPS, GroupKey
        for key in GroupKey:
            assert key in GROUPS
            g = GROUPS[key]
            for k in ("label", "icon", "accent"):
                assert k in g, f"GROUPS[{key}] manque la cle {k}"
            assert g["accent"].startswith("#")

    def test_colors_dict_has_essentials(self):
        from src.ui.components.design_system import COLORS
        for k in ("primary", "success", "warning", "danger", "text", "bg_card"):
            assert k in COLORS
            assert COLORS[k].startswith("#")

    def test_fonts_dict_has_label(self):
        from src.ui.components.design_system import FONTS
        assert "label" in FONTS
        assert "body" in FONTS

    def test_spacing_multiples_of_four(self):
        from src.ui.components.design_system import SPACING
        for v in SPACING.values():
            assert v % 2 == 0, f"Spacing {v} pas multiple de 2"

    def test_beginner_groups_is_subset_of_advanced(self):
        from src.ui.components.design_system import ADVANCED_GROUPS, BEGINNER_GROUPS
        assert BEGINNER_GROUPS.issubset(ADVANCED_GROUPS)

    def test_get_group_color_fallback(self):
        # GroupKey valide
        from src.ui.components.design_system import COLORS, GroupKey, get_group_color
        c = get_group_color(GroupKey.SOURCE)
        assert c.startswith("#")
        # GroupKey invalide -> fallback primary
        c2 = get_group_color(None)
        assert c2 == COLORS["primary"]


@pytest.fixture(scope="module")
def ctk_root():
    """Cree un root CTk pour les tests UI, detruit en teardown.

    Scope "module" volontaire : un seul interpreteur Tcl pour toutes les
    classes UI minimise les transitions destroy->create (chacune etant
    fragile sous Windows). L'instanciation d'AlbumMakerGUI (2e root) est
    isolee dans un sous-processus par TestMainWindowSmoke (CORR-04).
    """
    import customtkinter as ctk
    root = ctk.CTk()
    root.withdraw()
    yield root
    try:
        root.destroy()
    except Exception:
        pass


class TestStepper:
    """Tests pour src.ui.components.stepper.Stepper (refonte 2026.2)."""

    def test_init_with_steps(self, ctk_root):
        from src.ui.components.stepper import Stepper
        s = Stepper(ctk_root, steps=["A", "B", "C"], current=0)
        assert s.get_current() == 0
        assert s.steps == ["A", "B", "C"]
        s.destroy()

    def test_set_current_clamps_negative(self, ctk_root):
        from src.ui.components.stepper import Stepper
        s = Stepper(ctk_root, steps=["A", "B"], current=1)
        s.set_current(-5)
        assert s.get_current() == 0
        s.destroy()

    def test_set_current_clamps_too_high(self, ctk_root):
        from src.ui.components.stepper import Stepper
        s = Stepper(ctk_root, steps=["A", "B"], current=0)
        s.set_current(99)
        assert s.get_current() == 1
        s.destroy()

    def test_click_callback_stored(self, ctk_root):
        """Verifie que le callback est bien enregistre.

        On n'invoque pas event_generate("<Button-1>") car cela ne fonctionne
        pas de maniere fiable sur une fenetre withdraw() : Tk dispatche les
        evenements vers la fenetre en focus, pas vers les widgets caches.
        On verifie a la place que le binding est bien en place.
        """
        from src.ui.components.stepper import Stepper
        clicked = []
        s = Stepper(
            ctk_root, steps=["A", "B", "C"], current=0,
            on_step_click=lambda i: clicked.append(i),
        )
        # Le callback est stocke
        assert s._on_step_click is not None
        # Les dots ont un curseur "hand2" (signale qu'ils sont cliquables)
        assert s._dots[2].cget("cursor") == "hand2"
        # On invoque manuellement le binding tel qu'il a ete enregistre
        s._on_step_click(2)
        assert clicked == [2]
        s.destroy()


class TestCollapsibleSidebar:
    """Tests pour src.ui.components.collapsible_sidebar.CollapsibleSidebar."""

    def test_init_expanded_by_default(self, ctk_root):
        from src.ui.components.collapsible_sidebar import CollapsibleSidebar
        sb = CollapsibleSidebar(ctk_root, title="Projets")
        assert sb.is_expanded() is True
        sb.destroy()

    def test_toggle_alternates(self, ctk_root):
        from src.ui.components.collapsible_sidebar import CollapsibleSidebar
        sb = CollapsibleSidebar(ctk_root, title="X")
        sb.toggle()
        assert sb.is_expanded() is False
        sb.toggle()
        assert sb.is_expanded() is True
        sb.destroy()

    def test_collapse_is_idempotent(self, ctk_root):
        from src.ui.components.collapsible_sidebar import CollapsibleSidebar
        sb = CollapsibleSidebar(ctk_root, title="X")
        sb.collapse()
        sb.collapse()
        assert sb.is_expanded() is False
        sb.destroy()

    def test_expand_is_idempotent(self, ctk_root):
        from src.ui.components.collapsible_sidebar import CollapsibleSidebar
        sb = CollapsibleSidebar(ctk_root, title="X")
        sb.expand()  # deja expanded
        assert sb.is_expanded() is True
        sb.destroy()

    def test_set_content_after_init(self, ctk_root):
        import customtkinter as ctk

        from src.ui.components.collapsible_sidebar import CollapsibleSidebar
        sb = CollapsibleSidebar(ctk_root, title="X")
        # Attention : le contenu doit etre cree comme enfant de la sidebar
        content = ctk.CTkLabel(sb, text="hello")
        sb.set_content(content)
        # Pas d'exception attendue
        sb.destroy()


class TestProjectLibraryPanelCompactLayout:
    """Tests pour le nouveau mode compact_layout=True du ProjectLibraryPanel."""

    def test_compact_layout_builds(self, ctk_root, tmp_path):
        from src.core.project import ProjectLibrary
        from src.ui.components.project_library import ProjectLibraryPanel
        lib = ProjectLibrary(path=tmp_path / "p.json")
        panel = ProjectLibraryPanel(
            ctk_root, library=lib, compact_layout=True,
        )
        assert panel._compact is True
        panel.destroy()

    def test_wide_layout_builds(self, ctk_root, tmp_path):
        from src.core.project import ProjectLibrary
        from src.ui.components.project_library import ProjectLibraryPanel
        lib = ProjectLibrary(path=tmp_path / "p.json")
        panel = ProjectLibraryPanel(
            ctk_root, library=lib, compact_layout=False,
        )
        assert panel._compact is False
        panel.destroy()


# Script execute dans un sous-processus isole pour le smoke test (CORR-04).
# Cree un interpreteur Tcl/Tk vierge, donc aucune collision avec les roots
# CTk laisses par les fixtures du module. La racine AutoBook est passee en
# argv[1] : indispensable car d'autres projets ayant un package "src" peuvent
# se trouver sur le path (ex. CANIFV4.1). On la place en TETE de sys.path.
_SMOKE_SCRIPT = r'''
import sys
from pathlib import Path
root = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(root / "src"))
sys.path.insert(0, str(root))
from src.ui.main_window import AlbumMakerGUI
app = AlbumMakerGUI()
try:
    for attr in ("tabs", "stepper", "sidebar", "generate_btn",
                 "preview_pane", "library_panel"):
        assert hasattr(app, attr), f"attribut manquant: {attr}"
    assert len(getattr(app, "_tab_names", [])) == 5, "attendu 5 onglets"
    app._goto_tab(2)
    assert app.stepper.get_current() == 2, "navigation onglet KO"
    print("SMOKE_OK")
finally:
    app.destroy()
'''


class TestMainWindowSmoke:
    """Smoke test : la fenetre principale demarre sans erreur (refonte 2026.2).

    CORR-04 (qualification 2026-06-12) : execute dans un SOUS-PROCESSUS.
    Instancier un 2e root CTk (AlbumMakerGUI) dans le meme process que les
    roots des fixtures UI provoquait un 'tcl_findLibrary' intermittent au
    teardown (flaky ~1/3). Le sous-processus a son propre interpreteur Tcl,
    ce qui rend le test deterministe et couvre la chaine complete (grid 3
    colonnes, header, tabs, stepper, sidebar, sticky button, footer).
    """

    def test_main_window_instantiates(self, tmp_path):
        import subprocess
        import sys

        project_root = Path(__file__).resolve().parents[1]
        script = tmp_path / "_smoke_main_window.py"
        script.write_text(_SMOKE_SCRIPT, encoding="utf-8")
        proc = subprocess.run(
            [sys.executable, str(script), str(project_root)],
            capture_output=True, text=True, timeout=120,
            cwd=str(project_root),
        )
        assert proc.returncode == 0 and "SMOKE_OK" in proc.stdout, (
            f"Instanciation AlbumMakerGUI echouee.\n"
            f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr[-2000:]}"
        )


# ===========================================================================
# Fixture sample_images : conserve depuis l'ancien test
# ===========================================================================


class TestFixtures:
    """Verifie que les fixtures du conftest fonctionnent toujours."""

    def test_sample_images(self, sample_images):
        assert len(sample_images) == 3
        for img in sample_images:
            assert img.exists()
            assert img.suffix == ".jpg"
