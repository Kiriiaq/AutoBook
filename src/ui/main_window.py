#!/usr/bin/env python3
"""Interface graphique moderne pour Album Maker avec CustomTkinter."""

import customtkinter as ctk
import tkinter as tk
from tkinter import filedialog, messagebox
import json
import logging
import threading
from pathlib import Path
import os
import subprocess
import sys

# Debug mode via environment variable
if os.environ.get("AUTOBOOK_DEBUG") == "1":
    logging.basicConfig(level=logging.DEBUG)
    logging.debug("AutoBook DEBUG mode enabled")

# Gestion des chemins pour PyInstaller
if getattr(sys, 'frozen', False):
    base_path = Path(sys._MEIPASS)
    sys.path.insert(0, str(base_path))
else:
    base_path = Path(__file__).parent

from src.core.models import Trip
from src.core.pdf_generator import PDFGenerator, GenerationCancelled
from src.core.project import BookProject, ProjectLibrary
from src.config.settings import Settings
from src.config.themes import get_theme_names, get_template_names, get_template, get_theme, ALBUM_TEMPLATES, COLOR_THEMES
from src.ui.components.project_library import ProjectLibraryPanel

# Refonte UX v2 (2026)
from src.ui.components import (
    COLORS as DS_COLORS, FONTS, SPACING, RADIUS, DIMENSIONS,
    GROUPS, GroupKey, UIMode, MODE, BEGINNER_GROUPS, ADVANCED_GROUPS,
    IconLoader, GroupCard, PreviewPane, ToastManager,
    ModeToggle, WizardWindow, QuickDropZone,
    OptionCardGroup, OptionChoice,
    PAGE_FORMAT_CHOICES, ORIENTATION_CHOICES, COVER_STYLE_CHOICES,
    SORT_CHOICES, PHOTO_FILTER_CHOICES, PHOTO_STYLE_CHOICES,
    LAYOUT_MODE_CHOICES, TEMPLATE_CHOICES,
    # Refonte 2026.2 — compacité + workflow
    Stepper, CollapsibleSidebar, CommandPalette,
    # Refonte 2026.4 — themes visuels + palette de couleurs
    ColorPicker,
)

# Configuration CustomTkinter
ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")

# Couleurs personnalisées
COLORS = {
    "primary": "#3B82F6",
    "primary_hover": "#2563EB",
    "secondary": "#6B7280",
    "success": "#10B981",
    "warning": "#F59E0B",
    "danger": "#EF4444",
    "bg_light": "#F8FAFC",
    "bg_card": "#FFFFFF",
    "border": "#E2E8F0",
    "text": "#1E293B",
    "text_muted": "#64748B"
}


class ModernToolTip:
    """Infobulle moderne, compacte et lisible.

    Refonte : on affichait une fenetre CTkToplevel qui pouvait apparaitre
    comme un "rectangle gris" pendant le rendu. On utilise maintenant un
    tk.Toplevel basique avec un seul Label sombre (rendu instantane, pas
    de flash). On limite egalement le texte a la PREMIERE phrase pour
    eviter les pavés multi-lignes qu'on ne lit pas — le tooltip est un
    rappel, pas un manuel.
    """

    _DELAY_MS = 350         # Apparition apres 350 ms pour ne pas distraire
    _MAX_CHARS = 140        # Coupe les pavés trop longs

    def __init__(self, widget, text):
        self.widget = widget
        self.text = self._compact(text)
        self.tooltip_window = None
        self._show_job = None
        widget.bind("<Enter>", self._on_enter)
        widget.bind("<Leave>", self._on_leave)
        widget.bind("<ButtonPress>", self._on_leave)

    @classmethod
    def _compact(cls, text: str) -> str:
        """Garde la premiere phrase complete ou tronque proprement."""
        if not text:
            return ""
        # Premiere phrase (jusqu'au . ! ? ou saut de ligne)
        first = text.replace("\r", "").strip()
        for sep in ("\n\n", "\n"):
            if sep in first:
                first = first.split(sep, 1)[0].strip()
                break
        if len(first) > cls._MAX_CHARS:
            first = first[: cls._MAX_CHARS - 1].rstrip() + "…"
        return first

    def _on_enter(self, _event=None):
        self._cancel_job()
        self._show_job = self.widget.after(self._DELAY_MS, self._show)

    def _on_leave(self, _event=None):
        self._cancel_job()
        self._hide()

    def _cancel_job(self):
        if self._show_job:
            try:
                self.widget.after_cancel(self._show_job)
            except Exception:
                pass
            self._show_job = None

    def _show(self):
        if self.tooltip_window or not self.text:
            return
        try:
            import tkinter as tk
            x = self.widget.winfo_rootx() + 16
            y = self.widget.winfo_rooty() + self.widget.winfo_height() + 4
            # tk.Toplevel pur : rendu plus rapide qu'un CTkToplevel, evite
            # le flash gris. wm_overrideredirect supprime le cadre OS.
            tw = tk.Toplevel(self.widget)
            tw.withdraw()
            tw.wm_overrideredirect(True)
            tw.configure(bg="#0F172A")  # slate-900
            lbl = tk.Label(
                tw, text=self.text,
                bg="#0F172A", fg="#F8FAFC",
                font=("Segoe UI", 10),
                padx=10, pady=5,
                justify="left", wraplength=320,
                bd=0, highlightthickness=0,
            )
            lbl.pack()
            tw.update_idletasks()
            tw.wm_geometry(f"+{x}+{y}")
            tw.deiconify()
            self.tooltip_window = tw
        except Exception:
            self.tooltip_window = None

    def _hide(self):
        if self.tooltip_window:
            try:
                self.tooltip_window.destroy()
            except Exception:
                pass
            self.tooltip_window = None

    # Compat retro (au cas ou du code appelle encore .show / .hide)
    show = _show
    hide = _hide


class ModernCard(ctk.CTkFrame):
    """Carte moderne avec titre et contenu."""

    def __init__(self, parent, title, icon="", reset_callback=None, collapsible=False, collapsed=False, **kwargs):
        super().__init__(parent, fg_color=COLORS["bg_card"], corner_radius=12, **kwargs)

        self.is_collapsible = collapsible
        self.is_collapsed = collapsed

        # Header with reset button
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=16, pady=(16, 8))

        # Collapse button for collapsible cards
        if collapsible:
            self.collapse_btn = ctk.CTkButton(
                header,
                text="▼" if not collapsed else "▶",
                command=self._toggle_collapse,
                width=24,
                height=24,
                corner_radius=4,
                fg_color="transparent",
                hover_color=COLORS["border"],
                text_color=COLORS["text_muted"],
                font=("Segoe UI", 10)
            )
            self.collapse_btn.pack(side="left", padx=(0, 8))

        title_text = f"{icon}  {title}" if icon else title
        self.title_label = ctk.CTkLabel(
            header,
            text=title_text,
            font=("Segoe UI Semibold", 14),
            text_color=COLORS["text"]
        )
        self.title_label.pack(side="left")

        # Make header clickable for collapsible cards
        if collapsible:
            self.title_label.bind("<Button-1>", lambda e: self._toggle_collapse())

        # Reset button
        if reset_callback:
            ctk.CTkButton(
                header,
                text="↺",
                command=reset_callback,
                width=28,
                height=28,
                corner_radius=6,
                fg_color="transparent",
                hover_color=COLORS["border"],
                text_color=COLORS["text_muted"],
                font=("Segoe UI", 14)
            ).pack(side="right")

        # Separator
        self.separator = ctk.CTkFrame(self, height=1, fg_color=COLORS["border"])
        self.separator.pack(fill="x", padx=16, pady=4)

        # Content frame
        self.content = ctk.CTkFrame(self, fg_color="transparent")
        self.content.pack(fill="both", expand=True, padx=16, pady=(8, 16))

        # Apply initial collapsed state
        if collapsed:
            self.content.pack_forget()
            self.separator.pack_forget()

    def _toggle_collapse(self):
        """Bascule l'état replié/déplié de la carte."""
        if not self.is_collapsible:
            return

        self.is_collapsed = not self.is_collapsed
        if self.is_collapsed:
            self.content.pack_forget()
            self.separator.pack_forget()
            self.collapse_btn.configure(text="▶")
        else:
            self.separator.pack(fill="x", padx=16, pady=4)
            self.content.pack(fill="both", expand=True, padx=16, pady=(8, 16))
            self.collapse_btn.configure(text="▼")

    def expand(self):
        """Déplie la carte."""
        if self.is_collapsible and self.is_collapsed:
            self._toggle_collapse()

    def collapse(self):
        """Replie la carte."""
        if self.is_collapsible and not self.is_collapsed:
            self._toggle_collapse()


class AlbumMakerGUI(ctk.CTk):
    """Interface graphique principale moderne."""

    def __init__(self):
        super().__init__()

        self.title("AutoBook - Générateur d'Albums Photo")
        # Refonte 2026.2 : taille cible 1280x720, utilisable sur 13".
        # On choisit la plus petite de (1280, 0.85*screen) pour ne pas
        # exploser sur 27" mais s'adapter aux petits ecrans.
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        width = min(1366, int(screen_width * 0.85))
        height = min(820, int(screen_height * 0.85))
        x = (screen_width - width) // 2
        y = (screen_height - height) // 2
        self.geometry(f"{width}x{height}+{x}+{y}")
        self.minsize(1024, 600)

        # Set window icon
        self._set_icon()

        # Refonte 2026.2 : grid 3 colonnes (sidebar / center / preview).
        # Budget largeur sur 1366 px : sidebar 240 + center >=460 + preview 420
        # = 1120 (laisse ~246 px de respiration pour le centre).
        # row 0 = header (full width), row 1 = body (3 cols), row 2 = footer
        self.grid_columnconfigure(0, weight=0, minsize=44)    # sidebar
        self.grid_columnconfigure(1, weight=1, minsize=420)   # center (extensible)
        self.grid_columnconfigure(2, weight=0, minsize=380)   # preview (fixe)
        self.grid_rowconfigure(0, weight=0)   # header
        self.grid_rowconfigure(1, weight=1)   # body
        self.grid_rowconfigure(2, weight=0)   # footer

        # Load settings
        self.settings = Settings()
        self.settings.load_from_file()

        # Bibliotheque multi-projets (multi-sources)
        self.library = ProjectLibrary.load()

        # Mode UI : le toggle a ete supprime de l'IHM. On force UIMode.ADVANCED
        # (= toutes les cartes visibles) pour eviter que d'anciennes configs
        # persistees forcent un mode restrictif.
        self._ui_mode = UIMode.ADVANCED

        # Etat de traitement (Lot D : double-clic, annulation)
        self._busy = False
        self._cancel_event = threading.Event()

        # Variables
        self._init_variables()

        # Create UI
        self._create_ui()

        # Template variable
        self.template_var = ctk.StringVar(value="")

        # Toast manager
        self.toasts = ToastManager(self)

        # Raccourcis clavier (Lot A : Ctrl+1..5, Ctrl+G, Ctrl+N, Ctrl+S, Esc)
        self._register_shortcuts()

        # Etat initial des boutons d'action (Lot D)
        self._refresh_action_buttons()
        try:
            self.input_folder.trace_add("write", lambda *_: self._refresh_action_buttons())
            self.output_file.trace_add("write", lambda *_: self._refresh_action_buttons())
        except Exception:
            pass

        # Charge le projet courant si la bibliotheque en a un
        current = self.library.current()
        if current is not None:
            self.after(100, lambda: self._apply_project(current))

        # Hooks de rafraichissement preview
        self.after(200, self._wire_preview_refresh)

        # Sync StringVars -> OptionCardGroups (templates, wizard)
        self.after(250, self._wire_choice_group_sync)

        # Wizard au premier lancement (uniquement si bibliotheque vide)
        self.after(400, self._maybe_show_wizard)

    def _init_variables(self):
        """Initialise toutes les variables."""
        # === Paramètres de base ===
        self.input_folder = ctk.StringVar(value=str(self.settings.input_folder) if self.settings.input_folder else "")
        self.output_file = ctk.StringVar(value=str(self.settings.output_file))
        self.landscape_mode = ctk.BooleanVar(value=self.settings.landscape_mode)
        self.include_cover = ctk.BooleanVar(value=self.settings.include_cover)
        self.skip_missing_photos = ctk.BooleanVar(value=self.settings.skip_missing_photos)
        self.photos_per_page = ctk.IntVar(value=self.settings.photos_per_page)
        self.theme_name = ctk.StringVar(value=self.settings.theme_name)
        self.page_format = ctk.StringVar(value=self.settings.page_format)
        self.cover_image = ctk.StringVar(value=str(self.settings.cover_image) if self.settings.cover_image else "")

        # === Mise en page ===
        self.page_margin = ctk.IntVar(value=self.settings.page_margin)
        self.photo_spacing = ctk.IntVar(value=self.settings.photo_spacing)
        self.line_spacing = ctk.DoubleVar(value=self.settings.line_spacing)
        self.text_alignment = ctk.StringVar(value=self.settings.text_alignment)
        self.smart_mosaic = ctk.BooleanVar(value=getattr(self.settings, 'smart_mosaic', False))
        self.full_page_photos = ctk.BooleanVar(value=getattr(self.settings, 'full_page_photos', False))

        # === Typographie ===
        self.title_font_size = ctk.IntVar(value=self.settings.title_font_size)
        self.subtitle_font_size = ctk.IntVar(value=self.settings.subtitle_font_size)
        self.body_font_size = ctk.IntVar(value=self.settings.body_font_size)
        self.caption_font_size = ctk.IntVar(value=self.settings.caption_font_size)
        self.date_font_size = ctk.IntVar(value=getattr(self.settings, 'date_font_size', 12))
        self.location_font_size = ctk.IntVar(value=getattr(self.settings, 'location_font_size', 14))
        self.comment_font_size = ctk.IntVar(value=getattr(self.settings, 'comment_font_size', 10))
        self.paragraph_spacing = ctk.IntVar(value=getattr(self.settings, 'paragraph_spacing', 10))

        # === Impression ===
        self.print_margins = ctk.BooleanVar(value=self.settings.print_margins)
        self.crop_marks = ctk.BooleanVar(value=self.settings.crop_marks)
        self.bleed_marks = ctk.BooleanVar(value=getattr(self.settings, 'bleed_marks', False))
        self.book_mode = ctk.BooleanVar(value=self.settings.book_mode)
        self.auto_sort = ctk.StringVar(value=self.settings.auto_sort)

        # === Groupement et organisation ===
        self.group_by = ctk.StringVar(value=getattr(self.settings, 'group_by', 'step'))
        self.use_folder_names = ctk.BooleanVar(value=getattr(self.settings, 'use_folder_names', False))
        self.include_toc = ctk.BooleanVar(value=getattr(self.settings, 'include_toc', False))
        self.date_format = ctk.StringVar(value=getattr(self.settings, 'date_format', '%d/%m/%Y'))
        self.enable_comments = ctk.BooleanVar(value=getattr(self.settings, 'enable_comments', False))

        # === Alignement photos ===
        self.center_images = ctk.BooleanVar(value=getattr(self.settings, 'center_images', True))
        self.horizontal_alignment = ctk.StringVar(value=getattr(self.settings, 'horizontal_alignment', 'center'))
        self.vertical_alignment = ctk.StringVar(value=getattr(self.settings, 'vertical_alignment', 'center'))
        self.edge_alignment = ctk.StringVar(value=getattr(self.settings, 'edge_alignment', 'none'))
        # Refonte 2026.10 : alignement DEDIE a la photo de couverture (page 1)
        self.cover_h_align = ctk.StringVar(value=getattr(self.settings, 'cover_h_align', 'center'))
        self.cover_v_align = ctk.StringVar(value=getattr(self.settings, 'cover_v_align', 'center'))
        self.text_columns = ctk.StringVar(value=str(getattr(self.settings, 'text_columns', 1)))
        self.show_center_lines = ctk.BooleanVar(value=False)

        # === Style des photos ===
        self.photo_border_width = ctk.DoubleVar(value=getattr(self.settings, 'photo_border_width', 0))
        self.photo_border_color = ctk.StringVar(value=getattr(self.settings, 'photo_border_color', '#000000'))
        self.photo_border_radius = ctk.DoubleVar(value=getattr(self.settings, 'photo_border_radius', 0))
        self.photo_shadow = ctk.BooleanVar(value=getattr(self.settings, 'photo_shadow', False))

        # === Refonte 2026.8 : options enrichies ===
        # Texte
        self.title_color = ctk.StringVar(value=getattr(self.settings, 'title_color', '#0F172A'))
        self.body_color = ctk.StringVar(value=getattr(self.settings, 'body_color', '#0F172A'))
        self.title_italic = ctk.BooleanVar(value=getattr(self.settings, 'title_italic', False))
        self.title_underline = ctk.BooleanVar(value=getattr(self.settings, 'title_underline', False))
        # Photos
        self.photo_opacity = ctk.DoubleVar(value=getattr(self.settings, 'photo_opacity', 1.0))
        self.photo_rotation = ctk.IntVar(value=getattr(self.settings, 'photo_rotation', 0))
        self.photo_filter = ctk.StringVar(value=getattr(self.settings, 'photo_filter', 'none'))
        # Layout
        self.show_page_numbers = ctk.BooleanVar(value=getattr(self.settings, 'show_page_numbers', False))
        self.header_text = ctk.StringVar(value=getattr(self.settings, 'header_text', ''))
        self.footer_text = ctk.StringVar(value=getattr(self.settings, 'footer_text', ''))
        self.decorative_border = ctk.BooleanVar(value=getattr(self.settings, 'decorative_border', False))

        # === Filigrane ===
        self.watermark_text = ctk.StringVar(value=getattr(self.settings, 'watermark_text', ''))
        self.watermark_opacity = ctk.DoubleVar(value=getattr(self.settings, 'watermark_opacity', 0.3))
        self.watermark_font_size = ctk.IntVar(value=getattr(self.settings, 'watermark_font_size', 36))
        # Refonte 2026.6 : nouvelles options filigrane
        self.watermark_position = ctk.StringVar(value=getattr(self.settings, 'watermark_position', 'center'))
        self.watermark_rotation = ctk.IntVar(value=getattr(self.settings, 'watermark_rotation', 0))
        self.watermark_color = ctk.StringVar(value=getattr(self.settings, 'watermark_color', '#000000'))
        self.watermark_bold = ctk.BooleanVar(value=getattr(self.settings, 'watermark_bold', False))
        self.watermark_italic = ctk.BooleanVar(value=getattr(self.settings, 'watermark_italic', True))

        # === Qualité et Performance ===
        self.pdf_quality = ctk.StringVar(value=getattr(self.settings, 'pdf_quality', 'high'))
        self.use_cache = ctk.BooleanVar(value=getattr(self.settings, 'use_cache', True))
        self.cache_quality = ctk.IntVar(value=getattr(self.settings, 'cache_quality', 85))
        self.max_workers = ctk.IntVar(value=getattr(self.settings, 'max_workers', 4))

        # === Génération automatique des titres ===
        self.auto_titles_enabled = ctk.BooleanVar(value=getattr(self.settings, 'auto_titles_enabled', False))
        self.auto_titles_template = ctk.StringVar(value=getattr(self.settings, 'auto_titles_template', '{Lieu} — {Date}'))
        self.auto_titles_fallback = ctk.StringVar(value=getattr(self.settings, 'auto_titles_fallback', '{Nom}'))
        self.auto_titles_clean_indices = ctk.BooleanVar(value=getattr(self.settings, 'auto_titles_clean_indices', True))
        self.auto_titles_normalize_dates = ctk.BooleanVar(value=getattr(self.settings, 'auto_titles_normalize_dates', True))
        self.auto_titles_capitalize = ctk.BooleanVar(value=getattr(self.settings, 'auto_titles_capitalize', True))

        # === État de l'interface ===
        self.status_text = ctk.StringVar(value="Prêt")

    def _create_ui(self):
        """Crée l'interface utilisateur (refonte 2026.2 : 3 zones + tabs + stepper).

        Layout :
            row 0  ────────── HEADER (full width, 48px) ─────────────
            row 1  [sidebar] [   center (tabs + stepper)  ] [preview]
            row 2  ────────── FOOTER (status + progress bar) ────────

            Le bouton "Générer" est en .place() bas-droite (sticky).
        """
        # ────────────── Header (row 0, full width) ──────────────
        self._create_header()

        # ────────────── Sidebar gauche (row 1, col 0) ──────────────
        # La sidebar est créée d'abord (parent=self), puis le ProjectLibraryPanel
        # est créé directement avec parent=sidebar pour éviter tout re-parenting.
        self.sidebar = CollapsibleSidebar(
            self,
            content_widget=None,
            title="Projets",
        )
        self.library_panel = ProjectLibraryPanel(
            self.sidebar,
            library=self.library,
            on_load=self._apply_project,
            on_save_current=self._capture_current_as_project,
            on_new=self._make_new_project,
            on_generate_all=self._generate_all_projects,
            compact_layout=True,
        )
        self.sidebar.set_content(self.library_panel)
        self.sidebar.grid(row=1, column=0, sticky="nsw")

        # ────────────── Preview pane (row 1, col 2) ──────────────
        # D-05 : on transmet is_busy_callback pour suspendre le render preview
        # pendant une generation principale (race condition cache + tempfile).
        # Width 380 (au lieu de 480) : compacite 13" et evite la collision
        # avec le sticky button "Generer".
        self.preview_pane = PreviewPane(
            self,
            render_callback=self._render_preview_pdf,
            estimator_callback=self._estimate_album,
            is_busy_callback=lambda: getattr(self, "_busy", False),
            config_callback=self._preview_live_config,
            width=380,
        )
        self.preview_pane.grid(row=1, column=2, sticky="nsew",
                                padx=(SPACING["sm"], SPACING["base"]),
                                pady=SPACING["sm"])

        # ────────────── Centre : tabs + stepper (row 1, col 1) ──────────────
        center_frame = ctk.CTkFrame(self, fg_color=COLORS["bg_light"],
                                     corner_radius=0)
        center_frame.grid(row=1, column=1, sticky="nsew",
                          padx=SPACING["sm"], pady=SPACING["sm"])
        center_frame.grid_rowconfigure(0, weight=1)   # tabs : flexible
        center_frame.grid_rowconfigure(1, weight=0)   # stepper : fixed
        center_frame.grid_columnconfigure(0, weight=1)

        # Pour compatibilite : main_container est l'ancien scroll, ici on l'utilise
        # uniquement comme conteneur pour le drop_zone si besoin
        self.main_container = center_frame

        # CTkTabview = 5 onglets thématiques
        self.tabs = ctk.CTkTabview(
            center_frame,
            fg_color=COLORS["bg_light"],
            segmented_button_fg_color=COLORS["bg_card"],
            segmented_button_selected_color=DS_COLORS["primary"],
            segmented_button_selected_hover_color=DS_COLORS["primary_hover"],
            segmented_button_unselected_color=COLORS["bg_card"],
            segmented_button_unselected_hover_color=DS_COLORS["bg_hover"],
            text_color=DS_COLORS["text"],
            corner_radius=RADIUS["lg"],
            anchor="nw",
        )
        self.tabs.grid(row=0, column=0, sticky="nsew")

        # Définition des 5 onglets. Labels courts pour tenir en 1024 px ;
        # le numéro de l'étape est déjà visible dans le stepper en dessous.
        TAB_SOURCE = "Source"
        TAB_LAYOUT = "Layout"
        TAB_STYLE = "Style"
        TAB_TEXT = "Texte"
        TAB_EXPORT = "Export"
        for name in (TAB_SOURCE, TAB_LAYOUT, TAB_STYLE, TAB_TEXT, TAB_EXPORT):
            self.tabs.add(name)
        self._tab_names = [TAB_SOURCE, TAB_LAYOUT, TAB_STYLE, TAB_TEXT, TAB_EXPORT]

        # Helper : transformer chaque tab en CTkScrollableFrame interne.
        # Refonte 2026.9 : scrollbar plus visible (14 px de large, couleur
        # primary au survol, fond accent sur le rail) — le defaut CTk etait
        # presque invisible.
        def _scroll_for(tab_name: str) -> ctk.CTkScrollableFrame:
            host = self.tabs.tab(tab_name)
            scroll = ctk.CTkScrollableFrame(
                host, fg_color="transparent",
                # Rail (background of scrollbar)
                scrollbar_fg_color=DS_COLORS["bg_hover"],
                # Pouce (le morceau qu'on attrape)
                scrollbar_button_color=DS_COLORS["border_strong"],
                scrollbar_button_hover_color=DS_COLORS["primary"],
            )
            scroll.pack(fill="both", expand=True)
            # CTk expose le scrollbar interne via ._scrollbar, on en profite
            # pour le rendre plus large (14 px au lieu de 8) pour qu'il soit
            # facile a attraper.
            try:
                scroll._scrollbar.configure(width=14)
            except Exception:
                pass
            return scroll

        src_host = _scroll_for(TAB_SOURCE)
        layout_host = _scroll_for(TAB_LAYOUT)
        style_host = _scroll_for(TAB_STYLE)
        text_host = _scroll_for(TAB_TEXT)
        export_host = _scroll_for(TAB_EXPORT)

        # ───── Onglet 1 — Source (entrée + photos + sortie) ─────
        self._create_source_card(src_host)
        self._create_output_card(src_host)
        self._create_photos_card(src_host)

        # ───── Onglet 2 — Mise en page (format + alignement) ─────
        self._create_layout_card(layout_host)
        self._create_alignment_card(layout_host)

        # ───── Onglet 3 — Style (template + photo style + filigrane) ─────
        self._create_template_card(style_host)
        self._create_photo_style_card(style_host)
        self._create_watermark_card(style_host)

        # ───── Onglet 4 — Texte (typo + titres auto + organisation) ─────
        self._create_typography_card(text_host)
        self._create_auto_titles_card(text_host)
        self._create_content_card(text_host)

        # ───── Onglet 5 — Export (impression + perf + qualité) ─────
        self._create_print_card(export_host)
        self._create_performance_card(export_host)
        self._create_quality_card(export_host)

        # ────────────── Stepper sous les onglets ──────────────
        # Labels courts pour eviter le tronquage en 1024 px de large.
        self.stepper = Stepper(
            center_frame,
            steps=["Source", "Layout", "Style", "Texte", "Export"],
            current=0,
            on_step_click=self._goto_tab,
        )
        self.stepper.grid(row=1, column=0, sticky="ew",
                          padx=SPACING["base"],
                          pady=(SPACING["xs"], SPACING["sm"]))

        # Synchronise le stepper quand l'utilisateur change d'onglet
        self._wire_tabs_to_stepper()

        # ────────────── Footer (row 2, full width) ──────────────
        self._create_footer()

        # ────────────── Bouton Générer sticky (place absolute) ──────────────
        self._create_sticky_generate_button()

    def _set_icon(self):
        """Configure l'icône de la fenêtre."""
        try:
            if getattr(sys, 'frozen', False):
                # Mode exécutable PyInstaller
                base = Path(sys._MEIPASS)
            else:
                # Mode développement - remonter à la racine du projet
                base = Path(__file__).parent.parent.parent

            icon_path = base / "assets" / "icons" / "icon.ico"

            if icon_path.exists():
                self.iconbitmap(str(icon_path))
                # Also set for taskbar on Windows
                self.after(200, lambda: self.iconbitmap(str(icon_path)))
        except Exception:
            pass  # Ignore icon errors silently

    # ==================== Reset Methods ====================

    def _reset_layout(self):
        """Réinitialise les paramètres de mise en page."""
        self.page_format.set("A4")
        self.landscape_mode.set(True)
        self.photos_per_page.set(2)
        self.page_margin.set(20)
        self.photo_spacing.set(8)
        self.log("Mise en page réinitialisée")

    def _reset_photos(self):
        """Réinitialise les options photos."""
        self.include_cover.set(True)
        self.skip_missing_photos.set(True)
        self.auto_sort.set("date")
        self.log("Options photos réinitialisées")

    def _reset_typography(self):
        """Réinitialise la typographie."""
        self.title_font_size.set(24)
        self.subtitle_font_size.set(16)
        self.body_font_size.set(11)
        self.caption_font_size.set(9)
        self.text_alignment.set("left")
        self.text_columns.set("1")
        self.line_spacing.set(1.2)
        self.log("Typographie réinitialisée")

    def _reset_print(self):
        """Réinitialise les options d'impression."""
        self.print_margins.set(False)
        self.crop_marks.set(False)
        self.bleed_marks.set(False)
        self.book_mode.set(False)
        self.log("Options d'impression réinitialisées")

    def _reset_alignment(self):
        """Réinitialise l'alignement des photos."""
        self.horizontal_alignment.set("center")
        self.vertical_alignment.set("center")
        self.edge_alignment.set("none")
        self.log("Alignement réinitialisé")

    # ==================== Utility Methods ====================

    # Mention standard pour les options visibles dans l'apercu mais pas
    # encore appliquees au PDF final (B-01/B-02, Lot A audit). Les controles
    # correspondants sont desactives pour ne pas tromper l'utilisateur.
    _TODO_NOTE = ("Options grisees : pas encore appliquees au PDF final "
                  "(apercu uniquement).")

    def _add_todo_note(self, parent):
        """Ajoute la mention standard sous un bloc d'options non cablees."""
        ctk.CTkLabel(
            parent, text=self._TODO_NOTE,
            font=("Segoe UI", 9, "italic"),
            text_color=COLORS["text_muted"],
            wraplength=420, justify="left",
        ).pack(anchor="w", pady=(2, 0))

    def _mm_to_px(self, mm: float) -> int:
        """Convertit mm en pixels (72 DPI pour PDF)."""
        return int(mm * 72 / 25.4)

    def _format_mm_px(self, mm: int) -> str:
        """Formate mm avec sa correspondance en px."""
        px = self._mm_to_px(mm)
        return f"{mm}mm ({px}px)"

    def _build_theme_cards(self):
        """Construit une grille de cartes-thème avec swatches visibles.

        Chaque carte = 1 thème : nom + pastilles "primaire / accent / fond"
        + un mini-mockup (titre stylise + ligne sous-titre) qui montre comment
        les couleurs s'organisent sur une page.
        """
        names = get_theme_names()
        cols = 3
        for c in range(cols):
            self.theme_cards_frame.grid_columnconfigure(c, weight=1)

        for idx, name in enumerate(names):
            theme = get_theme(name) or {}
            primary = theme.get("primary_color", "#333333")
            accent  = theme.get("accent_color",  "#3B82F6")
            bg      = theme.get("background_color", "#FFFFFF")
            text_c  = theme.get("text_color", "#0F172A")

            card = ctk.CTkFrame(
                self.theme_cards_frame,
                fg_color=DS_COLORS["bg_card"],
                border_color=DS_COLORS["border"],
                border_width=1,
                corner_radius=10,
            )
            r, c = divmod(idx, cols)
            card.grid(row=r, column=c, padx=4, pady=4, sticky="nsew")

            # Mini-mockup (cadre bg + titre primaire + bande accent)
            mockup = ctk.CTkFrame(
                card, fg_color=bg, height=44, corner_radius=6,
                border_color=DS_COLORS["border"], border_width=1,
            )
            mockup.pack(fill="x", padx=8, pady=(8, 6))
            mockup.pack_propagate(False)
            ctk.CTkLabel(
                mockup, text="Titre", font=("Segoe UI", 11, "bold"),
                text_color=primary, fg_color="transparent",
            ).place(relx=0.5, rely=0.32, anchor="center")
            ctk.CTkFrame(
                mockup, fg_color=accent, height=3, corner_radius=2,
            ).place(relx=0.5, rely=0.70, relwidth=0.55, anchor="center")

            # Nom du thème
            ctk.CTkLabel(
                card, text=name, font=("Segoe UI", 11, "bold"),
                text_color=DS_COLORS["text"],
            ).pack(anchor="w", padx=8)

            # Rangee de 4 pastilles (primaire / accent / fond / texte)
            swatches = ctk.CTkFrame(card, fg_color="transparent")
            swatches.pack(fill="x", padx=8, pady=(2, 8))
            for col_hex, lbl in [
                (primary, "P"),
                (accent,  "A"),
                (bg,      "F"),
                (text_c,  "T"),
            ]:
                wrap = ctk.CTkFrame(swatches, fg_color="transparent")
                wrap.pack(side="left", padx=(0, 6))
                ctk.CTkFrame(
                    wrap, fg_color=col_hex, width=18, height=18,
                    corner_radius=4,
                    border_color=DS_COLORS["border_strong"], border_width=1,
                ).pack(side="left")
                ctk.CTkLabel(
                    wrap, text=lbl, font=("Segoe UI", 9),
                    text_color=DS_COLORS["text_muted"],
                ).pack(side="left", padx=(2, 0))

            # Clic = selection. On bind sur tous les enfants pour que le clic
            # soit detecte ou qu'on clique.
            def _make_handler(theme_n=name):
                def _h(_e=None):
                    self.theme_name.set(theme_n)
                    self._update_theme_preview(theme_n)
                return _h
            handler = _make_handler()
            for w in (card, mockup, swatches):
                try:
                    w.bind("<Button-1>", handler)
                except Exception:
                    pass
            for w in card.winfo_children():
                try:
                    w.bind("<Button-1>", handler)
                except Exception:
                    pass

            self._theme_card_widgets[name] = card

        self._refresh_theme_selection()

    def _refresh_theme_selection(self):
        """Met en evidence la carte du theme courant (bordure primaire epaisse)."""
        current = self.theme_name.get()
        for n, card in self._theme_card_widgets.items():
            try:
                if n == current:
                    card.configure(
                        border_color=DS_COLORS["primary"], border_width=2,
                        fg_color=DS_COLORS["bg_selected"],
                    )
                else:
                    card.configure(
                        border_color=DS_COLORS["border"], border_width=1,
                        fg_color=DS_COLORS["bg_card"],
                    )
            except Exception:
                pass

    def _update_theme_preview(self, theme_name: str):
        """Mise a jour de l'apercu thème (compat retro : utilise par le wizard
        et certains presets). Avec la nouvelle UI a base de cartes-thème, le
        seul effet visible est de redessiner l'apercu temps reel cote droit.
        """
        # Compat retro : si l'ancien theme_preview_frame existe encore (pas
        # le cas avec la refonte), on ne fait rien.
        try:
            if hasattr(self, "_theme_card_widgets"):
                self._refresh_theme_selection()
        except Exception:
            pass
        # Force le rafraichissement de l'apercu PDF (couleurs du theme).
        try:
            if hasattr(self, "preview_pane"):
                self.preview_pane.schedule_refresh()
        except Exception:
            pass

    def _create_header(self):
        """Crée l'en-tête compact (refonte 2026.2 : 48px, plein écran).

        Contient :
        - À gauche : titre "AutoBook" + nom du projet courant (·)
        - À droite : ModeToggle + bouton Ctrl+K (palette) + bouton ⚙ (menu)
        """
        header = ctk.CTkFrame(
            self, fg_color=COLORS["primary"],
            corner_radius=0, height=52,
        )
        header.grid(row=0, column=0, columnspan=3, sticky="ew")
        header.grid_propagate(False)

        # Bloc titre a gauche
        title_frame = ctk.CTkFrame(header, fg_color="transparent")
        title_frame.pack(side="left", padx=SPACING["base"],
                          pady=SPACING["xs"])

        ctk.CTkLabel(
            title_frame, text="AutoBook",
            font=("Segoe UI Bold", 18),
            text_color="white", anchor="w",
        ).pack(side="left")

        # Nom du projet courant (mis à jour ailleurs)
        self._header_project_lbl = ctk.CTkLabel(
            title_frame,
            text="",
            font=FONTS["caption"],
            text_color="#E0E7FF",
        )
        self._header_project_lbl.pack(side="left", padx=(SPACING["sm"], 0))

        # Bloc droite : actions + mode
        right_block = ctk.CTkFrame(header, fg_color="transparent")
        right_block.pack(side="right", padx=SPACING["base"],
                          pady=SPACING["xs"])

        # Bouton "recherche" (= palette de commandes Ctrl+K) — l'icone
        # loupe est plus explicite qu'un raccourci clavier obscur. Le texte
        # "Rechercher" en clair, le raccourci visible en complement.
        self._header_search_icon = IconLoader.get(
            "search", size=16, color="white",
        )
        search_btn = ctk.CTkButton(
            right_block,
            text="  Rechercher" if self._header_search_icon else "⌕  Rechercher",
            image=self._header_search_icon, compound="left",
            command=self.open_command_palette,
            width=120, height=28,
            corner_radius=RADIUS["pill"],
            fg_color="transparent", text_color="white",
            hover_color=DS_COLORS["primary_hover"],
            border_width=1, border_color="#A5BCFC",
            font=FONTS["label_sm"],
        )
        search_btn.pack(side="right", padx=(SPACING["xs"], 0))
        ModernToolTip(
            search_btn,
            "Palette de commandes (Ctrl+K)\n\n"
            "Tape pour chercher et lancer n'importe quelle action : "
            "changer de mode, generer l'album, ouvrir un projet, "
            "naviguer entre les onglets, etc. — sans souris."
        )

        # Mode toggle SUPPRIME : il n'avait pas d'impact visible. Toutes les
        # cartes sont desormais affichees en permanence (= mode "Avance" par
        # defaut). Le ModeToggle n'est plus instancie. _ui_mode reste lu dans
        # la persistance pour ne pas casser les anciennes configs, mais il
        # est force a UIMode.ADVANCED ci-dessous (voir _ui_mode init).
        # On garde uniquement le bouton "Rechercher" a droite du header.

    def _refresh_header_project_label(self) -> None:
        """Met à jour le sous-titre du header avec le nom du projet courant."""
        try:
            cur = self.library.current() if hasattr(self, "library") else None
            txt = f"· {cur.name}" if cur is not None else "· Sans projet"
            if hasattr(self, "_header_project_lbl"):
                self._header_project_lbl.configure(text=txt)
        except Exception:
            pass

    def _create_source_card(self, parent):
        """Carte source de données."""
        card = ModernCard(parent, "Source de données", "📁")
        card.pack(fill="x", pady=(0, 10))

        # Input folder
        ctk.CTkLabel(card.content, text="Dossier Polarsteps:", font=("Segoe UI", 12)).pack(anchor="w")

        input_frame = ctk.CTkFrame(card.content, fg_color="transparent")
        input_frame.pack(fill="x", pady=(4, 12))

        self.input_entry = ctk.CTkEntry(
            input_frame,
            textvariable=self.input_folder,
            placeholder_text="Sélectionnez le dossier contenant trip.json...",
            height=38,
            corner_radius=8
        )
        self.input_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))

        ctk.CTkButton(
            input_frame,
            text="Parcourir",
            command=self.browse_input,
            width=100,
            height=38,
            corner_radius=8,
            fg_color=COLORS["secondary"],
            hover_color=COLORS["text"]
        ).pack(side="right")

        # Cover image
        ctk.CTkLabel(card.content, text="Image de couverture (optionnel):", font=("Segoe UI", 12)).pack(anchor="w")

        cover_frame = ctk.CTkFrame(card.content, fg_color="transparent")
        cover_frame.pack(fill="x", pady=(4, 0))

        self.cover_entry = ctk.CTkEntry(
            cover_frame,
            textvariable=self.cover_image,
            placeholder_text="Image personnalisée pour la couverture...",
            height=38,
            corner_radius=8
        )
        self.cover_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))

        ctk.CTkButton(
            cover_frame,
            text="Parcourir",
            command=self.browse_cover,
            width=100,
            height=38,
            corner_radius=8,
            fg_color=COLORS["secondary"],
            hover_color=COLORS["text"]
        ).pack(side="right")

    def _create_output_card(self, parent):
        """Carte fichier de sortie."""
        card = ModernCard(parent, "Fichier de sortie", "💾")
        card.pack(fill="x", pady=(0, 10))

        ctk.CTkLabel(card.content, text="Fichier PDF:", font=("Segoe UI", 12)).pack(anchor="w")

        output_frame = ctk.CTkFrame(card.content, fg_color="transparent")
        output_frame.pack(fill="x", pady=(4, 0))

        self.output_entry = ctk.CTkEntry(
            output_frame,
            textvariable=self.output_file,
            placeholder_text="Chemin du fichier PDF...",
            height=38,
            corner_radius=8
        )
        self.output_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))

        ctk.CTkButton(
            output_frame,
            text="Parcourir",
            command=self.browse_output,
            width=100,
            height=38,
            corner_radius=8,
            fg_color=COLORS["secondary"],
            hover_color=COLORS["text"]
        ).pack(side="right")

    def _create_layout_card(self, parent):
        """Carte mise en page."""
        card = ModernCard(parent, "Mise en page", "📐", reset_callback=self._reset_layout)
        card.pack(fill="x", pady=(0, 10))

        # Grid for options
        grid = ctk.CTkFrame(card.content, fg_color="transparent")
        grid.pack(fill="x")
        grid.grid_columnconfigure((0, 1), weight=1)

        # Page format — cartes-vignettes visuelles (refonte UX 2026)
        ctk.CTkLabel(
            grid, text="Format papier :",
            font=FONTS["label"], text_color=DS_COLORS["text"],
        ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(8, 4))

        available = set(Settings.PAGE_FORMATS.keys())
        format_choices = [c for c in PAGE_FORMAT_CHOICES if c.value in available]
        for fmt in available:
            if not any(c.value == fmt for c in format_choices):
                format_choices.append(OptionChoice(
                    value=fmt, label=fmt, icon="layout-grid",
                    description=f"Format {fmt}",
                ))
        self.format_group = OptionCardGroup(
            grid, choices=format_choices,
            selected_value=self.page_format.get(),
            on_change=lambda v: (self.page_format.set(v),
                                  self.on_page_format_changed(v)),
            columns=4, card_width=180, card_height=240,
            accent_color=GROUPS[GroupKey.LAYOUT]["accent"],
        )
        self.format_group.grid(row=1, column=0, columnspan=2, sticky="ew",
                                 pady=(0, 8))
        format_menu = self.format_group  # compat

        # Orientation
        ctk.CTkLabel(grid, text="Orientation:", font=("Segoe UI", 12)).grid(row=2, column=0, sticky="w", pady=4)
        self.orientation_switch = ctk.CTkSwitch(
            grid,
            text="Paysage",
            variable=self.landscape_mode,
            onvalue=True,
            offvalue=False,
            command=self.on_page_format_changed
        )
        self.orientation_switch.grid(row=2, column=1, sticky="e", pady=4)

        # Photos per page (1-9 pour différentes dispositions)
        ctk.CTkLabel(grid, text="Photos/page:", font=("Segoe UI", 12)).grid(row=3, column=0, sticky="w", pady=4)
        photos_frame = ctk.CTkFrame(grid, fg_color="transparent")
        photos_frame.grid(row=3, column=1, sticky="e", pady=4)

        self.photos_slider = ctk.CTkSlider(
            photos_frame,
            from_=1,
            to=9,
            number_of_steps=8,
            variable=self.photos_per_page,
            width=120
        )
        self.photos_slider.pack(side="left", padx=(0, 8))

        self.photos_label = ctk.CTkLabel(photos_frame, text=str(self.photos_per_page.get()), width=30)
        self.photos_label.pack(side="left")
        self.photos_per_page.trace_add("write", lambda *_: self.photos_label.configure(text=str(int(self.photos_per_page.get()))))

        # Margins with mm/px
        ctk.CTkLabel(grid, text="Marge:", font=("Segoe UI", 12)).grid(row=4, column=0, sticky="w", pady=4)
        margin_frame = ctk.CTkFrame(grid, fg_color="transparent")
        margin_frame.grid(row=4, column=1, sticky="e", pady=4)

        self.margin_slider = ctk.CTkSlider(
            margin_frame,
            from_=5,
            to=50,
            variable=self.page_margin,
            width=100
        )
        self.margin_slider.pack(side="left", padx=(0, 8))

        self.margin_label = ctk.CTkLabel(margin_frame, text=self._format_mm_px(self.page_margin.get()), width=80)
        self.margin_label.pack(side="left")
        self.page_margin.trace_add("write", lambda *_: self.margin_label.configure(text=self._format_mm_px(int(self.page_margin.get()))))

        # Spacing with mm/px
        ctk.CTkLabel(grid, text="Espacement:", font=("Segoe UI", 12)).grid(row=5, column=0, sticky="w", pady=4)
        spacing_frame = ctk.CTkFrame(grid, fg_color="transparent")
        spacing_frame.grid(row=5, column=1, sticky="e", pady=4)

        self.spacing_slider = ctk.CTkSlider(
            spacing_frame,
            from_=2,
            to=20,
            variable=self.photo_spacing,
            width=100
        )
        self.spacing_slider.pack(side="left", padx=(0, 8))

        self.spacing_label = ctk.CTkLabel(spacing_frame, text=self._format_mm_px(self.photo_spacing.get()), width=80)
        self.spacing_label.pack(side="left")
        self.photo_spacing.trace_add("write", lambda *_: self.spacing_label.configure(text=self._format_mm_px(int(self.photo_spacing.get()))))

        # ─── Presets mise en page ──────────────────────────────────────
        # Libelle a gauche + bouton "+ Sauver mon preset" a droite.
        # L'utilisateur peut ainsi sauver sa config courante comme preset
        # personnel persistant (~/.autobook/layout_presets.json).
        header_row = ctk.CTkFrame(card.content, fg_color="transparent")
        header_row.pack(fill="x", pady=(12, 4))
        ctk.CTkLabel(
            header_row, text="Presets mise en page :",
            font=("Segoe UI", 11, "bold"), text_color=DS_COLORS["text"],
            anchor="w",
        ).pack(side="left")

        ctk.CTkButton(
            header_row, text="+ Sauver mon preset",
            command=self._save_layout_preset_dialog,
            width=160, height=24, corner_radius=6,
            font=("Segoe UI", 10),
            fg_color="transparent",
            text_color=GROUPS[GroupKey.LAYOUT]["accent"],
            hover_color=DS_COLORS["bg_hover"],
            border_width=1,
            border_color=GROUPS[GroupKey.LAYOUT]["accent"],
        ).pack(side="right")

        # Conteneur des boutons (presets de base + ceux de l'utilisateur)
        self._layout_presets_frame = ctk.CTkFrame(
            card.content, fg_color="transparent",
        )
        self._layout_presets_frame.pack(fill="x", anchor="w")

        # Label "Preset actif : ..." — feedback texte explicite quand on
        # clique un preset, pour que l'utilisateur SACHE ce qui s'est applique.
        self._layout_active_lbl = ctk.CTkLabel(
            card.content, text="Preset actif : aucun (reglages manuels)",
            font=("Segoe UI", 10, "italic"),
            text_color=DS_COLORS["text_muted"],
            anchor="w",
        )
        self._layout_active_lbl.pack(anchor="w", pady=(4, 0))

        # ─── Refonte 2026.8 : extras layout ─────────────────────────────
        # Numerotation, header / footer texte, bordure decorative.
        ctk.CTkLabel(
            card.content, text="Extras de page :",
            font=("Segoe UI", 11, "bold"),
            text_color=DS_COLORS["text"],
        ).pack(anchor="w", pady=(12, 4))

        ctk.CTkCheckBox(
            card.content, text="Afficher les numéros de page",
            variable=self.show_page_numbers, corner_radius=4,
        ).pack(anchor="w", pady=2)

        # B-01 (Lot A) : le cadre decoratif n'est pas encore rendu dans le
        # PDF final — controle desactive en attendant l'implementation.
        ctk.CTkCheckBox(
            card.content, text="Cadre décoratif autour de la page (bientôt)",
            variable=self.decorative_border, corner_radius=4,
            state="disabled",
        ).pack(anchor="w", pady=2)
        self._add_todo_note(card.content)

        # Header / footer text — input courts
        hdr_grid = ctk.CTkFrame(card.content, fg_color="transparent")
        hdr_grid.pack(fill="x", pady=(6, 0))
        hdr_grid.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(hdr_grid, text="En-tête :",
                      font=("Segoe UI", 11)).grid(row=0, column=0, sticky="w", pady=2)
        ctk.CTkEntry(
            hdr_grid, textvariable=self.header_text,
            placeholder_text="Ex: Album famille — Été 2025",
            height=28, corner_radius=6,
        ).grid(row=0, column=1, sticky="ew", padx=(8, 0), pady=2)
        ctk.CTkLabel(hdr_grid, text="Pied de page :",
                      font=("Segoe UI", 11)).grid(row=1, column=0, sticky="w", pady=2)
        ctk.CTkEntry(
            hdr_grid, textvariable=self.footer_text,
            placeholder_text="Ex: © Mon nom 2026",
            height=28, corner_radius=6,
        ).grid(row=1, column=1, sticky="ew", padx=(8, 0), pady=2)

        # Builtins on instance pour merge avec les user-presets a chaque
        # rafraichissement (cf. _render_layout_presets).
        self._builtin_layout_presets = {
            "Carnet":     {"landscape": False, "ppp": 2, "margin": 15, "spacing": 6,
                              "desc": "Portrait 2 photos/page — journal de voyage"},
            "Album std":  {"landscape": False, "ppp": 4, "margin": 12, "spacing": 5,
                              "desc": "Portrait 4 photos/page — album classique"},
            "Mosaique":   {"landscape": False, "ppp": 6, "margin": 8,  "spacing": 4,
                              "desc": "Portrait 6 photos/page — dense"},
            "Planche 9":  {"landscape": False, "ppp": 9, "margin": 6,  "spacing": 3,
                              "desc": "Portrait 9 photos/page — index photo"},
            "Panorama":   {"landscape": True,  "ppp": 1, "margin": 10, "spacing": 0,
                              "desc": "Paysage pleine page — photo unique"},
            "Cinema":     {"landscape": True,  "ppp": 4, "margin": 12, "spacing": 6,
                              "desc": "Paysage 4 photos/page — cinematique"},
        }
        self._render_layout_presets()

    def _create_photos_card(self, parent):
        """Carte options photos."""
        card = ModernCard(parent, "Options photos", "🖼️", reset_callback=self._reset_photos)
        card.pack(fill="x", pady=(0, 10))

        # Checkboxes with tooltips
        cover_cb = ctk.CTkCheckBox(
            card.content,
            text="Inclure page de couverture",
            variable=self.include_cover,
            corner_radius=4
        )
        cover_cb.pack(anchor="w", pady=4)
        ModernToolTip(cover_cb, "Ajoute une page de couverture avec le titre du voyage et une photo")

        skip_cb = ctk.CTkCheckBox(
            card.content,
            text="Ignorer photos manquantes",
            variable=self.skip_missing_photos,
            corner_radius=4
        )
        skip_cb.pack(anchor="w", pady=4)
        ModernToolTip(skip_cb, "Continue la génération même si certaines photos sont introuvables")

        # Tri des photos — cartes-vignettes visuelles (refonte UX 2026)
        ctk.CTkLabel(
            card.content, text="Tri des photos :",
            font=FONTS["label"], text_color=DS_COLORS["text"],
        ).pack(anchor="w", pady=(12, 4))
        self.sort_group = OptionCardGroup(
            card.content, choices=SORT_CHOICES,
            selected_value=self.auto_sort.get(),
            on_change=lambda v: self.auto_sort.set(v),
            columns=2, card_width=260, card_height=240,
            accent_color=GROUPS[GroupKey.PHOTOS]["accent"],
        )
        self.sort_group.pack(fill="x", pady=(0, 8))
        sort_menu = self.sort_group  # compat

    def _create_template_card(self, parent):
        """Carte templates."""
        card = ModernCard(parent, "Templates prédéfinis", "🎨")
        card.pack(fill="x", pady=(0, 10))

        self.template_var = ctk.StringVar(value="")

        templates = list(ALBUM_TEMPLATES.keys())

        # Templates — cartes-vignettes visuelles (refonte UX 2026)
        ctk.CTkLabel(
            card.content, text="Choisissez un style preconfigure :",
            font=FONTS["label"], text_color=DS_COLORS["text"],
        ).pack(anchor="w", pady=(0, 4))

        # Filtre les TEMPLATE_CHOICES aux templates reellement disponibles
        template_choices = [c for c in TEMPLATE_CHOICES if c.value in templates]
        for t in templates:
            if not any(c.value == t for c in template_choices):
                template_choices.append(OptionChoice(
                    value=t, label=t, icon="palette",
                    description=f"Template {t}",
                ))

        # Cartes plus grandes : les mockups respirent mieux et tu lis le
        # texte sans squinter. 300 x 320 laisse de la place pour le mockup,
        # le titre, la description ET l'exemple. 2 colonnes restent.
        # Cartes templates plus grandes pour que les mockups soient lisibles.
        # 340 x 380 (au lieu de 300x320) + preview_height augmente cote
        # OptionCard pour que le drawer dispose de vraiment plus de place.
        self.template_group = OptionCardGroup(
            card.content, choices=template_choices,
            selected_value=self.template_var.get(),
            on_change=lambda v: (self.template_var.set(v),
                                  self.apply_template(v)),
            columns=2, card_width=340, card_height=380,
            accent_color=GROUPS[GroupKey.STYLE]["accent"],
        )
        self.template_group.pack(fill="x", pady=(0, 8))
        template_menu = self.template_group  # compat

        self.template_desc = ctk.CTkLabel(
            card.content,
            text="Selectionnez un template pour appliquer ses parametres",
            font=("Segoe UI", 11),
            text_color=COLORS["text_muted"],
            wraplength=400
        )
        self.template_desc.pack(anchor="w")

        # ─── Theme couleurs : grille de cartes avec swatches inline ─────
        # Refonte : au lieu d'un CTkOptionMenu textuel ou il faut selectionner
        # POUR voir les couleurs, on affiche TOUS les themes cote-a-cote avec
        # leurs 3 couleurs cles (primaire / accent / fond) directement visibles.
        # Selection en un clic, comparaison instantanee.
        ctk.CTkLabel(
            card.content, text="Thème couleurs :",
            font=("Segoe UI", 12, "bold"),
            text_color=DS_COLORS["text"],
        ).pack(anchor="w", pady=(12, 6))

        self.theme_cards_frame = ctk.CTkFrame(card.content, fg_color="transparent")
        self.theme_cards_frame.pack(fill="x")
        self._theme_card_widgets = {}
        self._build_theme_cards()
        # Mise a jour du contour selectionne quand la variable change ailleurs
        try:
            self.theme_name.trace_add(
                "write", lambda *_: self._refresh_theme_selection())
        except Exception:
            pass

    def _create_typography_card(self, parent):
        """Carte typographie."""
        card = ModernCard(parent, "Typographie", "✏️", reset_callback=self._reset_typography)
        card.pack(fill="x", pady=(0, 10))

        grid = ctk.CTkFrame(card.content, fg_color="transparent")
        grid.pack(fill="x")
        grid.grid_columnconfigure((0, 1), weight=1)

        # Font sizes
        sizes = [
            ("Titre:", self.title_font_size, 14, 48),
            ("Sous-titre:", self.subtitle_font_size, 10, 36),
            ("Corps:", self.body_font_size, 8, 24),
            ("Légende:", self.caption_font_size, 6, 18),
        ]

        for i, (label, var, min_val, max_val) in enumerate(sizes):
            ctk.CTkLabel(grid, text=label, font=("Segoe UI", 11)).grid(row=i, column=0, sticky="w", pady=2)

            size_frame = ctk.CTkFrame(grid, fg_color="transparent")
            size_frame.grid(row=i, column=1, sticky="e", pady=2)

            slider = ctk.CTkSlider(size_frame, from_=min_val, to=max_val, variable=var, width=80)
            slider.pack(side="left", padx=(0, 4))

            lbl = ctk.CTkLabel(size_frame, text=f"{var.get()}pt", width=35, font=("Segoe UI", 10))
            lbl.pack(side="left")
            var.trace_add("write", lambda *_, v=var, l=lbl: l.configure(text=f"{v.get()}pt"))

        # Text alignment
        ctk.CTkLabel(grid, text="Alignement:", font=("Segoe UI", 11)).grid(row=4, column=0, sticky="w", pady=(8, 2))
        ctk.CTkSegmentedButton(
            grid,
            values=["left", "center", "right", "justify"],
            variable=self.text_alignment,
            height=28,
            corner_radius=6
        ).grid(row=4, column=1, sticky="e", pady=(8, 2))

        # Columns
        ctk.CTkLabel(grid, text="Colonnes texte:", font=("Segoe UI", 11)).grid(row=5, column=0, sticky="w", pady=2)
        ctk.CTkSegmentedButton(
            grid,
            values=["1", "2", "3"],
            variable=self.text_columns,
            height=28,
            corner_radius=6
        ).grid(row=5, column=1, sticky="e", pady=2)

        # Line spacing
        ctk.CTkLabel(grid, text="Interligne:", font=("Segoe UI", 11)).grid(row=6, column=0, sticky="w", pady=2)

        line_frame = ctk.CTkFrame(grid, fg_color="transparent")
        line_frame.grid(row=6, column=1, sticky="e", pady=2)

        self.line_slider = ctk.CTkSlider(line_frame, from_=1.0, to=2.5, variable=self.line_spacing, width=80)
        self.line_slider.pack(side="left", padx=(0, 4))

        self.line_label = ctk.CTkLabel(line_frame, text=f"{self.line_spacing.get():.1f}", width=30, font=("Segoe UI", 10))
        self.line_label.pack(side="left")
        self.line_spacing.trace_add("write", lambda *_: self.line_label.configure(text=f"{self.line_spacing.get():.1f}"))

        # ─── Refonte 2026.8 : style titre (italique / soulignement) ─────
        # B-01 (Lot A audit) : style et couleurs titre/corps pas encore
        # rendus dans le PDF final — controles desactives.
        ctk.CTkLabel(grid, text="Style titre (bientôt) :", font=("Segoe UI", 11)).grid(
            row=7, column=0, sticky="w", pady=(8, 2))
        title_style_frame = ctk.CTkFrame(grid, fg_color="transparent")
        title_style_frame.grid(row=7, column=1, sticky="e", pady=(8, 2))
        ctk.CTkCheckBox(
            title_style_frame, text="Italique", variable=self.title_italic,
            corner_radius=4, width=80, state="disabled",
        ).pack(side="left", padx=(0, 6))
        ctk.CTkCheckBox(
            title_style_frame, text="Souligne", variable=self.title_underline,
            corner_radius=4, width=80, state="disabled",
        ).pack(side="left")

        # ─── Couleurs titre + corps ─────────────────────────────────────
        ctk.CTkLabel(grid, text="Couleur titre (bientôt) :", font=("Segoe UI", 11)).grid(
            row=8, column=0, sticky="w", pady=2)
        tc_frame = ctk.CTkFrame(grid, fg_color="transparent")
        tc_frame.grid(row=8, column=1, sticky="e", pady=2)
        self.title_color_picker = ColorPicker(
            tc_frame, variable=self.title_color,
        )
        self.title_color_picker.pack(side="left")
        self.title_color_picker.set_enabled(False)
        ModernToolTip(self.title_color_picker,
            "Pas encore applique au PDF final (B-01 audit)")

        ctk.CTkLabel(grid, text="Couleur corps (bientôt) :", font=("Segoe UI", 11)).grid(
            row=9, column=0, sticky="w", pady=2)
        bc_frame = ctk.CTkFrame(grid, fg_color="transparent")
        bc_frame.grid(row=9, column=1, sticky="e", pady=2)
        self.body_color_picker = ColorPicker(
            bc_frame, variable=self.body_color,
        )
        self.body_color_picker.pack(side="left")
        self.body_color_picker.set_enabled(False)
        ModernToolTip(self.body_color_picker,
            "Pas encore applique au PDF final (B-01 audit)")

        # ─── Presets typo ───────────────────────────────────────────────
        # Label a gauche + bouton "+ Sauver ma typo" a droite, comme pour
        # les presets layout. L'utilisateur peut sauvegarder sa config
        # courante (tailles + interligne + alignement) dans
        # ~/.autobook/typo_presets.json pour la re-utiliser plus tard.
        typo_header_row = ctk.CTkFrame(card.content, fg_color="transparent")
        typo_header_row.pack(fill="x", pady=(12, 4))
        ctk.CTkLabel(
            typo_header_row, text="Presets :",
            font=("Segoe UI", 11, "bold"),
            text_color=DS_COLORS["text"], anchor="w",
        ).pack(side="left")
        ctk.CTkButton(
            typo_header_row, text="+ Sauver ma typo",
            command=self._save_typo_preset_dialog,
            width=140, height=24, corner_radius=6,
            font=("Segoe UI", 10),
            fg_color="transparent",
            text_color=GROUPS[GroupKey.TYPOGRAPHY]["accent"],
            hover_color=DS_COLORS["bg_hover"],
            border_width=1,
            border_color=GROUPS[GroupKey.TYPOGRAPHY]["accent"],
        ).pack(side="right")

        presets_frame = ctk.CTkFrame(card.content, fg_color="transparent")
        presets_frame.pack(fill="x", pady=(0, 0))  # plus de padding bas

        # Ordre = du plus discret au plus marque. Chaque preset cible un
        # usage concret pour que le user sache lequel choisir sans hesiter.
        TYPO_PRESETS = {
            "Defaut":      {"title": 24, "subtitle": 16, "body": 12, "caption": 10,
                              "spacing": 1.3, "align": "left",
                              "desc": "Equilibre standard pour un album generique"},
            "Magazine":    {"title": 28, "subtitle": 18, "body": 11, "caption": 9,
                              "spacing": 1.4, "align": "justify",
                              "desc": "Texte justifie, titres affirmes — lookbook"},
            "Voyage":      {"title": 30, "subtitle": 14, "body": 11, "caption": 10,
                              "spacing": 1.5, "align": "left",
                              "desc": "Grand titre, sous-titre discret — carnet"},
            "Familial":    {"title": 22, "subtitle": 14, "body": 13, "caption": 11,
                              "spacing": 1.4, "align": "center",
                              "desc": "Centre, corps gros — confort lecture"},
            "Mariage":     {"title": 34, "subtitle": 16, "body": 11, "caption": 10,
                              "spacing": 1.6, "align": "center",
                              "desc": "Titres ceremoniels, interligne aere"},
            "Anniversaire":{"title": 28, "subtitle": 16, "body": 12, "caption": 10,
                              "spacing": 1.4, "align": "center",
                              "desc": "Festif, centre, lecture facile"},
            "Portfolio":   {"title": 18, "subtitle": 12, "body": 10, "caption": 8,
                              "spacing": 1.2, "align": "left",
                              "desc": "Minimal, focus sur les photos"},
            "Document":    {"title": 20, "subtitle": 14, "body": 11, "caption": 9,
                              "spacing": 1.3, "align": "justify",
                              "desc": "Compact, justifie — rapport pro"},
            "Enfance":     {"title": 32, "subtitle": 18, "body": 14, "caption": 12,
                              "spacing": 1.5, "align": "left",
                              "desc": "Gros caracteres pour journal d'enfant"},
            "Cinema":      {"title": 36, "subtitle": 14, "body": 10, "caption": 9,
                              "spacing": 1.7, "align": "center",
                              "desc": "Tres aere, titre poster"},
        }

        # Fusion avec les typos sauvegardees par l'utilisateur (apparaissent
        # apres les builtins, avec un look "accent" pour les distinguer).
        user_typo_presets = self._load_user_typo_presets()
        for n, p in user_typo_presets.items():
            if n not in TYPO_PRESETS:
                # Marqueur pour savoir si c'est un preset user (style accent)
                p2 = dict(p)
                p2["_user"] = True
                TYPO_PRESETS[n] = p2

        # Memorise le bouton actif pour pouvoir le mettre en evidence.
        self._typo_preset_buttons = {}
        self._active_typo_preset = None

        # Label "Preset actif : ..." pour feedback texte clair.
        self._typo_active_lbl = ctk.CTkLabel(
            card.content, text="Preset actif : aucun (reglages manuels)",
            font=("Segoe UI", 10, "italic"),
            text_color=DS_COLORS["text_muted"],
            anchor="w",
        )

        def _highlight_active(name: str | None):
            """Met en evidence le bouton du preset actif (bordure accent)."""
            self._active_typo_preset = name
            for n, b in self._typo_preset_buttons.items():
                try:
                    if n == name:
                        b.configure(
                            fg_color=DS_COLORS["primary_subtle"],
                            border_color=DS_COLORS["primary"],
                            border_width=2,
                            text_color=DS_COLORS["primary"],
                        )
                    else:
                        b.configure(
                            fg_color="transparent",
                            border_color=DS_COLORS["border"],
                            border_width=1,
                            text_color=DS_COLORS["text"],
                        )
                except Exception:
                    pass
            # MAJ label "Preset actif : Voyage"
            try:
                if name:
                    p = TYPO_PRESETS[name]
                    self._typo_active_lbl.configure(
                        text=(f"Preset actif : {name} — titre {p['title']}pt, "
                                f"corps {p['body']}pt, "
                                f"align {p['align']}, interligne {p['spacing']:.1f}"),
                        text_color=DS_COLORS["primary"],
                    )
                else:
                    self._typo_active_lbl.configure(
                        text="Preset actif : aucun (reglages manuels)",
                        text_color=DS_COLORS["text_muted"],
                    )
            except Exception:
                pass

        def _apply_preset(name):
            p = TYPO_PRESETS[name]
            # On ecrit dans les memes Vars que les sliders : ca met a jour
            # la position du slider + son label "Xpt" + l'apercu typo +
            # l'apercu de droite (via _wire_preview_refresh).
            self.title_font_size.set(p["title"])
            self.subtitle_font_size.set(p["subtitle"])
            self.body_font_size.set(p["body"])
            self.caption_font_size.set(p["caption"])
            self.line_spacing.set(p["spacing"])
            self.text_alignment.set(p["align"])
            _highlight_active(name)
            if hasattr(self, "preview_pane"):
                self.preview_pane.schedule_refresh()

        # Disposition : 2 lignes (5 builtins par ligne) + 1 ligne user-presets.
        row1 = ctk.CTkFrame(presets_frame, fg_color="transparent")
        row1.pack(fill="x", pady=(0, 4))
        row2 = ctk.CTkFrame(presets_frame, fg_color="transparent")
        row2.pack(fill="x")
        # Row utilisateur : ne sera packee QUE s'il y a des user-presets
        # (evite la bande blanche inutile sous les builtins).
        row_user = ctk.CTkFrame(presets_frame, fg_color="transparent")
        has_user_preset = any(p.get("_user") for p in TYPO_PRESETS.values())
        if has_user_preset:
            row_user.pack(fill="x", pady=(4, 0))
        builtin_idx = 0
        for name, p in TYPO_PRESETS.items():
            is_user = bool(p.get("_user"))
            if is_user:
                target = row_user
                fg = GROUPS[GroupKey.TYPOGRAPHY]["accent_subtle"]
                txt_color = GROUPS[GroupKey.TYPOGRAPHY]["accent_text"]
                border = GROUPS[GroupKey.TYPOGRAPHY]["accent"]
            else:
                target = row1 if builtin_idx < 5 else row2
                builtin_idx += 1
                fg = "transparent"
                txt_color = DS_COLORS["text"]
                border = DS_COLORS["border"]
            btn = ctk.CTkButton(
                target, text=name,
                command=lambda n=name: _apply_preset(n),
                width=88, height=28, corner_radius=6,
                font=("Segoe UI", 11),
                fg_color=fg,
                text_color=txt_color,
                hover_color=DS_COLORS["bg_hover"],
                border_width=1, border_color=border,
            )
            btn.pack(side="left", padx=(0, 4))
            ModernToolTip(btn, p.get("desc", ""))
            self._typo_preset_buttons[name] = btn

        # Label affiche apres la rangee
        self._typo_active_lbl.pack(anchor="w", pady=(4, 0))

        # Si un slider est manipule manuellement, on enleve le preset actif
        # pour ne pas tromper l'utilisateur. Connecte aux Vars typo.
        def _clear_preset_if_manual(*_):
            if self._active_typo_preset is None:
                return
            try:
                p = TYPO_PRESETS[self._active_typo_preset]
                if (self.title_font_size.get() != p["title"]
                        or self.body_font_size.get() != p["body"]
                        or self.text_alignment.get() != p["align"]):
                    _highlight_active(None)
            except Exception:
                pass

        for v in (self.title_font_size, self.subtitle_font_size,
                  self.body_font_size, self.caption_font_size,
                  self.line_spacing, self.text_alignment):
            v.trace_add("write", _clear_preset_if_manual)

        # ─── Apercu en direct ────────────────────────────────────────────
        # Un bloc qui montre vraiment ce que les reglages donnent : Titre /
        # sous-titre / corps / legende, dans la bonne taille et le bon align.
        preview_box = ctk.CTkFrame(
            card.content, fg_color=DS_COLORS["bg_hover"],
            corner_radius=8,
        )
        preview_box.pack(fill="x", pady=(8, 0))

        self._typo_title = ctk.CTkLabel(
            preview_box, text="Titre du voyage",
            text_color=DS_COLORS["text"], justify="left", anchor="w",
        )
        self._typo_title.pack(anchor="w", padx=12, pady=(10, 0), fill="x")

        self._typo_subtitle = ctk.CTkLabel(
            preview_box, text="Etape 1 — Lieu, date",
            text_color=DS_COLORS["text_muted"], justify="left", anchor="w",
        )
        self._typo_subtitle.pack(anchor="w", padx=12, pady=(2, 0), fill="x")

        self._typo_body = ctk.CTkLabel(
            preview_box,
            text=("Lorem ipsum dolor sit amet. Cet apercu reproduit la "
                  "taille et l'alignement choisis pour le corps du livre."),
            text_color=DS_COLORS["text"], justify="left", anchor="w",
            wraplength=320,
        )
        self._typo_body.pack(anchor="w", padx=12, pady=(6, 0), fill="x")

        self._typo_caption = ctk.CTkLabel(
            preview_box, text="legende photo · 01.06.2026",
            text_color=DS_COLORS["text_subtle"], justify="left", anchor="w",
        )
        self._typo_caption.pack(anchor="w", padx=12, pady=(6, 10), fill="x")

        def _refresh_typo_preview(*_):
            try:
                align_map = {"left": "w", "center": "center",
                              "right": "e", "justify": "w"}
                anc = align_map.get(self.text_alignment.get(), "w")
                jus = ("center" if anc == "center"
                        else ("right" if anc == "e" else "left"))
                ts = int(self.title_font_size.get())
                ss = int(self.subtitle_font_size.get())
                bs = int(self.body_font_size.get())
                cs = int(self.caption_font_size.get())
                self._typo_title.configure(
                    font=("Segoe UI", ts, "bold"),
                    anchor=anc, justify=jus,
                )
                self._typo_subtitle.configure(
                    font=("Segoe UI", ss, "italic"),
                    anchor=anc, justify=jus,
                )
                self._typo_body.configure(
                    font=("Segoe UI", bs, "normal"),
                    anchor=anc, justify=jus,
                )
                self._typo_caption.configure(
                    font=("Segoe UI", cs, "normal"),
                    anchor=anc, justify=jus,
                )
            except Exception:
                pass

        for v in (self.title_font_size, self.subtitle_font_size,
                  self.body_font_size, self.caption_font_size,
                  self.text_alignment, self.line_spacing):
            v.trace_add("write", _refresh_typo_preview)
        _refresh_typo_preview()

    def _create_print_card(self, parent):
        """Carte impression."""
        card = ModernCard(parent, "Options d'impression", "🖨️", reset_callback=self._reset_print)
        card.pack(fill="x", pady=(0, 10))

        margin_cb = ctk.CTkCheckBox(
            card.content,
            text="Repères de marge (zone sécurisée)",
            variable=self.print_margins,
            corner_radius=4
        )
        margin_cb.pack(anchor="w", pady=4)
        ModernToolTip(margin_cb, "Affiche la zone de sécurité pour l'impression professionnelle")

        crop_cb = ctk.CTkCheckBox(
            card.content,
            text="Repères de coupe",
            variable=self.crop_marks,
            corner_radius=4
        )
        crop_cb.pack(anchor="w", pady=4)
        ModernToolTip(crop_cb, "Ajoute des repères de coupe aux coins pour l'impression professionnelle")

        bleed_cb = ctk.CTkCheckBox(
            card.content,
            text="Marques de fond perdu",
            variable=self.bleed_marks,
            corner_radius=4
        )
        bleed_cb.pack(anchor="w", pady=4)
        ModernToolTip(bleed_cb, "Ajoute des marques de fond perdu pour l'impression professionnelle (débord)")

        book_cb = ctk.CTkCheckBox(
            card.content,
            text="Mode livre (marges alternées)",
            variable=self.book_mode,
            corner_radius=4
        )
        book_cb.pack(anchor="w", pady=4)
        ModernToolTip(book_cb, "Alterne les marges gauche/droite pour permettre la reliure en livre")

        # ─── Export specs imprimeur ────────────────────────────────────
        ctk.CTkLabel(
            card.content, text="Pour transmettre a un imprimeur :",
            font=("Segoe UI", 11, "bold"),
            text_color=DS_COLORS["text"],
        ).pack(anchor="w", pady=(14, 4))

        export_html_btn = ctk.CTkButton(
            card.content,
            text="Exporter fiche imprimeur (HTML)",
            command=self._export_print_specs_html,
            width=240, height=34, corner_radius=6,
            fg_color=DS_COLORS["primary"],
            hover_color=DS_COLORS["primary_hover"],
            text_color="white", font=("Segoe UI", 12, "bold"),
        )
        export_html_btn.pack(anchor="w", pady=(0, 4))
        ModernToolTip(
            export_html_btn,
            "Genere un document HTML detaille avec tous les parametres "
            "d'impression (format, marges, fond perdu, profil couleur...) "
            "pretement transmissibles a un imprimeur professionnel."
        )

    def _create_performance_card(self, parent):
        """Carte performance."""
        card = ModernCard(parent, "Performance", "⚡")
        card.pack(fill="x", pady=(0, 10))

        grid = ctk.CTkFrame(card.content, fg_color="transparent")
        grid.pack(fill="x")
        grid.grid_columnconfigure((0, 1), weight=1)

        # CPU cores slider
        ctk.CTkLabel(grid, text="Cœurs CPU:", font=("Segoe UI", 12)).grid(row=0, column=0, sticky="w", pady=4)
        cpu_frame = ctk.CTkFrame(grid, fg_color="transparent")
        cpu_frame.grid(row=0, column=1, sticky="e", pady=4)

        import os
        max_cpu = min(os.cpu_count() or 4, 16)

        self.cpu_slider = ctk.CTkSlider(
            cpu_frame,
            from_=1,
            to=max_cpu,
            number_of_steps=max_cpu - 1,
            variable=self.max_workers,
            width=100
        )
        self.cpu_slider.pack(side="left", padx=(0, 8))

        self.cpu_label = ctk.CTkLabel(cpu_frame, text=f"{self.max_workers.get()}/{max_cpu}", width=50)
        self.cpu_label.pack(side="left")
        self.max_workers.trace_add("write", lambda *_: self.cpu_label.configure(text=f"{int(self.max_workers.get())}/{max_cpu}"))

        # Info text
        ctk.CTkLabel(
            card.content,
            text="Plus de cœurs = génération plus rapide\nMais utilise plus de ressources système",
            font=("Segoe UI", 9),
            text_color=COLORS["text_muted"],
            justify="left"
        ).pack(anchor="w", pady=(8, 0))

    def _create_alignment_card(self, parent):
        """Carte alignement photos."""
        card = ModernCard(parent, "Alignement des photos", "📐", reset_callback=self._reset_alignment)
        card.pack(fill="x", pady=(0, 10))

        grid = ctk.CTkFrame(card.content, fg_color="transparent")
        grid.pack(fill="x")
        grid.grid_columnconfigure((0, 1), weight=1)

        # Horizontal
        ctk.CTkLabel(grid, text="Horizontal:", font=("Segoe UI", 11)).grid(row=0, column=0, sticky="w", pady=4)
        ctk.CTkSegmentedButton(
            grid,
            values=["left", "center", "right"],
            variable=self.horizontal_alignment,
            height=28,
            corner_radius=6
        ).grid(row=0, column=1, sticky="e", pady=4)

        # Vertical
        ctk.CTkLabel(grid, text="Vertical:", font=("Segoe UI", 11)).grid(row=1, column=0, sticky="w", pady=4)
        ctk.CTkSegmentedButton(
            grid,
            values=["top", "center", "bottom"],
            variable=self.vertical_alignment,
            height=28,
            corner_radius=6
        ).grid(row=1, column=1, sticky="e", pady=4)

        # B-03 (Lot A audit) : l'option "Alignement bords" (inner) a ete
        # retiree de l'IHM — son implementation moteur n'a jamais ete
        # branchee au rendu reel (methodes orphelines archivees). La
        # variable est forcee a "none" pour neutraliser d'anciennes configs.
        self.edge_alignment.set("none")

        # Show center lines checkbox (debug visuel — pas d'apercu ASCII)
        ctk.CTkCheckBox(
            card.content,
            text="Afficher lignes de centre (debug)",
            variable=self.show_center_lines,
            corner_radius=4
        ).pack(anchor="w", pady=(8, 0))

        # ─── Apercu visuel avec photos de tailles MIXTES ─────────────────
        # On dessine 3 mini-cellules avec des photos de proportions
        # differentes (portrait haute, carre, paysage etire) pour montrer
        # l'effet du choix horizontal/vertical sur des photos qui ne
        # font pas toutes la meme taille. C'est plus parlant qu'un
        # carre uniforme.
        ctk.CTkLabel(
            card.content,
            text="Apercu (photos de tailles differentes) :",
            font=("Segoe UI", 10, "bold"),
            text_color=DS_COLORS["text"],
        ).pack(anchor="w", pady=(10, 4))

        # Canvas encore plus grand pour que la legende ait vraiment de la
        # place : 240 px de haut. Le canvas est divise en 3 zones verticales :
        # 1. Une bande titre tout en haut (16 px)
        # 2. Les 4 cellules (~ 145 px)
        # 3. Une legende generee avec padding genereux (~ 60 px)
        self._align_preview_canvas = tk.Canvas(
            card.content,
            height=240, bg=DS_COLORS["bg_hover"],
            highlightthickness=0,
        )
        self._align_preview_canvas.pack(fill="x", padx=2, pady=(4, 6))

        def _draw_align_preview(*_):
            """Dessine 4 cellules + une legende aeree."""
            c = self._align_preview_canvas
            c.delete("all")
            c.update_idletasks()
            w = max(c.winfo_width(), 360)
            h = 240
            # 4 cellules
            n_cells = 4
            gap = 14
            outer_pad = 10
            cell_w = (w - 2 * outer_pad - gap * (n_cells - 1)) / n_cells
            cell_h = 145  # plus grand : chaque cellule respire vraiment

            # Photos aux proportions tres differentes (parle clairement)
            photos = [
                (0.40, 0.95, "portrait"),
                (0.95, 0.95, "carré"),
                (0.95, 0.45, "paysage"),
                (1.00, 0.30, "panorama"),
            ]
            h_align = self.horizontal_alignment.get()
            v_align = self.vertical_alignment.get()
            edge = self.edge_alignment.get() if hasattr(self, "edge_alignment") else "none"

            cells_top = 10  # marge haute avant les cellules
            for i, (rw, rh, lbl) in enumerate(photos):
                cx0 = outer_pad + i * (cell_w + gap)
                cy0 = cells_top
                # Cellule = "case" sur la page (bordure grise + fond clair)
                c.create_rectangle(
                    cx0, cy0, cx0 + cell_w, cy0 + cell_h,
                    outline=DS_COLORS["border_strong"], width=1, fill="#FFFFFF",
                )
                # Photo (proportionnelle au cell)
                pw = cell_w * rw
                ph = cell_h * rh

                # ─── Edge alignment ─────────────────────────────────────
                # "inner" : pousse les photos VERS LE CENTRE de la rangee.
                #   - cellule la plus a gauche : photo callee a droite
                #   - cellule la plus a droite : photo callee a gauche
                #   - cellules du milieu : photo centree
                # "none" : on respecte h_align/v_align directement.
                if edge == "inner" and n_cells > 1:
                    if i == 0:
                        local_h = "right"
                    elif i == n_cells - 1:
                        local_h = "left"
                    else:
                        local_h = "center"
                else:
                    local_h = h_align

                # Position X
                if local_h == "left":
                    px = cx0 + 3
                elif local_h == "right":
                    px = cx0 + cell_w - pw - 3
                else:
                    px = cx0 + (cell_w - pw) / 2

                # Position Y selon vertical_alignment
                if v_align == "top":
                    py = cy0 + 3
                elif v_align == "bottom":
                    py = cy0 + cell_h - ph - 3
                else:
                    py = cy0 + (cell_h - ph) / 2

                # Photo
                c.create_rectangle(
                    px, py, px + pw, py + ph,
                    outline=DS_COLORS["primary"], width=2,
                    fill=DS_COLORS["primary_subtle"],
                )
                # Label sous chaque cellule
                c.create_text(
                    cx0 + cell_w / 2, cy0 + cell_h + 12,
                    text=lbl,
                    font=("Segoe UI", 9, "bold"),
                    fill=DS_COLORS["text_muted"],
                )

            # ─── Legende aeree en bas (boites discretes) ────────────────
            # On etale H / V / bord sur la largeur du canvas avec une boite
            # arrondie autour de chaque pour qu'on voie clairement.
            edge_label = "vers centre" if edge == "inner" else "libre"
            legend_y = cells_top + cell_h + 36
            legend_items = [
                ("Horizontal", h_align),
                ("Vertical", v_align),
                ("Bord", edge_label),
            ]
            n_items = len(legend_items)
            box_w = (w - 2 * outer_pad - 12 * (n_items - 1)) / n_items
            box_h = 30
            for i, (lab, val) in enumerate(legend_items):
                bx = outer_pad + i * (box_w + 12)
                # Petite boite arrondie blanche
                c.create_rectangle(
                    bx, legend_y, bx + box_w, legend_y + box_h,
                    outline=DS_COLORS["border"], width=1, fill="#FFFFFF",
                )
                # Libelle en gris (petit) au-dessus de la valeur
                c.create_text(
                    bx + 10, legend_y + 8,
                    text=lab, font=("Segoe UI", 8),
                    fill=DS_COLORS["text_muted"], anchor="nw",
                )
                # Valeur en gras
                c.create_text(
                    bx + box_w - 10, legend_y + box_h / 2 + 2,
                    text=val, font=("Segoe UI", 10, "bold"),
                    fill=DS_COLORS["primary"], anchor="e",
                )

        # Re-dessine quand l'alignement change
        for v in (self.horizontal_alignment, self.vertical_alignment,
                  self.edge_alignment):
            v.trace_add("write", _draw_align_preview)
        # Re-dessine au resize
        self._align_preview_canvas.bind(
            "<Configure>", lambda _e: _draw_align_preview(),
        )
        self.after(80, _draw_align_preview)

        # ─── Refonte 2026.10 : Alignement DEDIE photo de couverture ─────
        # L'alignement ci-dessus (horizontal_alignment / vertical_alignment)
        # gere les photos des pages INTERIEURES. La photo de couverture a
        # ses propres reglages pour que tu puisses la centrer differemment
        # (titre callé en bas, photo callée en haut, etc.).
        sep = ctk.CTkFrame(
            card.content, height=1, fg_color=DS_COLORS["border"],
        )
        sep.pack(fill="x", padx=4, pady=(14, 10))

        ctk.CTkLabel(
            card.content,
            text="Alignement de la photo de couverture :",
            font=("Segoe UI", 11, "bold"),
            text_color=DS_COLORS["text"],
        ).pack(anchor="w", pady=(0, 2))
        ctk.CTkLabel(
            card.content,
            text="(s'applique uniquement a la page 1, separe des photos interieures)",
            font=("Segoe UI", 9),
            text_color=DS_COLORS["text_muted"],
        ).pack(anchor="w", pady=(0, 6))

        cover_grid = ctk.CTkFrame(card.content, fg_color="transparent")
        cover_grid.pack(fill="x", pady=(0, 4))
        cover_grid.grid_columnconfigure((0, 1), weight=1)

        ctk.CTkLabel(cover_grid, text="Horizontal :",
                      font=("Segoe UI", 11)).grid(row=0, column=0, sticky="w", pady=3)
        ctk.CTkSegmentedButton(
            cover_grid,
            values=["left", "center", "right"],
            variable=self.cover_h_align,
            height=28, corner_radius=6,
        ).grid(row=0, column=1, sticky="e", pady=3)

        ctk.CTkLabel(cover_grid, text="Vertical :",
                      font=("Segoe UI", 11)).grid(row=1, column=0, sticky="w", pady=3)
        ctk.CTkSegmentedButton(
            cover_grid,
            values=["top", "center", "bottom"],
            variable=self.cover_v_align,
            height=28, corner_radius=6,
        ).grid(row=1, column=1, sticky="e", pady=3)

        # ─── Mini-aperçu DEDIE a la couverture ──────────────────────────
        # Un seul rectangle "page de couverture" + photo positionnee selon
        # les reglages cover_h_align/cover_v_align. Permet de voir l'effet
        # sans avoir besoin du panneau de droite.
        cover_preview_canvas = tk.Canvas(
            card.content,
            height=150, bg=DS_COLORS["bg_hover"],
            highlightthickness=0,
        )
        cover_preview_canvas.pack(fill="x", padx=2, pady=(8, 4))
        self._cover_align_preview_canvas = cover_preview_canvas

        def _draw_cover_align_preview(*_):
            c = self._cover_align_preview_canvas
            c.delete("all")
            c.update_idletasks()
            w = max(c.winfo_width(), 360)
            h = 150
            # Page de couverture stylisee (rectangle portrait centre)
            page_w = 90
            page_h = 130
            page_x = (w - page_w) / 2
            page_y = (h - page_h) / 2
            c.create_rectangle(
                page_x + 2, page_y + 2, page_x + page_w + 2, page_y + page_h + 2,
                fill=DS_COLORS["border"], outline="",
            )  # ombre
            c.create_rectangle(
                page_x, page_y, page_x + page_w, page_y + page_h,
                fill="#FFFFFF",
                outline=DS_COLORS["border_strong"], width=1,
            )
            # Photo de couverture : 70% large, 45% haut
            margin = 6
            usable_w = page_w - 2 * margin
            photo_zone_h = page_h * 0.55
            photo_w = usable_w * 0.85
            photo_h = photo_zone_h * 0.85
            hh = self.cover_h_align.get()
            vv = self.cover_v_align.get()
            if hh == "left":
                px = page_x + margin
            elif hh == "right":
                px = page_x + page_w - margin - photo_w
            else:
                px = page_x + margin + (usable_w - photo_w) / 2
            zone_top = page_y + margin
            if vv == "top":
                py = zone_top
            elif vv == "bottom":
                py = zone_top + photo_zone_h - photo_h
            else:
                py = zone_top + (photo_zone_h - photo_h) / 2
            c.create_rectangle(
                px, py, px + photo_w, py + photo_h,
                fill=DS_COLORS["primary_subtle"],
                outline=DS_COLORS["primary"], width=1,
            )
            # Faux titre en bas de la couverture
            c.create_text(
                page_x + page_w / 2,
                page_y + page_h * 0.78,
                text="TITRE", font=("Segoe UI", 8, "bold"),
                fill=DS_COLORS["text"],
            )
            # Legende compacte a droite de la page
            legend_x = page_x + page_w + 18
            c.create_text(
                legend_x, page_y + 10,
                text="Couverture", font=("Segoe UI", 9, "bold"),
                fill=DS_COLORS["text"], anchor="nw",
            )
            c.create_text(
                legend_x, page_y + 30,
                text=f"H : {hh}", font=("Segoe UI", 9),
                fill=DS_COLORS["text_muted"], anchor="nw",
            )
            c.create_text(
                legend_x, page_y + 48,
                text=f"V : {vv}", font=("Segoe UI", 9),
                fill=DS_COLORS["text_muted"], anchor="nw",
            )

        for v in (self.cover_h_align, self.cover_v_align):
            v.trace_add("write", _draw_cover_align_preview)
        cover_preview_canvas.bind(
            "<Configure>", lambda _e: _draw_cover_align_preview(),
        )
        self.after(120, _draw_cover_align_preview)

    def _get_alignment_preview(self):
        """Conserve pour compat retro (logs/tests). N'est plus utilise dans l'UI."""
        h = self.horizontal_alignment.get()
        v = self.vertical_alignment.get()
        return f"Position: {h} / {v}"

    # ==================== Nouvelles cartes avancées ====================

    def _create_photo_style_card(self, parent):
        """Carte style des photos (bordures, ombres, coins arrondis)."""
        card = ModernCard(parent, "Style des photos", "🎨",
                         reset_callback=self._reset_photo_style)
        card.pack(fill="x", pady=(0, 10))

        grid = ctk.CTkFrame(card.content, fg_color="transparent")
        grid.pack(fill="x")
        grid.grid_columnconfigure((0, 1), weight=1)

        # Border width
        row = 0
        ctk.CTkLabel(grid, text="Bordure:", font=("Segoe UI", 11)).grid(row=row, column=0, sticky="w", pady=4)
        border_frame = ctk.CTkFrame(grid, fg_color="transparent")
        border_frame.grid(row=row, column=1, sticky="e", pady=4)

        self.border_slider = ctk.CTkSlider(
            border_frame, from_=0, to=10, variable=self.photo_border_width, width=80
        )
        self.border_slider.pack(side="left", padx=(0, 4))
        self.border_label = ctk.CTkLabel(border_frame, text=f"{self.photo_border_width.get():.1f}px", width=45, font=("Segoe UI", 10))
        self.border_label.pack(side="left")
        self.photo_border_width.trace_add("write", lambda *_: self.border_label.configure(text=f"{self.photo_border_width.get():.1f}px"))
        ModernToolTip(self.border_slider, "Épaisseur de la bordure autour des photos (0 = pas de bordure)")

        # Border color — ColorPicker visuel a la place du champ hex.
        # Au clic, un popup palette s'ouvre (64 couleurs + selecteur systeme).
        row += 1
        ctk.CTkLabel(grid, text="Couleur bordure:", font=("Segoe UI", 11)).grid(row=row, column=0, sticky="w", pady=4)
        color_frame = ctk.CTkFrame(grid, fg_color="transparent")
        color_frame.grid(row=row, column=1, sticky="e", pady=4)

        self.border_color_picker = ColorPicker(
            color_frame, variable=self.photo_border_color,
            on_change=lambda *_: self._update_border_color_preview(),
        )
        self.border_color_picker.pack(side="left")
        # Refs compat retro pour les morceaux du code qui regardent
        # encore self.border_color_preview / self.border_color_entry.
        self.border_color_preview = self.border_color_picker._swatch
        self.border_color_entry = self.border_color_picker._hex_lbl
        ModernToolTip(
            self.border_color_picker,
            "Couleur de la bordure des photos — clique pour ouvrir la palette."
        )

        # Border radius
        row += 1
        ctk.CTkLabel(grid, text="Coins arrondis:", font=("Segoe UI", 11)).grid(row=row, column=0, sticky="w", pady=4)
        radius_frame = ctk.CTkFrame(grid, fg_color="transparent")
        radius_frame.grid(row=row, column=1, sticky="e", pady=4)

        self.radius_slider = ctk.CTkSlider(
            radius_frame, from_=0, to=30, variable=self.photo_border_radius, width=80
        )
        self.radius_slider.pack(side="left", padx=(0, 4))
        self.radius_label = ctk.CTkLabel(radius_frame, text=f"{self.photo_border_radius.get():.0f}px", width=45, font=("Segoe UI", 10))
        self.radius_label.pack(side="left")
        self.photo_border_radius.trace_add("write", lambda *_: self.radius_label.configure(text=f"{self.photo_border_radius.get():.0f}px"))
        ModernToolTip(self.radius_slider, "Rayon des coins arrondis des photos (0 = coins droits)")

        # Shadow
        row += 1
        shadow_cb = ctk.CTkCheckBox(
            card.content,
            text="Ajouter une ombre portée",
            variable=self.photo_shadow,
            corner_radius=4
        )
        shadow_cb.pack(anchor="w", pady=(8, 0))
        ModernToolTip(shadow_cb, "Ajoute une ombre légère sous chaque photo pour un effet de profondeur")

        # ─── Refonte 2026.8 : opacite / rotation / filtre ───────────────
        # B-01 (Lot A audit) : ces trois effets ne sont pas encore rendus
        # dans le PDF final — controles desactives pour ne pas tromper.
        ctk.CTkLabel(
            card.content, text="Effets visuels (bientôt) :",
            font=("Segoe UI", 11, "bold"),
            text_color=DS_COLORS["text"],
        ).pack(anchor="w", pady=(14, 4))

        eff_grid = ctk.CTkFrame(card.content, fg_color="transparent")
        eff_grid.pack(fill="x")
        eff_grid.grid_columnconfigure((0, 1), weight=1)

        # Opacite photo (0.3 -> 1.0)
        ctk.CTkLabel(eff_grid, text="Opacite:", font=("Segoe UI", 11)).grid(
            row=0, column=0, sticky="w", pady=4)
        opa_frame = ctk.CTkFrame(eff_grid, fg_color="transparent")
        opa_frame.grid(row=0, column=1, sticky="e", pady=4)
        self.opa_slider = ctk.CTkSlider(
            opa_frame, from_=0.3, to=1.0,
            variable=self.photo_opacity, width=80,
            state="disabled",
        )
        self.opa_slider.pack(side="left", padx=(0, 4))
        self.opa_label = ctk.CTkLabel(
            opa_frame, text=f"{int(self.photo_opacity.get()*100)}%",
            width=45, font=("Segoe UI", 10),
        )
        self.opa_label.pack(side="left")
        self.photo_opacity.trace_add(
            "write",
            lambda *_: self.opa_label.configure(
                text=f"{int(self.photo_opacity.get()*100)}%"),
        )
        ModernToolTip(self.opa_slider,
            "Opacite des photos (100% = opaque, 30% = tres transparent)")

        # Rotation photo (-180 -> 180)
        ctk.CTkLabel(eff_grid, text="Rotation:", font=("Segoe UI", 11)).grid(
            row=1, column=0, sticky="w", pady=4)
        rot_frame = ctk.CTkFrame(eff_grid, fg_color="transparent")
        rot_frame.grid(row=1, column=1, sticky="e", pady=4)
        self.prot_slider = ctk.CTkSlider(
            rot_frame, from_=-180, to=180,
            variable=self.photo_rotation, number_of_steps=72, width=80,
            state="disabled",
        )
        self.prot_slider.pack(side="left", padx=(0, 4))
        self.prot_label = ctk.CTkLabel(
            rot_frame, text=f"{int(self.photo_rotation.get())}°",
            width=45, font=("Segoe UI", 10),
        )
        self.prot_label.pack(side="left")
        self.photo_rotation.trace_add(
            "write",
            lambda *_: self.prot_label.configure(
                text=f"{int(self.photo_rotation.get())}°"),
        )
        ModernToolTip(self.prot_slider,
            "Angle global de rotation des photos (-180° a +180°)")

        # Filtre photo
        ctk.CTkLabel(eff_grid, text="Filtre:", font=("Segoe UI", 11)).grid(
            row=2, column=0, sticky="w", pady=4)
        self.photo_filter_seg = ctk.CTkSegmentedButton(
            eff_grid,
            values=["none", "bw", "sepia", "vintage"],
            variable=self.photo_filter,
            height=24, corner_radius=6,
            state="disabled",
        )
        self.photo_filter_seg.grid(row=2, column=1, sticky="e", pady=4)
        self._add_todo_note(card.content)

    def _update_border_color_preview(self):
        """Met à jour l'aperçu de la couleur de bordure."""
        try:
            color = self.photo_border_color.get()
            if color.startswith('#') and len(color) == 7:
                self.border_color_preview.configure(fg_color=color)
        except Exception:
            logging.exception("Cannot update border color preview")

    def _reset_photo_style(self):
        """Réinitialise les paramètres de style photo."""
        self.photo_border_width.set(0)
        self.photo_border_color.set("#000000")
        self.photo_border_radius.set(0)
        self.photo_shadow.set(False)
        self.log("Style des photos réinitialisé")

    def _create_watermark_card(self, parent):
        """Carte filigrane/watermark."""
        card = ModernCard(parent, "Filigrane", "💧",
                         reset_callback=self._reset_watermark)
        card.pack(fill="x", pady=(0, 10))

        grid = ctk.CTkFrame(card.content, fg_color="transparent")
        grid.pack(fill="x")
        grid.grid_columnconfigure((0, 1), weight=1)

        # Watermark text
        row = 0
        ctk.CTkLabel(grid, text="Texte:", font=("Segoe UI", 11)).grid(row=row, column=0, sticky="w", pady=4)
        self.watermark_entry = ctk.CTkEntry(
            grid, textvariable=self.watermark_text,
            placeholder_text="Ex: © Mon Album 2024",
            width=180, height=32
        )
        self.watermark_entry.grid(row=row, column=1, sticky="e", pady=4)
        ModernToolTip(self.watermark_entry, "Texte affiché en filigrane sur chaque page (laisser vide pour désactiver)")

        # Opacity
        row += 1
        ctk.CTkLabel(grid, text="Opacité:", font=("Segoe UI", 11)).grid(row=row, column=0, sticky="w", pady=4)
        opacity_frame = ctk.CTkFrame(grid, fg_color="transparent")
        opacity_frame.grid(row=row, column=1, sticky="e", pady=4)

        self.opacity_slider = ctk.CTkSlider(
            opacity_frame, from_=0.1, to=1.0, variable=self.watermark_opacity, width=80
        )
        self.opacity_slider.pack(side="left", padx=(0, 4))
        self.opacity_label = ctk.CTkLabel(opacity_frame, text=f"{self.watermark_opacity.get()*100:.0f}%", width=45, font=("Segoe UI", 10))
        self.opacity_label.pack(side="left")
        self.watermark_opacity.trace_add("write", lambda *_: self.opacity_label.configure(text=f"{self.watermark_opacity.get()*100:.0f}%"))
        ModernToolTip(self.opacity_slider, "Transparence du filigrane (10% = très discret, 100% = opaque)")

        # Font size
        row += 1
        ctk.CTkLabel(grid, text="Taille:", font=("Segoe UI", 11)).grid(row=row, column=0, sticky="w", pady=4)
        size_frame = ctk.CTkFrame(grid, fg_color="transparent")
        size_frame.grid(row=row, column=1, sticky="e", pady=4)

        self.wm_size_slider = ctk.CTkSlider(
            size_frame, from_=12, to=72, variable=self.watermark_font_size, width=80
        )
        self.wm_size_slider.pack(side="left", padx=(0, 4))
        self.wm_size_label = ctk.CTkLabel(size_frame, text=f"{self.watermark_font_size.get()}pt", width=45, font=("Segoe UI", 10))
        self.wm_size_label.pack(side="left")
        self.watermark_font_size.trace_add("write", lambda *_: self.wm_size_label.configure(text=f"{int(self.watermark_font_size.get())}pt"))
        ModernToolTip(self.wm_size_slider, "Taille de police du filigrane")

        # Position (5 ancrages typiques)
        row += 1
        ctk.CTkLabel(grid, text="Position:", font=("Segoe UI", 11)).grid(row=row, column=0, sticky="w", pady=4)
        ctk.CTkSegmentedButton(
            grid,
            values=["haut-g", "haut-d", "centre", "bas-g", "bas-d"],
            variable=self.watermark_position,
            height=24, corner_radius=6,
        ).grid(row=row, column=1, sticky="e", pady=4)

        # Rotation (angle de -90 a +90)
        row += 1
        ctk.CTkLabel(grid, text="Rotation:", font=("Segoe UI", 11)).grid(row=row, column=0, sticky="w", pady=4)
        rot_frame = ctk.CTkFrame(grid, fg_color="transparent")
        rot_frame.grid(row=row, column=1, sticky="e", pady=4)
        self.rot_slider = ctk.CTkSlider(
            rot_frame, from_=-90, to=90, variable=self.watermark_rotation,
            number_of_steps=36, width=80,
        )
        self.rot_slider.pack(side="left", padx=(0, 4))
        self.rot_label = ctk.CTkLabel(
            rot_frame, text=f"{int(self.watermark_rotation.get())}°",
            width=45, font=("Segoe UI", 10),
        )
        self.rot_label.pack(side="left")
        self.watermark_rotation.trace_add(
            "write",
            lambda *_: self.rot_label.configure(
                text=f"{int(self.watermark_rotation.get())}°"),
        )
        ModernToolTip(self.rot_slider, "Angle du filigrane (-90 = vertical bas, 0 = horizontal, +90 = vertical haut)")

        # Couleur (ColorPicker)
        row += 1
        ctk.CTkLabel(grid, text="Couleur:", font=("Segoe UI", 11)).grid(row=row, column=0, sticky="w", pady=4)
        wm_color_frame = ctk.CTkFrame(grid, fg_color="transparent")
        wm_color_frame.grid(row=row, column=1, sticky="e", pady=4)
        self.wm_color_picker = ColorPicker(
            wm_color_frame, variable=self.watermark_color,
        )
        self.wm_color_picker.pack(side="left")
        ModernToolTip(self.wm_color_picker, "Couleur du filigrane — clique pour ouvrir la palette")

        # Gras / Italique
        row += 1
        ctk.CTkLabel(grid, text="Style:", font=("Segoe UI", 11)).grid(row=row, column=0, sticky="w", pady=4)
        style_frame = ctk.CTkFrame(grid, fg_color="transparent")
        style_frame.grid(row=row, column=1, sticky="e", pady=4)
        ctk.CTkCheckBox(
            style_frame, text="Gras", variable=self.watermark_bold,
            corner_radius=4, width=70,
        ).pack(side="left", padx=(0, 4))
        ctk.CTkCheckBox(
            style_frame, text="Italique", variable=self.watermark_italic,
            corner_radius=4, width=70,
        ).pack(side="left")

        # ─── Apercu en direct du filigrane ─────────────────────────────
        # Cadre clair simulant une "page" pale, sur lequel on affiche le texte
        # du filigrane avec la taille + l'opacite choisies. L'utilisateur voit
        # IMMEDIATEMENT ce que ca donne sans devoir generer un PDF.
        preview_box = ctk.CTkFrame(
            card.content, fg_color=DS_COLORS["bg_hover"],
            corner_radius=8, height=80,
        )
        preview_box.pack(fill="x", pady=(10, 0))
        preview_box.pack_propagate(False)

        self._wm_preview_lbl = ctk.CTkLabel(
            preview_box, text="",
            text_color=DS_COLORS["text"],
            font=("Segoe UI", 14, "bold"),
        )
        self._wm_preview_lbl.place(relx=0.5, rely=0.5, anchor="center")

        def _refresh_wm_preview(*_):
            """Met a jour l'apercu : texte / couleur / opacite / position / gras / italique.

            La rotation visuelle n'est pas trivialement supportee par tk.Label,
            on l'indique en texte (ex: "rot 45°") plutot que de la simuler.
            """
            try:
                txt = self.watermark_text.get() or "(filigrane vide)"
                size = max(8, min(int(self.watermark_font_size.get() / 2), 24))
                opacity = max(0.1, min(1.0, float(self.watermark_opacity.get())))
                user_color = self.watermark_color.get() or "#000000"
                # Blending pour simuler l'opacite : interpole entre le fond
                # et la couleur choisie par l'utilisateur.
                bg_hex = DS_COLORS["bg_hover"]
                def hex_rgb(h):
                    h = h.lstrip("#")
                    if len(h) == 3:
                        h = "".join(ch * 2 for ch in h)
                    try:
                        return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))
                    except Exception:
                        return (0, 0, 0)
                br, bg, bb = hex_rgb(bg_hex)
                fr, fg2, fb = hex_rgb(user_color)
                r = int(br + (fr - br) * opacity)
                g = int(bg + (fg2 - bg) * opacity)
                b = int(bb + (fb - bb) * opacity)
                blended = f"#{r:02x}{g:02x}{b:02x}"
                # Style : gras / italique
                weight = "bold" if self.watermark_bold.get() else "normal"
                slant = "italic" if self.watermark_italic.get() else "roman"
                self._wm_preview_lbl.configure(
                    text=txt,
                    font=("Segoe UI", size, weight, slant),
                    text_color=blended,
                )
                # Repositionne le label selon la position choisie
                pos = self.watermark_position.get()
                placements = {
                    "haut-g":  (0.05, 0.20, "w"),
                    "haut-d":  (0.95, 0.20, "e"),
                    "centre":  (0.50, 0.50, "center"),
                    "bas-g":   (0.05, 0.80, "w"),
                    "bas-d":   (0.95, 0.80, "e"),
                }
                rx, ry, anc = placements.get(pos, (0.5, 0.5, "center"))
                self._wm_preview_lbl.place_configure(relx=rx, rely=ry, anchor=anc)
                # Affiche aussi la rotation en surimpression (label texte
                # complementaire — la vraie rotation s'applique au PDF).
                rot = int(self.watermark_rotation.get())
                if not hasattr(self, "_wm_rot_lbl"):
                    self._wm_rot_lbl = ctk.CTkLabel(
                        self._wm_preview_lbl.master,
                        text="", font=("Segoe UI", 8),
                        text_color=DS_COLORS["text_subtle"],
                    )
                    self._wm_rot_lbl.place(relx=0.99, rely=0.97, anchor="se")
                self._wm_rot_lbl.configure(
                    text=(f"rot {rot:+d}°" if rot else ""),
                )
            except Exception:
                pass

        for v in (self.watermark_text, self.watermark_opacity,
                  self.watermark_font_size,
                  self.watermark_position, self.watermark_rotation,
                  self.watermark_color,
                  self.watermark_bold, self.watermark_italic):
            v.trace_add("write", _refresh_wm_preview)
        _refresh_wm_preview()

    def _reset_watermark(self):
        """Réinitialise les paramètres de filigrane (texte + style + position)."""
        self.watermark_text.set("")
        self.watermark_opacity.set(0.3)
        self.watermark_font_size.set(36)
        self.watermark_position.set("center")
        self.watermark_rotation.set(0)
        self.watermark_color.set("#000000")
        self.watermark_bold.set(False)
        self.watermark_italic.set(True)
        self.log("Filigrane réinitialisé")

    def _create_content_card(self, parent):
        """Carte contenu et organisation — refonte avec sous-sections claires.

        Trois blocs explicites :
          1. STRUCTURE : groupement + format de dates + table des matieres
          2. SOURCES   : ce qu'on prend dans les fichiers (commentaires,
                          noms de dossiers)
          3. MISE EN VALEUR : disposition automatique (mosaique, pleine page)
        """
        card = ModernCard(parent, "Contenu et organisation", "📋",
                         reset_callback=self._reset_content)
        card.pack(fill="x", pady=(0, 10))

        def section_header(label: str, subtitle: str = ""):
            """Affiche un en-tete de sous-section."""
            ctk.CTkLabel(
                card.content, text=label,
                font=("Segoe UI", 11, "bold"),
                text_color=DS_COLORS["text"],
            ).pack(anchor="w", pady=(8, 0))
            if subtitle:
                ctk.CTkLabel(
                    card.content, text=subtitle,
                    font=("Segoe UI", 10),
                    text_color=DS_COLORS["text_muted"],
                ).pack(anchor="w", pady=(0, 4))

        # ───────────── Bloc 1 : STRUCTURE ─────────────
        section_header(
            "1. Structure du livre",
            "Comment les photos sont regroupees et les dates affichees.",
        )
        grid = ctk.CTkFrame(card.content, fg_color="transparent")
        grid.pack(fill="x", pady=(0, 4))
        grid.grid_columnconfigure((0, 1), weight=1)

        # Grouper par — B-02 (Lot A audit) : seul le groupement "step" est
        # implemente dans le moteur, le menu est desactive en attendant.
        ctk.CTkLabel(
            grid, text="Grouper par (bientôt) :", font=("Segoe UI", 11),
        ).grid(row=0, column=0, sticky="w", pady=4)
        group_menu = ctk.CTkOptionMenu(
            grid,
            variable=self.group_by,
            values=["step", "date", "location"],
            width=120, height=28, corner_radius=6,
            state="disabled",
        )
        group_menu.grid(row=0, column=1, sticky="e", pady=4)
        ModernToolTip(group_menu, "Pas encore applique au PDF : groupement par etape uniquement")

        # Format date
        ctk.CTkLabel(
            grid, text="Format date :", font=("Segoe UI", 11),
        ).grid(row=1, column=0, sticky="w", pady=4)
        date_menu = ctk.CTkOptionMenu(
            grid,
            variable=self.date_format,
            values=["%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d", "%d %B %Y", "%B %d, %Y"],
            width=120, height=28, corner_radius=6,
        )
        date_menu.grid(row=1, column=1, sticky="e", pady=4)
        ModernToolTip(date_menu, "Comment les dates sont affichees dans l'album")

        # B-02 (Lot A audit) : la table des matieres n'est pas generee par
        # le moteur — case desactivee en attendant l'implementation.
        toc_cb = ctk.CTkCheckBox(
            card.content, text="Inclure une table des matières (bientôt)",
            variable=self.include_toc, corner_radius=4,
            state="disabled",
        )
        toc_cb.pack(anchor="w", pady=(4, 6))
        ModernToolTip(
            toc_cb,
            "Pas encore applique au PDF final."
        )

        # ───────────── Bloc 2 : SOURCES DE TEXTE ─────────────
        section_header(
            "2. Sources de texte",
            "D'ou viennent les titres et les legendes des sections.",
        )
        comments_cb = ctk.CTkCheckBox(
            card.content, text="Afficher les commentaires des photos",
            variable=self.enable_comments, corner_radius=4,
        )
        comments_cb.pack(anchor="w", pady=2)
        ModernToolTip(
            comments_cb,
            "Affiche les commentaires Polarsteps sous chaque photo."
        )
        # B-02 (Lot A audit) : option non cablee dans le moteur (les titres
        # auto couvrent partiellement le besoin) — desactivee.
        folders_cb = ctk.CTkCheckBox(
            card.content,
            text="Utiliser les noms de dossiers comme titres (bientôt)",
            variable=self.use_folder_names, corner_radius=4,
            state="disabled",
        )
        folders_cb.pack(anchor="w", pady=2)
        ModernToolTip(
            folders_cb,
            "Pas encore applique au PDF final. Voir 'Titres automatiques'."
        )

        # ───────────── Bloc 3 : MISE EN VALEUR AUTO ─────────────
        section_header(
            "3. Mise en valeur automatique",
            "Disposition intelligente selon l'orientation des photos.",
        )
        # B-02 (Lot A audit) : smart_mosaic est depreciee (la disposition est
        # toujours adaptative) et full_page_photos n'est pas cablee — cases
        # desactivees pour ne pas suggerer un effet inexistant.
        mosaic_cb = ctk.CTkCheckBox(
            card.content, text="Mosaïque intelligente (toujours active)",
            variable=self.smart_mosaic, corner_radius=4,
            state="disabled",
        )
        mosaic_cb.pack(anchor="w", pady=2)
        ModernToolTip(
            mosaic_cb,
            "La grille s'adapte deja automatiquement au format des photos."
        )
        fullpage_cb = ctk.CTkCheckBox(
            card.content, text="Photos pleine page pour les panoramas (bientôt)",
            variable=self.full_page_photos, corner_radius=4,
            state="disabled",
        )
        fullpage_cb.pack(anchor="w", pady=2)
        ModernToolTip(
            fullpage_cb,
            "Pas encore applique au PDF final."
        )
        self._add_todo_note(card.content)

    def _reset_content(self):
        """Réinitialise les paramètres de contenu."""
        self.group_by.set("step")
        self.date_format.set("%d/%m/%Y")
        self.include_toc.set(False)
        self.enable_comments.set(False)
        self.use_folder_names.set(False)
        self.smart_mosaic.set(False)
        self.full_page_photos.set(False)
        self.log("Contenu et organisation réinitialisé")

    def _create_quality_card(self, parent):
        """Carte qualité et cache."""
        card = ModernCard(parent, "Qualité et cache", "⚙️",
                         reset_callback=self._reset_quality)
        card.pack(fill="x", pady=(0, 10))

        grid = ctk.CTkFrame(card.content, fg_color="transparent")
        grid.pack(fill="x")
        grid.grid_columnconfigure((0, 1), weight=1)

        # B-02 (Lot A audit) : qualite PDF et cache d'images ne sont pas
        # cables dans le moteur (le cache n'est jamais alimente) — controles
        # desactives en attendant une vraie integration.
        row = 0
        ctk.CTkLabel(grid, text="Qualité PDF (bientôt):", font=("Segoe UI", 11)).grid(row=row, column=0, sticky="w", pady=4)
        quality_menu = ctk.CTkOptionMenu(
            grid,
            variable=self.pdf_quality,
            values=["high", "medium", "low"],
            width=120, height=28, corner_radius=6,
            state="disabled",
        )
        quality_menu.grid(row=row, column=1, sticky="e", pady=4)
        ModernToolTip(quality_menu, "Pas encore applique au PDF final.")

        # Cache quality
        row += 1
        ctk.CTkLabel(grid, text="Qualité cache (bientôt):", font=("Segoe UI", 11)).grid(row=row, column=0, sticky="w", pady=4)
        cache_frame = ctk.CTkFrame(grid, fg_color="transparent")
        cache_frame.grid(row=row, column=1, sticky="e", pady=4)

        self.cache_slider = ctk.CTkSlider(
            cache_frame, from_=50, to=100, variable=self.cache_quality, width=80,
            state="disabled",
        )
        self.cache_slider.pack(side="left", padx=(0, 4))
        self.cache_label = ctk.CTkLabel(cache_frame, text=f"{self.cache_quality.get()}%", width=45, font=("Segoe UI", 10))
        self.cache_label.pack(side="left")
        self.cache_quality.trace_add("write", lambda *_: self.cache_label.configure(text=f"{int(self.cache_quality.get())}%"))
        ModernToolTip(self.cache_slider, "Pas encore applique au PDF final.")

        # Use cache checkbox
        cache_cb = ctk.CTkCheckBox(
            card.content, text="Utiliser le cache d'images (bientôt)",
            variable=self.use_cache, corner_radius=4,
            state="disabled",
        )
        cache_cb.pack(anchor="w", pady=(8, 4))
        ModernToolTip(cache_cb, "Pas encore applique : le cache n'est pas alimente par le moteur.")
        self._add_todo_note(card.content)

        # Clear cache button
        clear_btn = ctk.CTkButton(
            card.content,
            text="🗑️ Vider le cache",
            command=self._clear_cache,
            width=140, height=32, corner_radius=6,
            fg_color=COLORS["secondary"],
            hover_color=COLORS["danger"]
        )
        clear_btn.pack(anchor="w", pady=(8, 0))
        ModernToolTip(clear_btn, "Supprime tous les fichiers en cache pour libérer de l'espace disque")

    def _reset_quality(self):
        """Réinitialise les paramètres de qualité."""
        self.pdf_quality.set("high")
        self.cache_quality.set(85)
        self.use_cache.set(True)
        self.log("Qualité et cache réinitialisé")

    def _create_auto_titles_card(self, parent):
        """Carte génération automatique des titres depuis la structure de dossiers.

        Refonte : on a supprime la case "Activer..." qui grisait les champs.
        Les options sont desormais TOUJOURS modifiables (l'utilisateur peut
        ecrire son template personnel sans devoir cocher d'abord), et la
        generation auto est activee par defaut.
        """
        card = ModernCard(parent, "Titres automatiques", "🏷️",
                         reset_callback=self._reset_auto_titles)
        card.pack(fill="x", pady=(0, 10))

        # B-11 (Lot B audit) : la generation auto n'est plus forcee a True.
        # Elle redevient opt-in — decochee, les titres d'etapes restent
        # "Nom de l'etape - date" (comportement historique). Le forcage
        # supprimait silencieusement la date des titres pour tout le monde.
        enable_cb = ctk.CTkCheckBox(
            card.content,
            text="Activer la génération automatique des titres",
            variable=self.auto_titles_enabled,
            corner_radius=4,
        )
        enable_cb.pack(anchor="w", pady=(0, 4))
        ModernToolTip(
            enable_cb,
            "Decoche : les titres restent 'Nom de l'etape - date'. "
            "Coche : les titres sont generes avec le template ci-dessous."
        )

        ctk.CTkLabel(
            card.content,
            text=(
                "Quand l'option est active, les titres sont generes depuis "
                "les noms d'etapes/dossiers avec le template ci-dessous."
            ),
            font=("Segoe UI", 10),
            text_color=DS_COLORS["text_muted"],
            justify="left", wraplength=480,
        ).pack(anchor="w", pady=(0, 8))

        # Options frame (toujours activee maintenant)
        self.auto_titles_options = ctk.CTkFrame(card.content, fg_color="transparent")
        self.auto_titles_options.pack(fill="x")

        grid = ctk.CTkFrame(self.auto_titles_options, fg_color="transparent")
        grid.pack(fill="x")
        grid.grid_columnconfigure((0, 1), weight=1)

        # Template principal
        row = 0
        ctk.CTkLabel(grid, text="Template:", font=("Segoe UI", 11)).grid(row=row, column=0, sticky="w", pady=4)

        # Importer les templates disponibles
        from src.utils.folder_title_generator import TITLE_TEMPLATES, get_template_names as get_title_templates
        template_names = get_title_templates()

        self.title_template_menu = ctk.CTkOptionMenu(
            grid,
            values=template_names,
            command=self._on_title_template_change,
            width=150, height=28, corner_radius=6
        )
        self.title_template_menu.grid(row=row, column=1, sticky="e", pady=4)
        ModernToolTip(self.title_template_menu, "Template de titre prédéfini.\nVariables: {Lieu}, {Date}, {Type}, {Année}, {Mois}, {Nom}")

        # Template personnalisé
        row += 1
        ctk.CTkLabel(grid, text="Personnalisé:", font=("Segoe UI", 11)).grid(row=row, column=0, sticky="w", pady=4)
        self.custom_template_entry = ctk.CTkEntry(
            grid, textvariable=self.auto_titles_template,
            placeholder_text="{Lieu} — {Date}",
            width=180, height=28
        )
        self.custom_template_entry.grid(row=row, column=1, sticky="e", pady=4)
        ModernToolTip(self.custom_template_entry, "Template personnalisé.\nVariables disponibles:\n• {Lieu} - Nom du lieu\n• {Date} - Date formatée\n• {Type} - Type d'événement\n• {Année} - Année\n• {Mois} - Mois\n• {Nom} - Nom original")

        # Template de secours
        row += 1
        ctk.CTkLabel(grid, text="Secours:", font=("Segoe UI", 11)).grid(row=row, column=0, sticky="w", pady=4)
        self.fallback_template_entry = ctk.CTkEntry(
            grid, textvariable=self.auto_titles_fallback,
            placeholder_text="{Nom}",
            width=180, height=28
        )
        self.fallback_template_entry.grid(row=row, column=1, sticky="e", pady=4)
        ModernToolTip(self.fallback_template_entry, "Template utilisé si l'analyse du dossier échoue (confiance faible)")

        # Options de nettoyage
        clean_cb = ctk.CTkCheckBox(
            self.auto_titles_options,
            text="Supprimer les indices numériques (01_, 001_)",
            variable=self.auto_titles_clean_indices,
            corner_radius=4
        )
        clean_cb.pack(anchor="w", pady=(8, 4))
        ModernToolTip(clean_cb, "Supprime les préfixes numériques comme 01_, 001_, etc.")

        normalize_cb = ctk.CTkCheckBox(
            self.auto_titles_options,
            text="Normaliser les dates",
            variable=self.auto_titles_normalize_dates,
            corner_radius=4
        )
        normalize_cb.pack(anchor="w", pady=4)
        ModernToolTip(normalize_cb, "Convertit les formats de dates (2024_01_15 → 15 Janvier 2024)")

        capitalize_cb = ctk.CTkCheckBox(
            self.auto_titles_options,
            text="Capitaliser les mots",
            variable=self.auto_titles_capitalize,
            corner_radius=4
        )
        capitalize_cb.pack(anchor="w", pady=4)
        ModernToolTip(capitalize_cb, "Met en majuscule la première lettre de chaque mot")

        # Bouton de test — icone loupe vectorielle (lieu de l'emoji 🔍 peu lisible).
        # On la garde en attribut de l'instance pour eviter le garbage-collect
        # du CTkImage (sinon l'icone disparait au prochain GC pass).
        self._search_icon = IconLoader.get("search", size=16, color="white")
        test_btn = ctk.CTkButton(
            self.auto_titles_options,
            text="  Tester sur le dossier actuel" if self._search_icon
                  else "⌕  Tester sur le dossier actuel",
            image=self._search_icon, compound="left",
            command=self._test_auto_titles,
            width=220, height=32, corner_radius=6,
            fg_color=COLORS["secondary"],
            hover_color=COLORS["primary"]
        )
        test_btn.pack(anchor="w", pady=(12, 0))
        ModernToolTip(test_btn, "Analyse le dossier sélectionné et affiche les titres générés")

        # Aperçu des résultats
        self.auto_titles_preview = ctk.CTkLabel(
            self.auto_titles_options,
            text="",
            font=("Consolas", 9),
            text_color=COLORS["text_muted"],
            justify="left",
            wraplength=280
        )
        self.auto_titles_preview.pack(anchor="w", pady=(8, 0))

        # Plus d'etat initial a appliquer : les champs sont toujours editables.

    def _on_auto_titles_toggle(self):
        """No-op : la case "Activer..." a ete retiree de l'UI.

        Cette methode reste appelable au cas ou du code legacy l'invoque
        (reset_auto_titles, persistence, etc.) mais ne fait plus rien.
        """
        return
        # Code legacy ci-dessous (jamais execute) — conserve en commentaire
        # pour reference si on doit reactiver l'option un jour.
        enabled = self.auto_titles_enabled.get()
        state = "normal" if enabled else "disabled"

        # Mettre à jour l'état des widgets enfants
        for widget in self.auto_titles_options.winfo_children():
            try:
                if hasattr(widget, 'configure'):
                    widget.configure(state=state)
            except:
                pass
            # Pour les frames, parcourir les enfants
            if isinstance(widget, ctk.CTkFrame):
                for child in widget.winfo_children():
                    try:
                        if hasattr(child, 'configure'):
                            child.configure(state=state)
                    except:
                        pass

    def _on_title_template_change(self, template_name):
        """Applique un template de titre prédéfini."""
        from src.utils.folder_title_generator import get_template
        template = get_template(template_name)
        self.auto_titles_template.set(template)

    def _test_auto_titles(self):
        """Teste la génération de titres sur le dossier actuel."""
        if not self.input_folder.get():
            messagebox.showwarning("Attention", "Veuillez d'abord sélectionner un dossier source.")
            return

        try:
            from src.utils.folder_title_generator import FolderTitleGenerator

            generator = FolderTitleGenerator(
                template=self.auto_titles_template.get(),
                fallback_template=self.auto_titles_fallback.get(),
                clean_indices=self.auto_titles_clean_indices.get(),
                normalize_dates=self.auto_titles_normalize_dates.get(),
                capitalize_words=self.auto_titles_capitalize.get()
            )

            input_path = Path(self.input_folder.get())
            results = generator.analyze_folder_structure(str(input_path))

            # Afficher les résultats
            preview_lines = []
            for item in results[:5]:  # Limiter à 5 résultats
                indent = "  " * item['level']
                title = item['title']
                conf = item['metadata']['confidence']
                preview_lines.append(f"{indent}• {title} ({conf*100:.0f}%)")

            if len(results) > 5:
                preview_lines.append(f"... et {len(results) - 5} autres")

            self.auto_titles_preview.configure(text="\n".join(preview_lines))
            self.log(f"Analyse terminée: {len(results)} dossiers trouvés")

        except Exception as e:
            self.log(f"Erreur analyse: {e}")
            self.auto_titles_preview.configure(text=f"Erreur: {e}")

    def _reset_auto_titles(self):
        """Réinitialise les paramètres de titres automatiques.

        B-11 audit : le defaut redevient desactive (opt-in), comme dans
        Settings.
        """
        self.auto_titles_enabled.set(False)
        self.auto_titles_template.set("{Lieu} — {Date}")
        self.auto_titles_fallback.set("{Nom}")
        self.auto_titles_clean_indices.set(True)
        self.auto_titles_normalize_dates.set(True)
        self.auto_titles_capitalize.set(True)
        try:
            self.auto_titles_preview.configure(text="")
        except Exception:
            pass
        self.log("Titres automatiques réinitialisés")

    def _clear_cache(self):
        """Vide le cache d'images."""
        try:
            from src.utils.image_cache import ImageCache
            cache = ImageCache()
            count = cache.clear_cache()
            self.log(f"Cache vidé: {count} fichiers supprimés")
            messagebox.showinfo("Cache vidé", f"{count} fichiers ont été supprimés du cache.")
        except Exception as e:
            self.log(f"Erreur lors du vidage du cache: {e}")
            messagebox.showerror("Erreur", f"Impossible de vider le cache:\n{e}")

    def _create_footer(self):
        """Crée le pied de page (refonte 2026.2 : row=2 grid, 72 px).

        Layout 3 colonnes :
        - col 0 : actions tertiaires (Sauver, Ouvrir, Refaire le tour)
        - col 1 : status + progress bar (weight=1, prend tout l'espace)
        - col 2 : sticky actions (Apercu + Generer)
        """
        footer = ctk.CTkFrame(
            self, fg_color=COLORS["bg_card"],
            corner_radius=0,
            border_color=DS_COLORS["border"],
            border_width=0,
            height=56,
        )
        footer.grid(row=2, column=0, columnspan=3, sticky="ew")
        footer.grid_propagate(False)
        footer.grid_columnconfigure(0, weight=0, minsize=240)
        footer.grid_columnconfigure(1, weight=1)
        # Col 2 reservee pour l'overlay (.place()) en bas-droite (~290 px)
        footer.grid_columnconfigure(2, weight=0, minsize=290)

        # ── Col 0 : actions tertiaires ──
        actions_left = ctk.CTkFrame(footer, fg_color="transparent")
        actions_left.grid(row=0, column=0, padx=(SPACING["base"], SPACING["sm"]),
                          pady=SPACING["sm"], sticky="w")

        ctk.CTkButton(
            actions_left, text="Sauver",
            command=self.save_config,
            width=72, height=32,
            corner_radius=RADIUS["base"], font=FONTS["body_sm"],
            fg_color="transparent", text_color=DS_COLORS["text"],
            hover_color=DS_COLORS["bg_hover"],
            border_width=1, border_color=DS_COLORS["border"],
        ).pack(side="left", padx=(0, SPACING["xs"]))

        ctk.CTkButton(
            actions_left, text="Ouvrir",
            command=self.open_output_folder,
            width=72, height=32,
            corner_radius=RADIUS["base"], font=FONTS["body_sm"],
            fg_color="transparent", text_color=DS_COLORS["text"],
            hover_color=DS_COLORS["bg_hover"],
            border_width=1, border_color=DS_COLORS["border"],
        ).pack(side="left", padx=(0, SPACING["xs"]))

        ctk.CTkButton(
            actions_left, text="Aide",
            command=self._show_wizard_again,
            width=64, height=32,
            corner_radius=RADIUS["base"], font=FONTS["body_sm"],
            fg_color="transparent", text_color=DS_COLORS["text"],
            hover_color=DS_COLORS["bg_hover"],
            border_width=1, border_color=DS_COLORS["border"],
        ).pack(side="left")

        # ── Col 1 : status + progress bar ──
        status_block = ctk.CTkFrame(footer, fg_color="transparent")
        status_block.grid(row=0, column=1, sticky="ew",
                          padx=SPACING["base"], pady=SPACING["sm"])
        status_block.grid_columnconfigure(0, weight=1)

        status_line = ctk.CTkFrame(status_block, fg_color="transparent")
        status_line.grid(row=0, column=0, sticky="ew")

        self.status_label = ctk.CTkLabel(
            status_line,
            textvariable=self.status_text,
            font=FONTS["label_sm"],
            text_color=DS_COLORS["text"],
        )
        self.status_label.pack(side="left")

        self.progress_label = ctk.CTkLabel(
            status_line,
            text="0 %",
            font=FONTS["caption"],
            text_color=DS_COLORS["text_muted"],
        )
        self.progress_label.pack(side="right")

        self.progress_bar = ctk.CTkProgressBar(
            status_block,
            height=8,
            corner_radius=4,
            progress_color=DS_COLORS["primary"],
            fg_color=DS_COLORS["bg_disabled"],
            border_width=0,
        )
        self.progress_bar.grid(row=1, column=0, sticky="ew",
                                pady=(SPACING["xxs"], 0))
        self.progress_bar.set(0)

        # Col 2 vide : reserve pour l'overlay sticky (Apercu / Generer).
        # Voir _create_sticky_generate_button pour le placement.

        self._footer_widget = footer

    def _create_sticky_generate_button(self):
        """Zone d'action 'Apercu + Generer' ancree dans le footer (col 2).

        Refonte : on ne flotte plus en .place() au-dessus du contenu, ce
        qui masquait l'estimateur, le footer et tout ce qui se trouvait
        derriere. Les boutons sont maintenant des enfants directs du
        footer (col 2 reservee), donc rien n'est jamais cache.
        """
        if not hasattr(self, "_footer_widget"):
            return
        host = ctk.CTkFrame(self._footer_widget, fg_color="transparent")
        host.grid(row=0, column=2, sticky="e",
                   padx=(SPACING["sm"], SPACING["base"]),
                   pady=SPACING["sm"])
        self._sticky_host = host
        self._btn_frame = host  # compat avec _set_busy

        self.preview_btn = ctk.CTkButton(
            host, text="Apercu",
            command=self.preview_album,
            width=96, height=38,
            corner_radius=RADIUS["base"], font=FONTS["button"],
            fg_color="transparent", border_width=2,
            border_color=DS_COLORS["primary"],
            text_color=DS_COLORS["primary"],
            hover_color=DS_COLORS["primary_subtle"],
        )
        self.preview_btn.pack(side="left", padx=(0, SPACING["xs"]))

        self.generate_btn = ctk.CTkButton(
            host, text="Generer",
            command=self.generate_album,
            width=140, height=38,
            corner_radius=RADIUS["base"], font=FONTS["button_lg"],
            fg_color=DS_COLORS["success"],
            hover_color=DS_COLORS["success_hover"],
            text_color="white",
        )
        self.generate_btn.pack(side="left")

        # Annuler : cree mais pas pack (apparait via _set_busy(True))
        self.cancel_btn = ctk.CTkButton(
            host, text="Annuler",
            command=self.request_cancel,
            width=96, height=38,
            corner_radius=RADIUS["base"], font=FONTS["button"],
            fg_color=DS_COLORS["danger"],
            hover_color=DS_COLORS["danger_hover"],
            text_color="white",
        )

    # ==================== Raccourcis clavier (Lot A) ====================

    def _register_shortcuts(self):
        """Enregistre les raccourcis clavier globaux.

        Ctrl+1/2/3 : modes UI Debutant/Avance/Expert
        Ctrl+4     : focus colonne parametres
        Ctrl+5     : focus apercu
        Ctrl+G     : Generer mon album
        Ctrl+Shift+G : Generer tous
        Ctrl+N     : Nouveau projet
        Ctrl+S     : Sauver config
        Escape     : annuler le traitement en cours
        """
        try:
            # Ctrl+1/2/3 ne changent plus de mode (le toggle a ete retire).
            # Ils naviguent maintenant entre les 3 premiers onglets pour
            # rester utiles (et coherents avec F1..F5).
            self.bind_all("<Control-Key-1>", lambda e: self._goto_tab(0))
            self.bind_all("<Control-Key-2>", lambda e: self._goto_tab(1))
            self.bind_all("<Control-Key-3>", lambda e: self._goto_tab(2))
            self.bind_all("<Control-Key-4>", lambda e: self._shortcut_focus_params())
            self.bind_all("<Control-Key-5>", lambda e: self._shortcut_focus_preview())
            self.bind_all("<Control-g>", lambda e: self._shortcut_generate())
            # Lot H : Ctrl+Shift+G robuste sur tous les layouts/etats Verr.Maj.
            # On garde aussi <Control-G> en compat pour ne pas casser l'existant.
            self.bind_all("<Control-Shift-Key-G>", lambda e: self._shortcut_generate_all())
            self.bind_all("<Control-G>",           lambda e: self._shortcut_generate_all())
            self.bind_all("<Control-n>", lambda e: self._shortcut_new_project())
            self.bind_all("<Control-s>", lambda e: self._shortcut_save_config())
            self.bind_all("<Escape>", lambda e: self._cancel_if_running())
            # Refonte 2026.2 : command palette + navigation onglets
            self.bind_all("<Control-k>", lambda e: self.open_command_palette())
            self.bind_all("<Control-K>", lambda e: self.open_command_palette())
            self.bind_all("<F1>", lambda e: self._goto_tab(0))
            self.bind_all("<F2>", lambda e: self._goto_tab(1))
            self.bind_all("<F3>", lambda e: self._goto_tab(2))
            self.bind_all("<F4>", lambda e: self._goto_tab(3))
            self.bind_all("<F5>", lambda e: self._goto_tab(4))
            self.bind_all("<Control-b>", lambda e: self._toggle_sidebar())
        except Exception:
            logging.exception("Cannot register shortcuts")

    # ==================== Navigation onglets + sidebar ====================

    def _goto_tab(self, idx: int):
        """Active l'onglet idx (0..4) et synchronise le stepper."""
        try:
            names = getattr(self, "_tab_names", [])
            if not names or idx < 0 or idx >= len(names):
                return "break"
            self.tabs.set(names[idx])
            if hasattr(self, "stepper"):
                self.stepper.set_current(idx)
        except Exception:
            logging.exception("goto_tab failed")
        return "break"

    def _wire_tabs_to_stepper(self):
        """Synchronise le stepper avec le changement d'onglet utilisateur.

        CTkTabview n'a pas de callback natif sur changement d'onglet ; on
        observe le segmented_button qui pilote l'affichage.
        """
        try:
            sb = self.tabs._segmented_button
            original_command = sb.cget("command")

            def _on_tab_change(value):
                # Met à jour le stepper
                try:
                    names = getattr(self, "_tab_names", [])
                    if value in names and hasattr(self, "stepper"):
                        self.stepper.set_current(names.index(value))
                except Exception:
                    pass
                # Délègue à la commande originale (qui change l'onglet visible)
                if callable(original_command):
                    return original_command(value)

            sb.configure(command=_on_tab_change)
        except Exception:
            logging.exception("Cannot wire tabs to stepper")

    def _toggle_sidebar(self):
        """Ctrl+B : replie / déplie la sidebar."""
        if hasattr(self, "sidebar"):
            try:
                self.sidebar.toggle()
            except Exception:
                logging.exception("Sidebar toggle failed")
        return "break"

    def open_command_palette(self, *_args):
        """Ouvre la palette de commandes (Ctrl+K)."""
        try:
            actions = [
                ("Générer l'album courant", self.generate_album),
                ("Aperçu rapide", self.preview_album),
                ("Générer tous les projets prêts", lambda: self._shortcut_generate_all()),
                ("Nouveau projet…", self._shortcut_new_project),
                ("Sauver la configuration", self.save_config),
                ("Ouvrir le dossier de sortie", self.open_output_folder),
                ("Vider le cache d'images", self._clear_cache),
                ("Refaire le tour (wizard)", self._show_wizard_again),
                ("Onglet 1 — Source", lambda: self._goto_tab(0)),
                ("Onglet 2 — Mise en page", lambda: self._goto_tab(1)),
                ("Onglet 3 — Style", lambda: self._goto_tab(2)),
                ("Onglet 4 — Texte", lambda: self._goto_tab(3)),
                ("Onglet 5 — Export", lambda: self._goto_tab(4)),
                # Les actions "Mode Debutant/Avance/Expert" ont ete retirees :
                # le toggle de mode n'existe plus dans l'IHM.
                ("Replier / Déplier la sidebar", self._toggle_sidebar),
                ("Annuler la génération en cours",
                 lambda: self.request_cancel() if self._busy else None),
            ]
            CommandPalette(self, actions)
        except Exception:
            logging.exception("Cannot open command palette")
        return "break"

    def _shortcut_set_mode(self, mode):
        try:
            if hasattr(self, "mode_toggle"):
                self.mode_toggle.set(mode)
            else:
                self._on_mode_change(mode)
        except Exception:
            logging.exception("Shortcut set_mode failed")
        return "break"

    def _flash_highlight(self, widget, duration_ms: int = 500):
        """Lot H : Highlight visuel temporaire d'un panneau (border accent)."""
        if widget is None:
            return
        try:
            orig_color = widget.cget("border_color")
            orig_width = widget.cget("border_width")
            widget.configure(border_color=DS_COLORS["primary"], border_width=3)
            self.after(duration_ms, lambda: self._revert_highlight(widget, orig_color, orig_width))
        except Exception:
            pass

    def _revert_highlight(self, widget, orig_color, orig_width):
        try:
            widget.configure(border_color=orig_color, border_width=orig_width)
        except Exception:
            pass

    def _shortcut_focus_params(self):
        try:
            if hasattr(self, "main_container"):
                self.main_container.focus_set()
                # Le flash visuel suffit, on enleve le toast pour eviter le
                # pop-up systematique a chaque Ctrl+4.
                self._flash_highlight(self.main_container)
        except Exception:
            logging.exception("Shortcut focus_params failed")
        return "break"

    def _shortcut_focus_preview(self):
        try:
            if hasattr(self, "preview_pane"):
                self.preview_pane.focus_set()
                # Idem : flash uniquement, pas de toast.
                self._flash_highlight(self.preview_pane)
        except Exception:
            logging.exception("Shortcut focus_preview failed")
        return "break"

    def _shortcut_generate(self):
        if not getattr(self, "_busy", False):
            self.generate_album()
        return "break"

    def _shortcut_generate_all(self):
        if getattr(self, "_busy", False):
            return "break"
        try:
            ready = self.library.ready_projects()
            self._generate_all_projects(ready)
        except Exception:
            logging.exception("Shortcut generate_all failed")
        return "break"

    def _shortcut_new_project(self):
        try:
            project = self._make_new_project()
            if project is not None:
                self.library.add(project)
                self.library.set_current(project.id)
                self.library.save()
                if hasattr(self, "library_panel"):
                    self.library_panel.refresh()
        except Exception:
            logging.exception("Shortcut new_project failed")
        return "break"

    def _shortcut_save_config(self):
        try:
            self.save_config()
        except Exception:
            logging.exception("Shortcut save_config failed")
        return "break"

    def _cancel_if_running(self):
        """Demande l'annulation du traitement en cours (Escape ou bouton Annuler)."""
        if getattr(self, "_busy", False):
            self.request_cancel()
        return "break"

    # ==================== Etats de traitement (Lot D) ====================

    def _is_input_ready(self) -> bool:
        try:
            folder = self.input_folder.get()
            output = self.output_file.get()
        except Exception:
            return False
        if not folder or not output:
            return False
        try:
            return (Path(folder) / "trip.json").exists()
        except Exception:
            return False

    def _refresh_action_buttons(self):
        """Met a jour l'etat enabled/disabled des boutons P0/P1 selon la source."""
        if not hasattr(self, "generate_btn"):
            return
        if self._busy:
            new_state = "disabled"
        else:
            new_state = "normal" if self._is_input_ready() else "disabled"
        try:
            self.generate_btn.configure(state=new_state)
            if hasattr(self, "preview_btn"):
                self.preview_btn.configure(state=new_state)
        except Exception:
            pass

    def _set_busy(self, busy: bool):
        """Bascule l'IHM en mode traitement / repos.

        Refonte 2026.2 : le bouton Annuler remplace visuellement Generer
        dans le footer (col 2). Sans busy : Apercu + Generer. Pendant
        busy : Apercu + Annuler.
        """
        self._busy = busy
        if busy:
            self._cancel_event.clear()
            try:
                # Lot G : re-activer le bouton Annuler avant de le packer.
                self.cancel_btn.configure(state="normal")
                # Cache Generer, montre Cancel a sa place
                self.generate_btn.pack_forget()
                self.cancel_btn.pack(side="left")
            except Exception:
                pass
        else:
            try:
                self.cancel_btn.pack_forget()
                self.generate_btn.pack(side="left")
            except Exception:
                pass
        self._refresh_action_buttons()

    def request_cancel(self):
        """Active le drapeau d'annulation et previent l'utilisateur."""
        if not self._busy:
            return
        self._cancel_event.set()
        try:
            self.cancel_btn.configure(state="disabled")
        except Exception:
            pass
        self.log("Annulation demandee...")
        if hasattr(self, "toasts"):
            self.toasts.warning(
                "Annulation demandee. La generation s'arrete a la "
                "prochaine page.",
                duration=4000,
            )

    def _set_progress(self, fraction: float, label: str | None = None):
        """Met a jour la barre et le pourcentage (thread-main only)."""
        try:
            value = max(0.0, min(1.0, float(fraction)))
            self.progress_bar.set(value)
            if hasattr(self, "progress_label"):
                pct = int(round(value * 100))
                self.progress_label.configure(text=f"{pct} %" if label is None else label)
        except Exception:
            pass

    # ==================== Actions ====================

    def browse_input(self):
        folder = filedialog.askdirectory(title="Sélectionner le dossier Polarsteps")
        if folder:
            self.input_folder.set(folder)
            self.log(f"Dossier sélectionné: {folder}")

    def browse_output(self):
        file = filedialog.asksaveasfilename(
            title="Enregistrer le PDF",
            defaultextension=".pdf",
            filetypes=[("PDF files", "*.pdf")]
        )
        if file:
            self.output_file.set(file)

    def browse_cover(self):
        file = filedialog.askopenfilename(
            title="Sélectionner l'image de couverture",
            filetypes=[("Images", "*.jpg *.jpeg *.png *.webp")]
        )
        if file:
            self.cover_image.set(file)

    def open_output_folder(self):
        output_path = Path(self.output_file.get())
        folder = output_path.parent if output_path.exists() else Path.home()

        if sys.platform == "win32":
            os.startfile(folder)
        elif sys.platform == "darwin":
            subprocess.run(["open", folder])
        else:
            subprocess.run(["xdg-open", folder])

    # ──────────────────────────────────────────────────────────────────
    # Layout presets : builtins + user (persiste dans ~/.autobook)
    # ──────────────────────────────────────────────────────────────────

    def _user_layout_presets_path(self) -> Path:
        return Path.home() / ".autobook" / "layout_presets.json"

    def _load_user_layout_presets(self) -> dict:
        try:
            p = self._user_layout_presets_path()
            if p.exists():
                return json.loads(p.read_text(encoding="utf-8")) or {}
        except Exception:
            logging.exception("Failed to load user layout presets")
        return {}

    def _save_user_layout_presets(self, data: dict) -> None:
        try:
            p = self._user_layout_presets_path()
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps(data, ensure_ascii=False, indent=2),
                          encoding="utf-8")
        except Exception:
            logging.exception("Failed to save user layout presets")

    def _apply_layout_preset(self, preset: dict, name: str = "") -> None:
        """Applique un preset (builtins ou user) aux StringVars/IntVars.

        Met aussi a jour le label "Preset actif : ..." et redessine l'apercu
        pour que l'utilisateur voie immediatement les valeurs s'appliquer.
        """
        try:
            self.landscape_mode.set(bool(preset.get("landscape", False)))
            self.photos_per_page.set(int(preset.get("ppp", 4)))
            self.page_margin.set(int(preset.get("margin", 12)))
            self.photo_spacing.set(int(preset.get("spacing", 5)))
        except Exception:
            logging.exception("Cannot apply layout preset")
        # Mise en evidence visuelle du preset actif
        if hasattr(self, "_layout_active_lbl"):
            try:
                if name:
                    ori = "Paysage" if preset.get("landscape") else "Portrait"
                    self._layout_active_lbl.configure(
                        text=(f"Preset actif : {name} — {ori}, "
                                f"{int(preset.get('ppp', 4))} photo(s)/page, "
                                f"marge {int(preset.get('margin', 12))}mm, "
                                f"espacement {int(preset.get('spacing', 5))}mm"),
                        text_color=GROUPS[GroupKey.LAYOUT]["accent"],
                    )
                else:
                    self._layout_active_lbl.configure(
                        text="Preset actif : aucun (reglages manuels)",
                        text_color=DS_COLORS["text_muted"],
                    )
            except Exception:
                pass
        if hasattr(self, "preview_pane"):
            self.preview_pane.schedule_refresh()

    def _render_layout_presets(self) -> None:
        """(Re)dessine la rangee des boutons-presets (builtins + user)."""
        host = getattr(self, "_layout_presets_frame", None)
        if host is None:
            return
        for w in host.winfo_children():
            try:
                w.destroy()
            except Exception:
                pass

        # Builtins puis user
        builtins = getattr(self, "_builtin_layout_presets", {})
        users = self._load_user_layout_presets()

        for name, p in builtins.items():
            btn = ctk.CTkButton(
                host, text=name,
                command=lambda pp=p, nn=name: self._apply_layout_preset(pp, nn),
                width=78, height=28, corner_radius=6,
                font=("Segoe UI", 11),
                fg_color="transparent",
                text_color=DS_COLORS["text"],
                hover_color=DS_COLORS["bg_hover"],
                border_width=1, border_color=DS_COLORS["border"],
            )
            btn.pack(side="left", padx=(0, 4), pady=2)
            ModernToolTip(btn, p.get("desc", ""))

        # Separateur visuel
        if users:
            sep = ctk.CTkFrame(host, fg_color=DS_COLORS["border"],
                                  width=1, height=22)
            sep.pack(side="left", padx=6, pady=4)

        # User-presets (avec bouton X pour supprimer)
        for name, p in users.items():
            wrap = ctk.CTkFrame(host, fg_color="transparent")
            wrap.pack(side="left", padx=(0, 4), pady=2)
            btn = ctk.CTkButton(
                wrap, text=name,
                command=lambda pp=p, nn=name: self._apply_layout_preset(pp, nn),
                width=78, height=28, corner_radius=6,
                font=("Segoe UI", 11),
                fg_color=GROUPS[GroupKey.LAYOUT]["accent_subtle"],
                text_color=GROUPS[GroupKey.LAYOUT]["accent_text"],
                hover_color=DS_COLORS["bg_hover"],
                border_width=1,
                border_color=GROUPS[GroupKey.LAYOUT]["accent"],
            )
            btn.pack(side="left")
            ModernToolTip(btn, p.get("desc", f"Preset utilisateur — {name}"))
            ctk.CTkButton(
                wrap, text="×",
                command=lambda n=name: self._delete_user_layout_preset(n),
                width=18, height=28, corner_radius=6,
                font=("Segoe UI", 12, "bold"),
                fg_color="transparent",
                text_color=DS_COLORS["text_muted"],
                hover_color=DS_COLORS["danger_subtle"],
            ).pack(side="left", padx=(2, 0))

    def _delete_user_layout_preset(self, name: str) -> None:
        users = self._load_user_layout_presets()
        if name in users:
            users.pop(name)
            self._save_user_layout_presets(users)
            self._render_layout_presets()

    # ──────────────────────────────────────────────────────────────────
    # Typo presets utilisateur (persiste dans ~/.autobook/typo_presets.json)
    # ──────────────────────────────────────────────────────────────────

    def _user_typo_presets_path(self) -> Path:
        return Path.home() / ".autobook" / "typo_presets.json"

    def _load_user_typo_presets(self) -> dict:
        try:
            p = self._user_typo_presets_path()
            if p.exists():
                return json.loads(p.read_text(encoding="utf-8")) or {}
        except Exception:
            logging.exception("Failed to load user typo presets")
        return {}

    def _save_user_typo_presets(self, data: dict) -> None:
        try:
            p = self._user_typo_presets_path()
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps(data, ensure_ascii=False, indent=2),
                          encoding="utf-8")
        except Exception:
            logging.exception("Failed to save user typo presets")

    # ──────────────────────────────────────────────────────────────────
    # Helper generique : prompt inline (entry + boutons) plutot qu'un
    # simpledialog systeme qui sort en plein milieu et est tres laid sur
    # certaines plateformes. On utilise une mini-Toplevel CTk stylisee.
    # ──────────────────────────────────────────────────────────────────

    def _prompt_name_inline(self, title: str, message: str,
                              on_validate, max_len: int = 32) -> None:
        """Ouvre un mini-popup CTk simple, propre, sans le rendu OS de tk.

        on_validate(name: str) est appele si l'utilisateur clique "Valider"
        avec un nom non vide. Pas d'appel si on annule ou si on ferme.
        """
        import customtkinter as ctk_local
        popup = ctk_local.CTkToplevel(self)
        popup.title(title)
        popup.geometry("420x180")
        popup.resizable(False, False)
        popup.transient(self)
        # Icone d'application sur la barre de titre (haut-gauche) + taskbar.
        # On reutilise le meme .ico que la fenetre principale.
        try:
            if getattr(sys, "frozen", False):
                base = Path(sys._MEIPASS)
            else:
                base = Path(__file__).parent.parent.parent
            icon_path = base / "assets" / "icons" / "icon.ico"
            if icon_path.exists():
                # iconbitmap doit etre fait apres que la fenetre soit visible
                # cote Windows, donc on retente apres 100 ms en plus du sync.
                try:
                    popup.iconbitmap(str(icon_path))
                except Exception:
                    pass
                popup.after(100, lambda p=popup, ic=str(icon_path):
                              p.iconbitmap(ic))
        except Exception:
            pass
        # Centrer relativement a la fenetre principale
        try:
            self.update_idletasks()
            x = self.winfo_x() + (self.winfo_width() - 420) // 2
            y = self.winfo_y() + (self.winfo_height() - 180) // 2
            popup.geometry(f"+{x}+{y}")
        except Exception:
            pass
        # Contenu
        ctk_local.CTkLabel(
            popup, text=title,
            font=("Segoe UI", 14, "bold"),
            text_color=DS_COLORS["text"],
        ).pack(pady=(18, 4), padx=20, anchor="w")
        ctk_local.CTkLabel(
            popup, text=message,
            font=("Segoe UI", 11),
            text_color=DS_COLORS["text_muted"],
            wraplength=380, justify="left",
        ).pack(padx=20, anchor="w")

        var = ctk_local.StringVar(value="")
        entry = ctk_local.CTkEntry(
            popup, textvariable=var,
            font=("Segoe UI", 12),
            height=36, corner_radius=6,
        )
        entry.pack(fill="x", padx=20, pady=(8, 8))
        entry.focus_set()

        btn_row = ctk_local.CTkFrame(popup, fg_color="transparent")
        btn_row.pack(fill="x", padx=20, pady=(0, 18))

        def _validate():
            name = var.get().strip()[:max_len]
            popup.destroy()
            if name:
                on_validate(name)

        def _cancel():
            popup.destroy()

        ctk_local.CTkButton(
            btn_row, text="Annuler", command=_cancel,
            fg_color="transparent", text_color=DS_COLORS["text_muted"],
            hover_color=DS_COLORS["bg_hover"],
            border_width=1, border_color=DS_COLORS["border"],
            height=32, corner_radius=6, width=100,
        ).pack(side="right", padx=(8, 0))

        ctk_local.CTkButton(
            btn_row, text="Sauvegarder", command=_validate,
            fg_color=DS_COLORS["primary"],
            hover_color=DS_COLORS["primary_hover"],
            text_color="white",
            height=32, corner_radius=6, width=130,
            font=("Segoe UI", 12, "bold"),
        ).pack(side="right")

        popup.bind("<Return>", lambda _e: _validate())
        popup.bind("<Escape>", lambda _e: _cancel())
        popup.grab_set()

    def _save_typo_preset_dialog(self) -> None:
        """Demande un nom (popup CTk propre), sauvegarde la config typo."""
        def _do_save(name: str):
            users = self._load_user_typo_presets()
            users[name] = {
                "title":    int(self.title_font_size.get()),
                "subtitle": int(self.subtitle_font_size.get()),
                "body":     int(self.body_font_size.get()),
                "caption":  int(self.caption_font_size.get()),
                "spacing":  float(self.line_spacing.get()),
                "align":    self.text_alignment.get() or "left",
                "desc": (
                    f"Typo perso — titre {int(self.title_font_size.get())}pt, "
                    f"corps {int(self.body_font_size.get())}pt, "
                    f"{self.text_alignment.get() or 'left'}"
                ),
            }
            self._save_user_typo_presets(users)
            if hasattr(self, "toasts"):
                self.toasts.success(
                    f"Typo '{name}' sauvegardee. Visible au prochain demarrage.",
                    duration=4000,
                )
        try:
            self._prompt_name_inline(
                title="Nouvelle typo",
                message="Donne un nom court a tes reglages typo (sans caracteres speciaux).",
                on_validate=_do_save,
            )
        except Exception:
            logging.exception("Save typo preset failed")

    def _save_layout_preset_dialog(self) -> None:
        """Demande un nom (popup CTk propre), sauve le preset layout courant."""
        def _do_save(name: str):
            users = self._load_user_layout_presets()
            users[name] = {
                "landscape": bool(self.landscape_mode.get()),
                "ppp": int(self.photos_per_page.get()),
                "margin": int(self.page_margin.get()),
                "spacing": int(self.photo_spacing.get()),
                "desc": (
                    f"Preset perso — {'Paysage' if self.landscape_mode.get() else 'Portrait'}, "
                    f"{int(self.photos_per_page.get())} photo(s)/page, "
                    f"marge {int(self.page_margin.get())}mm, "
                    f"espacement {int(self.photo_spacing.get())}mm"
                ),
            }
            self._save_user_layout_presets(users)
            self._render_layout_presets()
            if hasattr(self, "toasts"):
                self.toasts.success(
                    f"Preset '{name}' sauvegarde", duration=2500,
                )
        try:
            self._prompt_name_inline(
                title="Nouveau preset mise en page",
                message="Donne un nom court a ta combinaison (orientation + photos/page + marges).",
                on_validate=_do_save,
            )
        except Exception:
            logging.exception("Save layout preset failed")

    # ──────────────────────────────────────────────────────────────────
    # Export specs imprimeur (HTML)
    # ──────────────────────────────────────────────────────────────────

    def _export_print_specs_html(self):
        """Produit un document HTML detaille pour un imprimeur professionnel.

        Le but : fournir UN seul fichier qu'on peut envoyer par mail a un
        imprimeur, contenant toutes les specs techniques (format final,
        marges, fond perdu, profil couleur, conseil de support, etc.) avec
        une mise en page propre. On l'ouvre dans le navigateur par defaut.
        """
        from tkinter import filedialog
        from datetime import datetime
        try:
            from src.config.themes import get_theme
            theme = get_theme(self.theme_name.get()) or {}
        except Exception:
            theme = {}

        # Defauts surs si valeur manquante
        page_format = self.page_format.get() or "A4"
        # Recupere les dimensions reelles depuis Settings
        try:
            dims_pt = Settings.PAGE_FORMATS.get(page_format)
            # reportlab en points : 1 cm = 28.346 pt
            if dims_pt:
                w_cm, h_cm = dims_pt[0] / 28.3464567, dims_pt[1] / 28.3464567
            else:
                w_cm, h_cm = 21.0, 29.7
        except Exception:
            w_cm, h_cm = 21.0, 29.7
        if self.landscape_mode.get():
            w_cm, h_cm = max(w_cm, h_cm), min(w_cm, h_cm)
        else:
            w_cm, h_cm = min(w_cm, h_cm), max(w_cm, h_cm)

        # Champs cles utilises dans le HTML
        ctx = {
            "project": Path(self.input_folder.get() or "").name or "Album AutoBook",
            "date": datetime.now().strftime("%d/%m/%Y %H:%M"),
            "format_label": page_format,
            "orientation": "Paysage" if self.landscape_mode.get() else "Portrait",
            "w_cm": f"{w_cm:.1f}",
            "h_cm": f"{h_cm:.1f}",
            "page_margin": int(self.page_margin.get() or 0),
            "photo_spacing": int(self.photo_spacing.get() or 0),
            "photos_per_page": int(self.photos_per_page.get() or 1),
            "include_cover": "Oui" if self.include_cover.get() else "Non",
            "bleed": "Oui (3 mm de fond perdu)" if self.bleed_marks.get() else "Non",
            "crop_marks": "Oui" if self.crop_marks.get() else "Non",
            "print_margins": "Oui" if self.print_margins.get() else "Non",
            "book_mode": "Oui (reliure)" if self.book_mode.get() else "Non",
            "pdf_quality": getattr(self, "pdf_quality", None).get()
                              if hasattr(self, "pdf_quality") else "high",
            "theme_name": self.theme_name.get(),
            "theme_primary": theme.get("primary_color", "#1A3A5F"),
            "theme_accent": theme.get("accent_color", "#C9A961"),
            "watermark": (self.watermark_text.get() or "(aucun)"),
            "title_pt": int(self.title_font_size.get() or 0),
            "subtitle_pt": int(self.subtitle_font_size.get() or 0),
            "body_pt": int(self.body_font_size.get() or 0),
            "caption_pt": int(self.caption_font_size.get() or 0),
            "alignment": self.text_alignment.get(),
            "line_spacing": float(self.line_spacing.get() or 1.0),
            "pdf_output": self.output_file.get() or "(non defini)",
        }

        # Boite de dialogue : choisir ou enregistrer le HTML
        default_name = f"specs_imprimeur_{ctx['project']}.html"
        target = filedialog.asksaveasfilename(
            title="Exporter les specs imprimeur",
            defaultextension=".html",
            initialfile=default_name,
            filetypes=[("Page HTML", "*.html"), ("Tous fichiers", "*.*")],
        )
        if not target:
            return

        html = self._render_print_specs_html(ctx)
        try:
            Path(target).write_text(html, encoding="utf-8")
        except Exception as e:
            from tkinter import messagebox
            messagebox.showerror("Erreur", f"Impossible d'ecrire le HTML :\n{e}")
            return

        # Ouvre dans le navigateur
        try:
            if sys.platform == "win32":
                os.startfile(target)
            elif sys.platform == "darwin":
                subprocess.run(["open", target])
            else:
                subprocess.run(["xdg-open", target])
        except Exception:
            pass

        if hasattr(self, "toasts"):
            self.toasts.success(
                f"Specs imprimeur exportees : {Path(target).name}",
                duration=4000,
            )

    def _render_print_specs_html(self, ctx: dict) -> str:
        """Genere le HTML statique avec un design propre, imprimable."""
        return f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<title>Specs imprimeur — {ctx['project']}</title>
<style>
  :root {{
    --primary: {ctx['theme_primary']};
    --accent:  {ctx['theme_accent']};
    --bg:      #f8fafc;
    --card:    #ffffff;
    --text:    #0f172a;
    --muted:   #64748b;
    --border:  #e2e8f0;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
    background: var(--bg); color: var(--text);
    line-height: 1.5;
  }}
  .wrap {{ max-width: 900px; margin: 40px auto; padding: 0 24px; }}
  header {{
    background: var(--primary); color: #fff;
    padding: 32px 24px; border-radius: 12px;
    margin-bottom: 24px;
  }}
  header h1 {{ margin: 0 0 4px; font-size: 28px; }}
  header p  {{ margin: 0; opacity: 0.9; font-size: 14px; }}
  .grid {{
    display: grid; grid-template-columns: 1fr 1fr; gap: 16px;
  }}
  .card {{
    background: var(--card); border: 1px solid var(--border);
    border-radius: 10px; padding: 20px;
  }}
  .card.full {{ grid-column: 1 / -1; }}
  .card h2 {{
    margin: 0 0 12px; font-size: 15px; color: var(--primary);
    text-transform: uppercase; letter-spacing: 0.5px;
    border-bottom: 1px solid var(--border); padding-bottom: 6px;
  }}
  dl {{ display: grid; grid-template-columns: 180px 1fr; gap: 6px 16px; margin: 0; }}
  dt {{ color: var(--muted); font-size: 13px; }}
  dd {{ margin: 0; font-size: 14px; font-weight: 500; }}
  .pill {{
    display: inline-block; padding: 2px 10px; border-radius: 999px;
    font-size: 12px; font-weight: 600;
    background: var(--accent); color: #fff;
  }}
  footer {{
    margin-top: 24px; padding: 16px; color: var(--muted);
    font-size: 12px; text-align: center;
  }}
  @media print {{
    body {{ background: #fff; }}
    .card {{ box-shadow: none; }}
  }}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <h1>Specs imprimeur — {ctx['project']}</h1>
    <p>Genere le {ctx['date']} par AutoBook · <span class="pill">a transmettre tel quel</span></p>
  </header>

  <div class="grid">

    <div class="card">
      <h2>Format final</h2>
      <dl>
        <dt>Format papier</dt><dd>{ctx['format_label']}</dd>
        <dt>Dimensions</dt><dd>{ctx['w_cm']} x {ctx['h_cm']} cm</dd>
        <dt>Orientation</dt><dd>{ctx['orientation']}</dd>
        <dt>Photos / page</dt><dd>{ctx['photos_per_page']}</dd>
        <dt>Page de couverture</dt><dd>{ctx['include_cover']}</dd>
      </dl>
    </div>

    <div class="card">
      <h2>Marges & repères pro</h2>
      <dl>
        <dt>Marge interieure</dt><dd>{ctx['page_margin']} mm</dd>
        <dt>Espacement photos</dt><dd>{ctx['photo_spacing']} mm</dd>
        <dt>Fond perdu (bleed)</dt><dd>{ctx['bleed']}</dd>
        <dt>Reperes de coupe</dt><dd>{ctx['crop_marks']}</dd>
        <dt>Reperes de marge</dt><dd>{ctx['print_margins']}</dd>
        <dt>Mode livre (reliure)</dt><dd>{ctx['book_mode']}</dd>
      </dl>
    </div>

    <div class="card">
      <h2>Qualite et couleur</h2>
      <dl>
        <dt>Qualite PDF</dt><dd>{ctx['pdf_quality']}</dd>
        <dt>Theme couleurs</dt><dd>{ctx['theme_name']}</dd>
        <dt>Couleur primaire</dt><dd>{ctx['theme_primary']}</dd>
        <dt>Couleur accent</dt><dd>{ctx['theme_accent']}</dd>
        <dt>Filigrane</dt><dd>{ctx['watermark']}</dd>
        <dt>Profil couleur conseille</dt><dd>CMYK Fogra 39 / sRGB IEC 61966-2.1</dd>
        <dt>Resolution conseillee</dt><dd>300 dpi</dd>
        <dt>Support conseille</dt><dd>Papier couche 150-170 g/m² (interieur), 250-300 g/m² (couverture)</dd>
      </dl>
    </div>

    <div class="card">
      <h2>Typographie</h2>
      <dl>
        <dt>Titre</dt><dd>{ctx['title_pt']} pt</dd>
        <dt>Sous-titre</dt><dd>{ctx['subtitle_pt']} pt</dd>
        <dt>Corps</dt><dd>{ctx['body_pt']} pt</dd>
        <dt>Legende</dt><dd>{ctx['caption_pt']} pt</dd>
        <dt>Alignement</dt><dd>{ctx['alignment']}</dd>
        <dt>Interligne</dt><dd>{ctx['line_spacing']:.1f}</dd>
      </dl>
    </div>

    <div class="card full">
      <h2>Fichier source</h2>
      <dl>
        <dt>PDF a imprimer</dt><dd>{ctx['pdf_output']}</dd>
        <dt>Conseils generaux</dt><dd>
          Verifier que les polices sont incorporees au PDF avant envoi.
          Si fond perdu actif : preserver 3 mm de debord lors du massicotage.
          Pour reliure dos carre colle : ajouter 5 mm de marge interieure cote dos.
        </dd>
      </dl>
    </div>

  </div>

  <footer>
    Fiche generee automatiquement — AutoBook v1.0
  </footer>
</div>
</body>
</html>"""

    def save_config(self):
        """Sauvegarde la configuration actuelle."""
        try:
            # === Paramètres de base ===
            self.settings.input_folder = Path(self.input_folder.get()) if self.input_folder.get() else None
            self.settings.output_file = Path(self.output_file.get())
            self.settings.landscape_mode = self.landscape_mode.get()
            self.settings.include_cover = self.include_cover.get()
            self.settings.skip_missing_photos = self.skip_missing_photos.get()
            self.settings.photos_per_page = int(self.photos_per_page.get())
            self.settings.theme_name = self.theme_name.get()
            self.settings.page_format = self.page_format.get()
            self.settings.cover_image = Path(self.cover_image.get()) if self.cover_image.get() else None

            # === Mise en page ===
            self.settings.page_margin = int(self.page_margin.get())
            self.settings.photo_spacing = int(self.photo_spacing.get())
            self.settings.line_spacing = self.line_spacing.get()
            self.settings.text_alignment = self.text_alignment.get()
            self.settings.smart_mosaic = self.smart_mosaic.get()
            self.settings.full_page_photos = self.full_page_photos.get()

            # === Typographie ===
            self.settings.title_font_size = self.title_font_size.get()
            self.settings.subtitle_font_size = self.subtitle_font_size.get()
            self.settings.body_font_size = self.body_font_size.get()
            self.settings.caption_font_size = self.caption_font_size.get()
            self.settings.date_font_size = self.date_font_size.get()
            self.settings.location_font_size = self.location_font_size.get()
            self.settings.comment_font_size = self.comment_font_size.get()
            self.settings.paragraph_spacing = self.paragraph_spacing.get()

            # === Impression ===
            self.settings.print_margins = self.print_margins.get()
            self.settings.crop_marks = self.crop_marks.get()
            self.settings.bleed_marks = self.bleed_marks.get()
            self.settings.book_mode = self.book_mode.get()
            self.settings.auto_sort = self.auto_sort.get()

            # === Alignement ===
            self.settings.horizontal_alignment = self.horizontal_alignment.get()
            self.settings.vertical_alignment = self.vertical_alignment.get()
            self.settings.edge_alignment = self.edge_alignment.get()
            self.settings.text_columns = int(self.text_columns.get())
            self.settings.center_images = self.center_images.get()

            # === Contenu et organisation ===
            self.settings.group_by = self.group_by.get()
            self.settings.use_folder_names = self.use_folder_names.get()
            self.settings.include_toc = self.include_toc.get()
            self.settings.date_format = self.date_format.get()
            self.settings.enable_comments = self.enable_comments.get()

            # === Style des photos ===
            self.settings.photo_border_width = self.photo_border_width.get()
            self.settings.photo_border_color = self.photo_border_color.get()
            self.settings.photo_border_radius = self.photo_border_radius.get()
            self.settings.photo_shadow = self.photo_shadow.get()

            # === Filigrane ===
            self.settings.watermark_text = self.watermark_text.get()
            self.settings.watermark_opacity = self.watermark_opacity.get()
            self.settings.watermark_font_size = int(self.watermark_font_size.get())
            # B-10 audit : options avancees desormais persistees
            self.settings.watermark_position = self.watermark_position.get()
            self.settings.watermark_rotation = int(self.watermark_rotation.get())
            self.settings.watermark_color = self.watermark_color.get()
            self.settings.watermark_bold = self.watermark_bold.get()
            self.settings.watermark_italic = self.watermark_italic.get()

            # === Alignement couverture (B-10 audit) ===
            self.settings.cover_h_align = self.cover_h_align.get()
            self.settings.cover_v_align = self.cover_v_align.get()

            # === Options 2026.8 + performance (B-10 audit) ===
            self.settings.title_color = self.title_color.get()
            self.settings.body_color = self.body_color.get()
            self.settings.title_italic = self.title_italic.get()
            self.settings.title_underline = self.title_underline.get()
            self.settings.photo_opacity = float(self.photo_opacity.get())
            self.settings.photo_rotation = int(self.photo_rotation.get())
            self.settings.photo_filter = self.photo_filter.get()
            self.settings.show_page_numbers = self.show_page_numbers.get()
            self.settings.header_text = self.header_text.get()
            self.settings.footer_text = self.footer_text.get()
            self.settings.decorative_border = self.decorative_border.get()
            self.settings.max_workers = int(self.max_workers.get())

            # === Qualité et performance ===
            self.settings.pdf_quality = self.pdf_quality.get()
            self.settings.use_cache = self.use_cache.get()
            self.settings.cache_quality = int(self.cache_quality.get())

            # === Génération automatique des titres ===
            self.settings.auto_titles_enabled = self.auto_titles_enabled.get()
            self.settings.auto_titles_template = self.auto_titles_template.get()
            self.settings.auto_titles_fallback = self.auto_titles_fallback.get()
            self.settings.auto_titles_clean_indices = self.auto_titles_clean_indices.get()
            self.settings.auto_titles_normalize_dates = self.auto_titles_normalize_dates.get()
            self.settings.auto_titles_capitalize = self.auto_titles_capitalize.get()

            self.settings.save_to_file()
            self.log("Configuration sauvegardée")
            messagebox.showinfo("Succès", "Configuration sauvegardée!")
        except Exception as e:
            self.log(f"Erreur sauvegarde: {e}")
            messagebox.showerror("Erreur", f"Erreur lors de la sauvegarde:\n{e}")

    def on_page_format_changed(self, *args):
        """Met à jour les limites selon le format."""
        page_format = self.page_format.get()
        landscape_mode = self.landscape_mode.get()

        min_margin, max_margin, default_margin = Settings.get_margin_limits(page_format, landscape_mode)
        min_spacing, max_spacing, default_spacing = Settings.get_spacing_limits(page_format, landscape_mode)

        self.margin_slider.configure(from_=min_margin, to=max_margin)
        self.spacing_slider.configure(from_=min_spacing, to=max_spacing)

    def apply_template(self, template_name):
        """Applique un template prédéfini."""
        if not template_name or template_name == "Personnalisé":
            self.template_desc.configure(text="Configuration personnalisée")
            return

        template = get_template(template_name)

        self.template_desc.configure(text=template.get("description", ""))

        self.theme_name.set(template.get("theme_name", "Classique"))
        self.landscape_mode.set(template.get("landscape_mode", True))
        self.page_format.set(template.get("page_format", "A4"))
        self.photos_per_page.set(template.get("photos_per_page", 2))
        self.page_margin.set(template.get("page_margin", 20))
        self.photo_spacing.set(template.get("photo_spacing", 8))
        self.line_spacing.set(template.get("line_spacing", 1.2))
        self.text_alignment.set(template.get("text_alignment", "left"))
        self.print_margins.set(template.get("print_margins", False))
        self.crop_marks.set(template.get("crop_marks", False))
        self.book_mode.set(template.get("book_mode", False))
        self.auto_sort.set(template.get("auto_sort", "date"))
        self.horizontal_alignment.set(template.get("horizontal_alignment", "center"))
        self.vertical_alignment.set(template.get("vertical_alignment", "center"))
        self.edge_alignment.set(template.get("edge_alignment", "none"))

        self.log(f"Template '{template_name}' appliqué")

    def log(self, message):
        """Affiche un message de statut."""
        self.status_text.set(message)
        self.update_idletasks()

    def preview_album(self):
        """Génère un aperçu du PDF."""
        if self._busy:
            return
        if not self._validate_inputs():
            return

        self._set_busy(True)
        self.log("Génération de l'aperçu...")
        self.progress_bar.start()
        if hasattr(self, "progress_label"):
            self.progress_label.configure(text="Apercu...")

        # B-05 (Lot B audit) : les lectures de variables Tk (chemins +
        # construction du generateur) se font ici, sur le main thread.
        input_path = Path(self.input_folder.get())
        preview_path = Path(self.output_file.get()).parent / "preview_temp.pdf"
        pdf = self._create_pdf_generator(str(preview_path))

        threading.Thread(
            target=self._preview_thread,
            args=(pdf, input_path, preview_path),
            daemon=True,
        ).start()

    def _preview_thread(self, pdf, input_path, preview_path):
        """Thread pour la génération d'aperçu (objets prepares sur le main thread)."""
        try:
            trip_file = input_path / "trip.json"

            with open(trip_file, 'r', encoding='utf-8') as f:
                trip_data = json.load(f)

            trip = Trip.from_json(trip_data, input_folder=input_path)

            # Limiter à 2 étapes pour l'aperçu
            original_steps = trip.steps
            trip.steps = trip.steps[:2]

            pdf.generate_pdf(trip)

            trip.steps = original_steps

            self.after(0, lambda: self._on_preview_success(str(preview_path)))

        except GenerationCancelled:
            self.after(0, self._on_cancelled)
        except Exception as e:
            error_msg = str(e)
            self.after(0, lambda msg=error_msg: self._on_error(msg))
        finally:
            self.after(0, self.progress_bar.stop)

    def _on_preview_success(self, path):
        self.log("Aperçu généré!")
        self.progress_bar.stop()
        self._set_progress(0, "Pret")
        self._set_busy(False)

        if sys.platform == "win32":
            os.startfile(path)
        elif sys.platform == "darwin":
            subprocess.run(["open", path])
        else:
            subprocess.run(["xdg-open", path])

    def generate_album(self):
        """Génère le PDF complet."""
        if self._busy:
            return
        if not self._validate_inputs():
            return

        self._set_busy(True)
        self.log("Génération du PDF...")
        self.progress_bar.start()
        if hasattr(self, "progress_label"):
            self.progress_label.configure(text="Generation...")

        # B-05 (Lot B audit) : lectures Tk + construction du generateur sur
        # le main thread ; le worker ne recoit que des objets ordinaires.
        input_path = Path(self.input_folder.get())
        pdf = self._create_pdf_generator(self.output_file.get())

        threading.Thread(
            target=self._generate_thread,
            args=(pdf, input_path),
            daemon=True,
        ).start()

    def _generate_thread(self, pdf, input_path):
        """Thread pour la génération complète (objets prepares sur le main thread)."""
        try:
            trip_file = input_path / "trip.json"

            with open(trip_file, 'r', encoding='utf-8') as f:
                trip_data = json.load(f)

            trip = Trip.from_json(trip_data, input_folder=input_path)

            pdf.generate_pdf(trip)

            self.after(0, self._on_success)

        except GenerationCancelled:
            self.after(0, self._on_cancelled)
        except Exception as e:
            error_msg = str(e)
            self.after(0, lambda msg=error_msg: self._on_error(msg))
        finally:
            self.after(0, self.progress_bar.stop)

    def _create_pdf_generator(self, output_path):
        """Crée une instance PDFGenerator avec les paramètres actuels.

        Lot E : tous les parametres exposes par l'IHM sont desormais
        transmis a PDFGenerator. Certains ont un effet visible immediat
        (font sizes, bleed_marks, watermark, fonts), d'autres sont
        actuellement exposes comme attributs sans effet de rendu (cf.
        commentaires dans PDFGenerator.__init__) en attendant une
        integration ulterieure dans le moteur de rendu.
        """
        def _g(var, default=None):
            try:
                return var.get()
            except Exception:
                return default

        return PDFGenerator(
            output=output_path,
            # === Paramètres de base ===
            landscape_mode=self.landscape_mode.get(),
            photos_per_page=int(self.photos_per_page.get()),
            include_cover=self.include_cover.get(),
            skip_missing_photos=self.skip_missing_photos.get(),
            input_folder=self.input_folder.get(),
            theme_name=self.theme_name.get(),
            page_format=self.page_format.get(),
            cover_image=self.cover_image.get() if self.cover_image.get() else None,
            # === Mise en page ===
            page_margin=self.page_margin.get(),
            photo_spacing=self.photo_spacing.get(),
            line_spacing=self.line_spacing.get(),
            text_alignment=self.text_alignment.get(),
            smart_mosaic=self.smart_mosaic.get(),
            full_page_photos=_g(getattr(self, "full_page_photos", None), False),
            # === Impression ===
            print_margins=self.print_margins.get(),
            crop_marks=self.crop_marks.get(),
            bleed_marks=_g(getattr(self, "bleed_marks", None), False),
            book_mode=self.book_mode.get(),
            auto_sort=self.auto_sort.get(),
            # === Alignement ===
            center_images=self.center_images.get(),
            horizontal_alignment=self.horizontal_alignment.get(),
            vertical_alignment=self.vertical_alignment.get(),
            edge_alignment=self.edge_alignment.get(),
            text_columns=int(self.text_columns.get()),
            show_center_lines=self.show_center_lines.get(),
            # === Performance ===
            max_workers=int(self.max_workers.get()),
            # === Titres automatiques ===
            auto_titles_enabled=self.auto_titles_enabled.get(),
            auto_titles_template=self.auto_titles_template.get(),
            auto_titles_fallback=self.auto_titles_fallback.get(),
            auto_titles_clean_indices=self.auto_titles_clean_indices.get(),
            auto_titles_normalize_dates=self.auto_titles_normalize_dates.get(),
            auto_titles_capitalize=self.auto_titles_capitalize.get(),
            # === Lot E : typographie supplementaire ===
            title_font_size=int(_g(getattr(self, "title_font_size", None)) or 0) or None,
            subtitle_font_size=int(_g(getattr(self, "subtitle_font_size", None)) or 0) or None,
            body_font_size=int(_g(getattr(self, "body_font_size", None)) or 0) or None,
            caption_font_size=int(_g(getattr(self, "caption_font_size", None)) or 0) or None,
            date_font_size=int(_g(getattr(self, "date_font_size", None)) or 12),
            location_font_size=int(_g(getattr(self, "location_font_size", None)) or 14),
            comment_font_size=int(_g(getattr(self, "comment_font_size", None)) or 10),
            paragraph_spacing=int(_g(getattr(self, "paragraph_spacing", None)) or 10),
            # === Lot E : filigrane base ===
            watermark_text=str(_g(getattr(self, "watermark_text", None)) or ""),
            watermark_opacity=float(_g(getattr(self, "watermark_opacity", None)) or 0.3),
            watermark_font_size=int(_g(getattr(self, "watermark_font_size", None)) or 36),
            # === Refonte 2026.7 : filigrane avance ===
            watermark_position=str(_g(getattr(self, "watermark_position", None)) or "center"),
            watermark_rotation=int(_g(getattr(self, "watermark_rotation", None)) or 0),
            watermark_color=str(_g(getattr(self, "watermark_color", None)) or "#000000"),
            watermark_bold=bool(_g(getattr(self, "watermark_bold", None), False)),
            watermark_italic=bool(_g(getattr(self, "watermark_italic", None), True)),
            # === Refonte 2026.7 : style photos (effectif) ===
            photo_border_width=float(_g(getattr(self, "photo_border_width", None)) or 0.0),
            photo_border_color=str(_g(getattr(self, "photo_border_color", None)) or "#000000"),
            photo_border_radius=float(_g(getattr(self, "photo_border_radius", None)) or 0.0),
            photo_shadow=bool(_g(getattr(self, "photo_shadow", None), False)),
            # === Lot E : contenu et organisation ===
            enable_comments=bool(_g(getattr(self, "enable_comments", None), False)),
            use_folder_names=bool(_g(getattr(self, "use_folder_names", None), False)),
            include_toc=bool(_g(getattr(self, "include_toc", None), False)),
            date_format=str(_g(getattr(self, "date_format", None)) or "%d/%m/%Y"),
            group_by=str(_g(getattr(self, "group_by", None)) or "step"),
            # === Lot E : qualite / cache (expose only) ===
            pdf_quality=str(_g(getattr(self, "pdf_quality", None)) or "high"),
            use_cache=bool(_g(getattr(self, "use_cache", None), True)),
            cache_quality=int(_g(getattr(self, "cache_quality", None)) or 85),
            # === Lot A audit : extras page + alignement couverture (B-01) ===
            show_page_numbers=bool(_g(getattr(self, "show_page_numbers", None), False)),
            header_text=str(_g(getattr(self, "header_text", None)) or ""),
            footer_text=str(_g(getattr(self, "footer_text", None)) or ""),
            cover_h_align=str(_g(getattr(self, "cover_h_align", None)) or "center"),
            cover_v_align=str(_g(getattr(self, "cover_v_align", None)) or "center"),
            # === Lot A audit : annulation cooperative (B-04) ===
            cancel_event=self._cancel_event,
        )

    def _on_success(self):
        self.log("PDF généré avec succès!")
        self.progress_bar.stop()
        self._set_progress(1, "100 %")
        self._set_busy(False)

        messagebox.showinfo(
            "Succès",
            f"Album généré avec succès!\n\n{self.output_file.get()}"
        )

        # Reset visuel a 0 % apres 2 s (Lot F : evite la barre figee a 100 %)
        self.after(2000, lambda: self._set_progress(0, "Pret"))

    def _on_error(self, error):
        self.log(f"Erreur: {error}")
        self.progress_bar.stop()
        self._set_progress(0, "Erreur")
        self._set_busy(False)

        messagebox.showerror("Erreur", f"Une erreur est survenue:\n\n{error}")

    def _on_cancelled(self):
        """Fin de traitement suite a une annulation volontaire (B-04, Lot A)."""
        self.log("Generation annulee.")
        self.progress_bar.stop()
        self._set_progress(0, "Annule")
        self._set_busy(False)
        if hasattr(self, "toasts"):
            self.toasts.warning("Generation annulee.", duration=3000)

    def _validate_inputs(self):
        """Valide les entrées."""
        if not self.input_folder.get():
            messagebox.showwarning("Attention", "Veuillez sélectionner un dossier source.")
            return False

        input_path = Path(self.input_folder.get())
        if not (input_path / "trip.json").exists():
            messagebox.showwarning("Attention", "Le fichier trip.json est introuvable dans le dossier sélectionné.")
            return False

        if not self.output_file.get():
            messagebox.showwarning("Attention", "Veuillez spécifier un fichier de sortie.")
            return False

        return True

    # ==================== Bibliotheque multi-projets ====================

    # Liste exhaustive des variables a snapshotter dans un projet.
    # Chaque entree : (var_attr, settings_attr, type)
    _PROJECT_VARS = [
        # Source / sortie
        ("input_folder", "input_folder", "path"),
        ("output_file", "output_file", "path"),
        ("cover_image", "cover_image", "path"),
        # Mise en page
        ("landscape_mode", "landscape_mode", "bool"),
        ("include_cover", "include_cover", "bool"),
        ("skip_missing_photos", "skip_missing_photos", "bool"),
        ("photos_per_page", "photos_per_page", "int"),
        ("theme_name", "theme_name", "str"),
        ("page_format", "page_format", "str"),
        ("page_margin", "page_margin", "int"),
        ("photo_spacing", "photo_spacing", "int"),
        ("line_spacing", "line_spacing", "float"),
        ("text_alignment", "text_alignment", "str"),
        ("smart_mosaic", "smart_mosaic", "bool"),
        ("full_page_photos", "full_page_photos", "bool"),
        # Typographie
        ("title_font_size", "title_font_size", "int"),
        ("subtitle_font_size", "subtitle_font_size", "int"),
        ("body_font_size", "body_font_size", "int"),
        ("caption_font_size", "caption_font_size", "int"),
        ("date_font_size", "date_font_size", "int"),
        ("location_font_size", "location_font_size", "int"),
        ("comment_font_size", "comment_font_size", "int"),
        ("paragraph_spacing", "paragraph_spacing", "int"),
        # Impression
        ("print_margins", "print_margins", "bool"),
        ("crop_marks", "crop_marks", "bool"),
        ("bleed_marks", "bleed_marks", "bool"),
        ("book_mode", "book_mode", "bool"),
        ("auto_sort", "auto_sort", "str"),
        # Organisation
        ("group_by", "group_by", "str"),
        ("use_folder_names", "use_folder_names", "bool"),
        ("include_toc", "include_toc", "bool"),
        ("date_format", "date_format", "str"),
        ("enable_comments", "enable_comments", "bool"),
        # Alignement
        ("center_images", "center_images", "bool"),
        ("horizontal_alignment", "horizontal_alignment", "str"),
        ("vertical_alignment", "vertical_alignment", "str"),
        ("edge_alignment", "edge_alignment", "str"),
        ("text_columns", "text_columns", "str"),
        # Style photos
        ("photo_border_width", "photo_border_width", "float"),
        ("photo_border_color", "photo_border_color", "str"),
        ("photo_border_radius", "photo_border_radius", "float"),
        ("photo_shadow", "photo_shadow", "bool"),
        # Filigrane
        ("watermark_text", "watermark_text", "str"),
        ("watermark_opacity", "watermark_opacity", "float"),
        ("watermark_font_size", "watermark_font_size", "int"),
        # B-10 audit : filigrane avance + couverture + options 2026.8
        ("watermark_position", "watermark_position", "str"),
        ("watermark_rotation", "watermark_rotation", "int"),
        ("watermark_color", "watermark_color", "str"),
        ("watermark_bold", "watermark_bold", "bool"),
        ("watermark_italic", "watermark_italic", "bool"),
        ("cover_h_align", "cover_h_align", "str"),
        ("cover_v_align", "cover_v_align", "str"),
        ("title_color", "title_color", "str"),
        ("body_color", "body_color", "str"),
        ("title_italic", "title_italic", "bool"),
        ("title_underline", "title_underline", "bool"),
        ("photo_opacity", "photo_opacity", "float"),
        ("photo_rotation", "photo_rotation", "int"),
        ("photo_filter", "photo_filter", "str"),
        ("show_page_numbers", "show_page_numbers", "bool"),
        ("header_text", "header_text", "str"),
        ("footer_text", "footer_text", "str"),
        ("decorative_border", "decorative_border", "bool"),
        # Qualite
        ("pdf_quality", "pdf_quality", "str"),
        ("use_cache", "use_cache", "bool"),
        ("cache_quality", "cache_quality", "int"),
        ("max_workers", "max_workers", "int"),
        # Titres auto
        ("auto_titles_enabled", "auto_titles_enabled", "bool"),
        ("auto_titles_template", "auto_titles_template", "str"),
        ("auto_titles_fallback", "auto_titles_fallback", "str"),
        ("auto_titles_clean_indices", "auto_titles_clean_indices", "bool"),
        ("auto_titles_normalize_dates", "auto_titles_normalize_dates", "bool"),
        ("auto_titles_capitalize", "auto_titles_capitalize", "bool"),
    ]

    def _snapshot_settings_dict(self):
        """Capture toutes les variables de l'IHM sous forme de dict serialisable."""
        snap = {}
        for var_attr, _, kind in self._PROJECT_VARS:
            var = getattr(self, var_attr, None)
            if var is None:
                continue
            try:
                val = var.get()
                if kind == "path":
                    snap[var_attr] = str(val) if val else ""
                elif kind == "int":
                    snap[var_attr] = int(val)
                elif kind == "float":
                    snap[var_attr] = float(val)
                elif kind == "bool":
                    snap[var_attr] = bool(val)
                else:
                    snap[var_attr] = str(val)
            except Exception:
                logging.exception("Cannot snapshot %s", var_attr)
        snap["template_var"] = self.template_var.get() if hasattr(self, "template_var") else ""
        return snap

    def _restore_settings_dict(self, snap):
        """Applique un dict serialise dans toutes les variables de l'IHM."""
        if not snap:
            return
        for var_attr, _, kind in self._PROJECT_VARS:
            var = getattr(self, var_attr, None)
            if var is None or var_attr not in snap:
                continue
            try:
                val = snap[var_attr]
                if kind == "int":
                    var.set(int(val))
                elif kind == "float":
                    var.set(float(val))
                elif kind == "bool":
                    var.set(bool(val))
                else:
                    var.set(val if val is not None else "")
            except Exception:
                logging.exception("Cannot restore %s", var_attr)
        # Template label
        try:
            tv = snap.get("template_var", "")
            if tv and hasattr(self, "template_var"):
                self.template_var.set(tv)
        except Exception:
            pass

    def _make_new_project(self):
        """Cree un nouveau projet vierge demarre via dialog source."""
        folder = filedialog.askdirectory(
            title="Selectionnez le dossier Polarsteps du nouveau projet"
        )
        if not folder:
            return None
        src_path = Path(folder)
        # Suggere un nom et un chemin de sortie
        name = src_path.name or "Nouveau projet"
        suggested_output = str(src_path / f"{name}.pdf")
        snap = self._snapshot_settings_dict()
        snap["input_folder"] = folder
        snap["output_file"] = suggested_output
        project = BookProject(
            name=name,
            source_dir=folder,
            output_path=suggested_output,
            template=self.template_var.get() if hasattr(self, "template_var") else "Voyage",
            settings=snap,
        )
        # Feedback utilisateur immediat (Lot B)
        if hasattr(self, "toasts"):
            self.toasts.success(
                f"Projet '{name}' cree depuis {src_path.name}",
                duration=3000,
            )
        return project

    def _capture_current_as_project(self):
        """Snapshot les settings actuels comme nouveau projet (ou met a jour le courant)."""
        current = self.library.current() if hasattr(self, "library") else None
        snap = self._snapshot_settings_dict()
        if current is not None:
            current.source_dir = self.input_folder.get()
            current.output_path = self.output_file.get()
            current.settings = snap
            current.template = self.template_var.get() if hasattr(self, "template_var") else current.template
            current.touch()
            return current
        # Pas de projet courant : on en cree un
        src = self.input_folder.get() or ""
        name = Path(src).name if src else "Sans titre"
        return BookProject(
            name=name or "Sans titre",
            source_dir=src,
            output_path=self.output_file.get() or "",
            template=self.template_var.get() if hasattr(self, "template_var") else "Voyage",
            settings=snap,
        )

    def _apply_project(self, project):
        """Charge un projet : remet ses settings dans les variables de l'IHM."""
        if project is None:
            return
        try:
            self._restore_settings_dict(project.settings or {})
            # Source/sortie ont priorite (si manquantes du settings dict)
            if project.source_dir:
                self.input_folder.set(project.source_dir)
            if project.output_path:
                self.output_file.set(project.output_path)
            self.log(f"Projet '{project.name}' charge")
            # Refonte 2026.2 : affiche le nom du projet courant dans le header
            self._refresh_header_project_label()
        except Exception as exc:
            logging.exception("Failed to apply project")
            self.log(f"Erreur de chargement projet: {exc}")

    def _generate_all_projects(self, projects):
        """Genere tous les projets prets en sequentiel (thread)."""
        if self._busy:
            return
        if not projects:
            messagebox.showinfo(
                "Aucun projet pret",
                "Aucun projet ne peut etre genere. Verifiez que chaque "
                "projet a une source valide et un fichier de sortie.",
            )
            return

        msg = (
            f"Vous etes sur le point de generer {len(projects)} album"
            f"{'s' if len(projects) > 1 else ''}.\n\n"
            "Cette operation peut prendre plusieurs minutes.\n"
            "Vous pourrez annuler entre les projets avec Echap ou le "
            "bouton Annuler.\n\n"
            "Continuer ?"
        )
        if not messagebox.askyesno("Generation en lot", msg):
            return

        self._set_busy(True)
        self.log(f"Generation de {len(projects)} albums...")
        try:
            self.progress_bar.stop()
            self._set_progress(0, f"0/{len(projects)}")
        except Exception:
            pass
        threading.Thread(
            target=self._generate_all_thread,
            args=(projects,),
            daemon=True,
        ).start()

    def _generate_all_thread(self, projects):
        """Worker thread : genere les projets sequentiellement avec annulation cooperative."""
        ok, ko, skipped = 0, 0, 0
        errors = []
        total = len(projects)
        for i, project in enumerate(projects, start=1):
            # Annulation cooperative : on coupe au debut de chaque iteration.
            if self._cancel_event.is_set():
                skipped = total - (i - 1)
                self.after(0, self.log,
                            f"Annulation : {skipped} projet(s) non traite(s).")
                break

            self.after(0, self._set_project_status, project.id, "running")
            self.after(0, self.log,
                        f"[{i}/{total}] Generation '{project.name}'...")
            try:
                # B-05 (Lot B audit) : restauration des settings ET
                # construction du PDFGenerator sur le main thread (les deux
                # lisent/ecrivent des variables Tk). Le worker ne manipule
                # ensuite que des objets Python ordinaires.
                def _prepare(p=project):
                    self._restore_settings_dict(p.settings or {})
                    return self._create_pdf_generator(p.output_path)

                pdf = self._call_on_main_thread(_prepare)

                # On force source/sortie depuis le projet
                input_path = Path(project.source_dir)
                trip_file = input_path / "trip.json"
                if not trip_file.exists():
                    raise FileNotFoundError(f"trip.json absent: {trip_file}")

                with open(trip_file, "r", encoding="utf-8") as f:
                    trip_data = json.load(f)
                trip = Trip.from_json(trip_data, input_folder=input_path)

                pdf.generate_pdf(trip)

                project.last_status = "done"
                project.last_error = ""
                ok += 1
                self.after(0, self._set_project_status, project.id, "done")
                self.after(0, self.log,
                            f"[{i}/{total}] OK : {project.output_path}")
            except GenerationCancelled:
                # B-04 (Lot A) : annulation pendant le projet courant.
                # Le projet repasse en "pending" (pas une erreur) et le
                # batch s'arrete la.
                project.last_status = "pending"
                project.last_error = ""
                skipped = total - i + 1
                self.after(0, self._set_project_status, project.id, "pending")
                self.after(0, self.log,
                            f"[{i}/{total}] Annule pendant '{project.name}'.")
                break
            except Exception as exc:
                err_msg = str(exc)
                project.last_status = "error"
                project.last_error = err_msg
                ko += 1
                errors.append(f"{project.name}: {err_msg}")
                self.after(0, self._set_project_status, project.id, "error")
                self.after(0, self.log,
                            f"[{i}/{total}] ERREUR : {err_msg}")

            # Mise a jour de la progression deterministe
            self.after(0, self._set_progress, i / total, f"{i}/{total}")

        # Persiste les statuts
        try:
            self.library.save()
        except Exception:
            logging.exception("Cannot save library after batch")

        cancelled = self._cancel_event.is_set()

        # Resume final
        def _show_summary():
            try:
                self.progress_bar.stop()
            except Exception:
                pass
            self._set_progress(0, "Pret")
            self._set_busy(False)
            try:
                self.library_panel.refresh()
            except Exception:
                logging.exception("Cannot refresh library panel")
            title = "Generation en lot - annulee" if cancelled else "Generation en lot"
            summary = (f"Generation {'annulee' if cancelled else 'terminee'}.\n\n"
                       f"Reussis : {ok}\n"
                       f"Echecs : {ko}")
            if cancelled and skipped:
                summary += f"\nIgnores : {skipped}"
            if errors:
                summary += "\n\nDetails des erreurs :\n" + "\n".join(errors[:5])
                if len(errors) > 5:
                    summary += f"\n... et {len(errors) - 5} autre(s)"
            if ko == 0 and not cancelled:
                messagebox.showinfo(title, summary)
            else:
                messagebox.showwarning(title, summary)

        self.after(0, _show_summary)

    def _call_on_main_thread(self, fn, timeout: float = 10.0):
        """Execute fn() sur le main thread Tk et retourne son resultat.

        B-05 (Lot B audit) : la lecture des variables Tk depuis un thread
        worker n'est pas garantie thread-safe. Toute operation qui lit ou
        ecrit des variables Tk (restauration de settings, construction de
        PDFGenerator qui lit ~60 variables) passe par ce helper quand elle
        est declenchee depuis un worker.

        Remonte TimeoutError si l'IHM ne repond pas, ou l'exception levee
        par fn() — le projet courant du batch est alors marque en erreur.
        """
        if threading.current_thread() is threading.main_thread():
            return fn()

        done = threading.Event()
        result_holder: list = []
        exc_holder: list[BaseException] = []

        def _run_and_signal():
            try:
                result_holder.append(fn())
            except BaseException as e:
                exc_holder.append(e)
            finally:
                done.set()

        self.after(0, _run_and_signal)
        if not done.wait(timeout=timeout):
            raise TimeoutError(
                f"Appel main-thread depassement de {timeout}s "
                "(IHM probablement bloquee)."
            )
        if exc_holder:
            raise exc_holder[0]
        return result_holder[0] if result_holder else None

    def _set_project_status(self, project_id, status):
        project = self.library.get(project_id)
        if project is None:
            return
        project.last_status = status
        try:
            self.library_panel.refresh()
        except Exception:
            pass

    # ==================== Refonte UX v2 (2026) ====================

    def _ui_mode_flag_path(self):
        return Path.home() / ".autobook" / "ui_mode.json"

    def _wizard_flag_path(self):
        return Path.home() / ".autobook" / "wizard_seen"

    def _load_ui_mode(self):
        try:
            p = self._ui_mode_flag_path()
            if p.exists():
                data = json.loads(p.read_text(encoding="utf-8"))
                return UIMode(data.get("mode", UIMode.BEGINNER.value))
        except Exception:
            pass
        return UIMode.BEGINNER

    def _persist_ui_mode(self, mode):
        try:
            p = self._ui_mode_flag_path()
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps({"mode": mode.value}), encoding="utf-8")
        except Exception:
            logging.exception("Cannot persist UI mode")

    def _on_mode_change(self, mode):
        # Plus de toast au changement de mode : c'est repetitif et l'icone
        # du ModeToggle (Debutant/Avance/Expert) suffit a indiquer le mode.
        # La description du mode reste accessible en survol du bouton.
        self._ui_mode = mode
        self._persist_ui_mode(mode)

    def _maybe_create_drop_zone(self):
        """No-op depuis la refonte 2026.2.

        Auparavant : bandeau 'glisser dossier' affiche sous le header apres
        le 1er album. Desormais la sidebar de gauche heberge un bouton
        '+ Nouveau projet' toujours visible, qui couvre le meme usage sans
        consommer 80 px verticaux dans la zone centrale.
        """
        return

    def _quick_create_project(self, folder):
        """Cree un projet rapide depuis un dossier (reutilise la config courante)."""
        src = Path(folder)
        name = src.name or "Nouveau projet"
        out = str(src / f"{name}.pdf")
        snap = self._snapshot_settings_dict()
        snap["input_folder"] = folder
        snap["output_file"] = out
        project = BookProject(
            name=name, source_dir=folder, output_path=out,
            template=self.template_var.get() if hasattr(self, "template_var") else "Voyage",
            settings=snap,
        )
        self.library.add(project)
        self.library.set_current(project.id)
        self.library.save()
        self.library_panel.refresh()
        if hasattr(self, "toasts"):
            self.toasts.success(
                f"Projet '{name}' cree avec la configuration courante",
                duration=3500,
            )

    def _wire_choice_group_sync(self):
        """Synchronise StringVar -> OptionCardGroup (sens descendant).

        Quand une variable est modifiee programmatiquement (template, wizard,
        load config, projet), la carte visuelle correspondante se met a jour.
        Le sens montant (clic carte -> StringVar) est gere par le on_change.
        """
        pairs = [
            ("page_format", "format_group"),
            ("auto_sort", "sort_group"),
            ("template_var", "template_group"),
        ]
        for var_name, group_name in pairs:
            var = getattr(self, var_name, None)
            group = getattr(self, group_name, None)
            if var is None or group is None:
                continue
            try:
                var.trace_add(
                    "write",
                    lambda *_, v=var, g=group: g.set(v.get()),
                )
            except Exception:
                logging.exception("Cannot wire %s -> %s", var_name, group_name)

    def _wire_preview_refresh(self):
        """Branche le rafraichissement du preview sur TOUTES les variables
        qui ont un impact visuel — sans ca on ne voit pas l'effet du slider.

        Liste exhaustive : tout ce qui change la mise en page, la typo,
        l'alignement, ou les couleurs doit redessiner le schema immediatement.
        """
        if not hasattr(self, "preview_pane"):
            return
        watched = [
            # Source & format
            "input_folder", "landscape_mode", "page_format", "photos_per_page",
            # Mise en page
            "page_margin", "photo_spacing",
            # Typographie
            "title_font_size", "subtitle_font_size",
            "body_font_size", "caption_font_size",
            "text_alignment", "line_spacing", "text_columns",
            "date_font_size", "location_font_size",
            "comment_font_size", "paragraph_spacing",
            # Style / theme / couverture
            "theme_name", "include_cover", "cover_image",
            # Filigrane — TOUTES les vars (Bug-3 corrige)
            "watermark_text", "watermark_opacity", "watermark_font_size",
            "watermark_position", "watermark_rotation",
            "watermark_color", "watermark_bold", "watermark_italic",
            # Photos (photo_filter/photo_style retires : vars inexistantes)
            "auto_sort",
            # Style photo
            "photo_border_width", "photo_border_color",
            "photo_border_radius", "photo_shadow",
            # Alignements internes (edge_alignment ajoute)
            "horizontal_alignment", "vertical_alignment", "edge_alignment",
            # Refonte 2026.10 : alignement DEDIE photo de couverture
            "cover_h_align", "cover_v_align",
            # Contenu / organisation
            "group_by", "date_format", "include_toc",
            "enable_comments", "use_folder_names",
            "smart_mosaic", "full_page_photos",
            # Impression / repères pro
            "print_margins", "crop_marks", "bleed_marks", "book_mode",
            # Titres automatiques (refonte 2026.7)
            "auto_titles_template", "auto_titles_fallback",
            "auto_titles_clean_indices", "auto_titles_normalize_dates",
            "auto_titles_capitalize",
            # Refonte 2026.8 : options enrichies
            "title_color", "body_color", "title_italic", "title_underline",
            "photo_opacity", "photo_rotation", "photo_filter",
            "show_page_numbers", "header_text", "footer_text",
            "decorative_border",
        ]
        seen = set()
        for attr in watched:
            if attr in seen:
                continue
            seen.add(attr)
            var = getattr(self, attr, None)
            if var is None:
                continue
            try:
                var.trace_add(
                    "write",
                    lambda *_: self.preview_pane.schedule_refresh(),
                )
            except Exception:
                pass

    def _render_preview_pdf(self, target_path):
        """Callback du PreviewPane : genere un PDF d'apercu (2 etapes max).

        Appele depuis le thread de rendu du PreviewPane. B-05 (Lot B audit) :
        les lectures de variables Tk sont deleguees au main thread via
        _call_on_main_thread.
        """
        try:
            def _prepare():
                return (Path(self.input_folder.get()),
                        self._create_pdf_generator(str(target_path)))

            input_path, pdf = self._call_on_main_thread(_prepare)
            trip_file = input_path / "trip.json"
            if not trip_file.exists():
                return None
            with open(trip_file, "r", encoding="utf-8") as f:
                trip_data = json.load(f)
            trip = Trip.from_json(trip_data, input_folder=input_path)
            trip.steps = trip.steps[:2]
            pdf.generate_pdf(trip)
            return target_path
        except Exception as exc:
            logging.warning("Preview render failed: %s", exc)
            return None

    def _estimate_album(self):
        """Renvoie un dict pour l'estimateur du PreviewPane."""
        try:
            input_path = Path(self.input_folder.get())
            trip_file = input_path / "trip.json"
            if not trip_file.exists():
                return {}
            with open(trip_file, "r", encoding="utf-8") as f:
                trip_data = json.load(f)
            trip = Trip.from_json(trip_data, input_folder=input_path)
            n_photos = sum(len(getattr(s, "photos", [])) for s in trip.steps)
            ppp = max(1, int(self.photos_per_page.get()))
            n_pages = max(1, n_photos // ppp + 4)  # +4 pour cover/intro/etc
            size_mb = round(n_pages * 0.6, 1)
            cost = round(n_pages * 0.30, 2)
            return {"pages": n_pages, "size_mb": size_mb, "cost_eur": cost}
        except Exception:
            return {}

    def _maybe_show_wizard(self):
        """Wizard d'onboarding au premier lancement (bibliotheque vide uniquement)."""
        flag = self._wizard_flag_path()
        if flag.exists():
            return
        # Ne pas masquer une bibliotheque existante derriere le wizard (Lot B)
        try:
            if len(self.library) > 0:
                self._mark_wizard_seen()
                return
        except Exception:
            pass
        try:
            WizardWindow(
                self,
                on_finish=self._apply_wizard_state,
                on_cancel=lambda: self._mark_wizard_seen(),
            )
        except Exception:
            logging.exception("Wizard launch failed")

    def _show_wizard_again(self):
        try:
            WizardWindow(
                self,
                on_finish=self._apply_wizard_state,
                on_cancel=lambda: None,
            )
        except Exception:
            logging.exception("Wizard re-launch failed")

    def _mark_wizard_seen(self):
        try:
            flag = self._wizard_flag_path()
            flag.parent.mkdir(parents=True, exist_ok=True)
            flag.write_text("1", encoding="utf-8")
        except Exception:
            pass

    def _preview_live_config(self) -> dict:
        """Snapshot rapide de la config UI pour le rendu schematique du preview.

        Le PreviewPane utilise ce dictionnaire pour dessiner une page qui
        reflete VRAIMENT les choix utilisateur :
          - dimensions du format choisi (cm) + orientation paysage / portrait,
          - couleur du theme (primary / secondary / accent / text),
          - nombre de photos par page (1..9),
          - marge interieure (mm) + espacement entre photos (mm),
          - alignement texte (left / center / right / justify) + taille titre/corps,
          - titre / etape inferes des donnees Polarsteps si dispo.
        """
        theme = {}
        try:
            from src.config.themes import get_theme
            theme = get_theme(self.theme_name.get()) or {}
        except Exception:
            pass

        accent = theme.get("primary_color", "#3B82F6")
        subtle = theme.get("secondary_color", "#EFF6FF")
        accent2 = theme.get("accent_color", "#C9A961")
        text_color = theme.get("text_color", "#0F172A")

        title = "TITRE DU VOYAGE"
        try:
            src = self.input_folder.get()
            if src:
                title = Path(src).name.upper() or title
        except Exception:
            pass

        def _get_int(var_name, default):
            try:
                return int(getattr(self, var_name).get())
            except Exception:
                return default

        def _get_str(var_name, default):
            try:
                return getattr(self, var_name).get() or default
            except Exception:
                return default

        ppp = _get_int("photos_per_page", 4)
        return {
            "page_format": self.page_format.get() or "A4",
            "landscape": bool(self.landscape_mode.get()),
            "photos_per_page": max(1, min(9, ppp)),
            "page_margin_mm": _get_int("page_margin", 10),
            "photo_spacing_mm": _get_int("photo_spacing", 5),
            "text_alignment": _get_str("text_alignment", "left"),
            "title_pt":    _get_int("title_font_size",    24),
            "subtitle_pt": _get_int("subtitle_font_size", 16),
            "body_pt":     _get_int("body_font_size",     12),
            "caption_pt":  _get_int("caption_font_size",  10),
            # Style photo (visible dans le schema preview)
            "photo_border_width":  float(
                getattr(self, "photo_border_width", None).get()
                if hasattr(self, "photo_border_width") else 0
            ),
            "photo_border_color": _get_str("photo_border_color", "#000000"),
            "photo_border_radius": float(
                getattr(self, "photo_border_radius", None).get()
                if hasattr(self, "photo_border_radius") else 0
            ),
            "photo_shadow": bool(
                getattr(self, "photo_shadow", None).get()
                if hasattr(self, "photo_shadow") else False
            ),
            # Watermark (toutes options visibles dans le schema preview)
            "watermark_text": _get_str("watermark_text", ""),
            "watermark_opacity": float(
                getattr(self, "watermark_opacity", None).get()
                if hasattr(self, "watermark_opacity") else 0.3
            ),
            "watermark_position": _get_str("watermark_position", "center"),
            "watermark_rotation": _get_int("watermark_rotation", 0),
            "watermark_color": _get_str("watermark_color", "#000000"),
            "watermark_bold": bool(
                getattr(self, "watermark_bold", None).get()
                if hasattr(self, "watermark_bold") else False
            ),
            "watermark_italic": bool(
                getattr(self, "watermark_italic", None).get()
                if hasattr(self, "watermark_italic") else True
            ),
            # Cases du contenu
            "include_cover": bool(
                getattr(self, "include_cover", None).get()
                if hasattr(self, "include_cover") else True
            ),
            "include_toc": bool(
                getattr(self, "include_toc", None).get()
                if hasattr(self, "include_toc") else False
            ),
            # Alignements internes (refonte 2026.7 : schema honore enfin)
            "horizontal_alignment": _get_str("horizontal_alignment", "center"),
            "vertical_alignment": _get_str("vertical_alignment", "center"),
            "edge_alignment": _get_str("edge_alignment", "none"),
            # Refonte 2026.10 : alignement DEDIE photo de couverture
            "cover_h_align": _get_str("cover_h_align", "center"),
            "cover_v_align": _get_str("cover_v_align", "center"),
            # Reperes pro (refonte 2026.7)
            "crop_marks": bool(
                getattr(self, "crop_marks", None).get()
                if hasattr(self, "crop_marks") else False
            ),
            "bleed_marks": bool(
                getattr(self, "bleed_marks", None).get()
                if hasattr(self, "bleed_marks") else False
            ),
            "print_margins": bool(
                getattr(self, "print_margins", None).get()
                if hasattr(self, "print_margins") else False
            ),
            "book_mode": bool(
                getattr(self, "book_mode", None).get()
                if hasattr(self, "book_mode") else False
            ),
            "page_number": 1,  # pour book_mode (page impaire = recto = marge G plus large)
            # Refonte 2026.8 : options enrichies
            "title_color": _get_str("title_color", "#0F172A"),
            "body_color": _get_str("body_color", "#0F172A"),
            "title_italic": bool(
                getattr(self, "title_italic", None).get()
                if hasattr(self, "title_italic") else False
            ),
            "title_underline": bool(
                getattr(self, "title_underline", None).get()
                if hasattr(self, "title_underline") else False
            ),
            "photo_opacity": float(
                getattr(self, "photo_opacity", None).get()
                if hasattr(self, "photo_opacity") else 1.0
            ),
            "photo_rotation": _get_int("photo_rotation", 0),
            "photo_filter": _get_str("photo_filter", "none"),
            "show_page_numbers": bool(
                getattr(self, "show_page_numbers", None).get()
                if hasattr(self, "show_page_numbers") else False
            ),
            "header_text": _get_str("header_text", ""),
            "footer_text": _get_str("footer_text", ""),
            "decorative_border": bool(
                getattr(self, "decorative_border", None).get()
                if hasattr(self, "decorative_border") else False
            ),
            "theme_color": accent,
            "theme_subtle": subtle,
            "theme_accent2": accent2,
            "theme_text": text_color,
            "title": title,
            "step_label": "ETAPE 02",
        }

    def _apply_wizard_state(self, state):
        """Applique les choix du wizard."""
        self._mark_wizard_seen()
        if state.get("source_dir"):
            self.input_folder.set(state["source_dir"])
        if state.get("output_path"):
            self.output_file.set(state["output_path"])
        if state.get("format"):
            self.page_format.set(state["format"])
        if state.get("template"):
            try:
                self.apply_template(state["template"])
            except Exception:
                pass
        # Pas de toast a la cloture du wizard : la fermeture de la fenetre
        # est deja un signal suffisant, et l'apercu temps reel va se mettre
        # a jour seul juste apres.
        if hasattr(self, "preview_pane"):
            self.preview_pane.schedule_refresh()


def main():
    app = AlbumMakerGUI()
    app.mainloop()


if __name__ == "__main__":
    main()
