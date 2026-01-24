#!/usr/bin/env python3
"""Interface graphique moderne pour Album Maker avec CustomTkinter."""

import customtkinter as ctk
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
from src.core.pdf_generator import PDFGenerator
from src.config.settings import Settings
from src.config.themes import get_theme_names, get_template_names, get_template, get_theme, ALBUM_TEMPLATES, COLOR_THEMES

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
    """Infobulle moderne."""

    def __init__(self, widget, text):
        self.widget = widget
        self.text = text
        self.tooltip_window = None
        self.widget.bind("<Enter>", self.show)
        self.widget.bind("<Leave>", self.hide)

    def show(self, event=None):
        if self.tooltip_window:
            return
        x = self.widget.winfo_rootx() + 20
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 5

        self.tooltip_window = ctk.CTkToplevel(self.widget)
        self.tooltip_window.wm_overrideredirect(True)
        self.tooltip_window.wm_geometry(f"+{x}+{y}")
        self.tooltip_window.configure(fg_color=COLORS["text"])

        label = ctk.CTkLabel(
            self.tooltip_window,
            text=self.text,
            text_color="white",
            font=("Segoe UI", 11),
            wraplength=300,
            padx=10,
            pady=6
        )
        label.pack()

    def hide(self, event=None):
        if self.tooltip_window:
            self.tooltip_window.destroy()
            self.tooltip_window = None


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
        self.geometry("1000x800")
        self.minsize(800, 600)

        # Set window icon
        self._set_icon()

        # Configure grid
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Load settings
        self.settings = Settings()
        self.settings.load_from_file()

        # Variables
        self._init_variables()

        # Create UI
        self._create_ui()

        # Template variable
        self.template_var = ctk.StringVar(value="")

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
        self.text_columns = ctk.StringVar(value=str(getattr(self.settings, 'text_columns', 1)))
        self.show_center_lines = ctk.BooleanVar(value=False)

        # === Style des photos ===
        self.photo_border_width = ctk.DoubleVar(value=getattr(self.settings, 'photo_border_width', 0))
        self.photo_border_color = ctk.StringVar(value=getattr(self.settings, 'photo_border_color', '#000000'))
        self.photo_border_radius = ctk.DoubleVar(value=getattr(self.settings, 'photo_border_radius', 0))
        self.photo_shadow = ctk.BooleanVar(value=getattr(self.settings, 'photo_shadow', False))

        # === Filigrane ===
        self.watermark_text = ctk.StringVar(value=getattr(self.settings, 'watermark_text', ''))
        self.watermark_opacity = ctk.DoubleVar(value=getattr(self.settings, 'watermark_opacity', 0.3))
        self.watermark_font_size = ctk.IntVar(value=getattr(self.settings, 'watermark_font_size', 36))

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
        self.progress_var = ctk.DoubleVar(value=0)

    def _create_ui(self):
        """Crée l'interface utilisateur."""
        # Main container with scrolling
        self.main_container = ctk.CTkScrollableFrame(
            self,
            fg_color=COLORS["bg_light"],
            corner_radius=0
        )
        self.main_container.grid(row=0, column=0, sticky="nsew")
        self.main_container.grid_columnconfigure(0, weight=1)

        # Header
        self._create_header()

        # Content in two columns
        content_frame = ctk.CTkFrame(self.main_container, fg_color="transparent")
        content_frame.pack(fill="both", expand=True, padx=20, pady=10)
        content_frame.grid_columnconfigure(0, weight=1)
        content_frame.grid_columnconfigure(1, weight=1)

        # Left column
        left_col = ctk.CTkFrame(content_frame, fg_color="transparent")
        left_col.grid(row=0, column=0, sticky="nsew", padx=(0, 10))

        self._create_source_card(left_col)
        self._create_output_card(left_col)
        self._create_layout_card(left_col)
        self._create_photos_card(left_col)

        # Right column
        right_col = ctk.CTkFrame(content_frame, fg_color="transparent")
        right_col.grid(row=0, column=1, sticky="nsew", padx=(10, 0))

        self._create_template_card(right_col)
        self._create_typography_card(right_col)
        self._create_print_card(right_col)
        self._create_performance_card(right_col)
        self._create_alignment_card(right_col)

        # === Sections avancées (repliables) ===
        self._create_photo_style_card(right_col)
        self._create_watermark_card(right_col)
        self._create_content_card(left_col)
        self._create_quality_card(left_col)
        self._create_auto_titles_card(right_col)

        # Footer with action buttons
        self._create_footer()

    def _set_icon(self):
        """Configure l'icône de la fenêtre."""
        try:
            if getattr(sys, 'frozen', False):
                # Mode exécutable PyInstaller
                icon_path = Path(sys._MEIPASS) / "ico" / "icon full.ico"
            else:
                # Mode développement
                icon_path = Path(__file__).parent / "ico" / "icon full.ico"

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

    def _mm_to_px(self, mm: float) -> int:
        """Convertit mm en pixels (72 DPI pour PDF)."""
        return int(mm * 72 / 25.4)

    def _format_mm_px(self, mm: int) -> str:
        """Formate mm avec sa correspondance en px."""
        px = self._mm_to_px(mm)
        return f"{mm}mm ({px}px)"

    def _update_theme_preview(self, theme_name: str):
        """Met à jour l'aperçu des couleurs du thème."""
        # Clear existing preview
        for widget in self.theme_preview_frame.winfo_children():
            widget.destroy()

        theme = get_theme(theme_name)
        if not theme:
            return

        # Create color swatches
        colors_frame = ctk.CTkFrame(self.theme_preview_frame, fg_color="transparent")
        colors_frame.pack(fill="x")

        color_items = [
            ("Primaire", theme.get("primary_color", "#333333")),
            ("Fond", theme.get("secondary_color", "#FFFFFF")),
            ("Accent", theme.get("accent_color", "#3B82F6")),
        ]

        for name, hex_color in color_items:
            swatch_frame = ctk.CTkFrame(colors_frame, fg_color="transparent")
            swatch_frame.pack(side="left", padx=(0, 12))

            # Color box
            color_box = ctk.CTkFrame(swatch_frame, width=20, height=20, corner_radius=4, fg_color=hex_color)
            color_box.pack(side="left", padx=(0, 4))
            color_box.pack_propagate(False)

            # Label
            ctk.CTkLabel(
                swatch_frame,
                text=f"{name}",
                font=("Segoe UI", 9),
                text_color=COLORS["text_muted"]
            ).pack(side="left")

    def _create_header(self):
        """Crée l'en-tête."""
        header = ctk.CTkFrame(self.main_container, fg_color=COLORS["primary"], corner_radius=0, height=80)
        header.pack(fill="x", pady=(0, 20))
        header.pack_propagate(False)

        title_frame = ctk.CTkFrame(header, fg_color="transparent")
        title_frame.pack(expand=True)

        ctk.CTkLabel(
            title_frame,
            text="📚 AutoBook",
            font=("Segoe UI Bold", 28),
            text_color="white"
        ).pack(pady=(15, 0))

        ctk.CTkLabel(
            title_frame,
            text="Générateur d'Albums Photo Professionnel",
            font=("Segoe UI", 12),
            text_color="#E0E7FF"
        ).pack()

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

        # Page format
        ctk.CTkLabel(grid, text="Format:", font=("Segoe UI", 12)).grid(row=0, column=0, sticky="w", pady=4)
        format_menu = ctk.CTkOptionMenu(
            grid,
            variable=self.page_format,
            values=list(Settings.PAGE_FORMATS.keys()),
            width=150,
            height=32,
            corner_radius=8,
            command=self.on_page_format_changed
        )
        format_menu.grid(row=0, column=1, sticky="e", pady=4)

        # Orientation
        ctk.CTkLabel(grid, text="Orientation:", font=("Segoe UI", 12)).grid(row=1, column=0, sticky="w", pady=4)
        self.orientation_switch = ctk.CTkSwitch(
            grid,
            text="Paysage",
            variable=self.landscape_mode,
            onvalue=True,
            offvalue=False,
            command=self.on_page_format_changed
        )
        self.orientation_switch.grid(row=1, column=1, sticky="e", pady=4)

        # Photos per page (1-9 pour différentes dispositions)
        ctk.CTkLabel(grid, text="Photos/page:", font=("Segoe UI", 12)).grid(row=2, column=0, sticky="w", pady=4)
        photos_frame = ctk.CTkFrame(grid, fg_color="transparent")
        photos_frame.grid(row=2, column=1, sticky="e", pady=4)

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
        ctk.CTkLabel(grid, text="Marge:", font=("Segoe UI", 12)).grid(row=3, column=0, sticky="w", pady=4)
        margin_frame = ctk.CTkFrame(grid, fg_color="transparent")
        margin_frame.grid(row=3, column=1, sticky="e", pady=4)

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
        ctk.CTkLabel(grid, text="Espacement:", font=("Segoe UI", 12)).grid(row=4, column=0, sticky="w", pady=4)
        spacing_frame = ctk.CTkFrame(grid, fg_color="transparent")
        spacing_frame.grid(row=4, column=1, sticky="e", pady=4)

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

        # Sort method
        sort_frame = ctk.CTkFrame(card.content, fg_color="transparent")
        sort_frame.pack(fill="x", pady=(8, 0))

        ctk.CTkLabel(sort_frame, text="Tri des photos:", font=("Segoe UI", 12)).pack(side="left")
        sort_menu = ctk.CTkOptionMenu(
            sort_frame,
            variable=self.auto_sort,
            values=["date", "name", "size", "none"],
            width=120,
            height=32,
            corner_radius=8
        )
        sort_menu.pack(side="right")
        ModernToolTip(sort_menu, "Méthode de tri des photos:\n• date = par date de prise de vue\n• name = par nom de fichier\n• size = par taille de fichier\n• none = ordre original")

    def _create_template_card(self, parent):
        """Carte templates."""
        card = ModernCard(parent, "Templates prédéfinis", "🎨")
        card.pack(fill="x", pady=(0, 10))

        self.template_var = ctk.StringVar(value="")

        templates = list(ALBUM_TEMPLATES.keys())

        template_menu = ctk.CTkOptionMenu(
            card.content,
            variable=self.template_var,
            values=["Personnalisé"] + templates,
            width=200,
            height=36,
            corner_radius=8,
            command=self.apply_template
        )
        template_menu.pack(anchor="w", pady=(0, 8))

        self.template_desc = ctk.CTkLabel(
            card.content,
            text="Sélectionnez un template pour appliquer ses paramètres",
            font=("Segoe UI", 11),
            text_color=COLORS["text_muted"],
            wraplength=300
        )
        self.template_desc.pack(anchor="w")

        # Theme
        theme_frame = ctk.CTkFrame(card.content, fg_color="transparent")
        theme_frame.pack(fill="x", pady=(12, 0))

        ctk.CTkLabel(theme_frame, text="Thème couleurs:", font=("Segoe UI", 12)).pack(side="left")

        theme_menu = ctk.CTkOptionMenu(
            theme_frame,
            variable=self.theme_name,
            values=get_theme_names(),
            width=140,
            height=32,
            corner_radius=8,
            command=self._update_theme_preview
        )
        theme_menu.pack(side="right")

        # Theme color preview
        self.theme_preview_frame = ctk.CTkFrame(card.content, fg_color="transparent")
        self.theme_preview_frame.pack(fill="x", pady=(8, 0))
        self._update_theme_preview(self.theme_name.get())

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

        # Edge alignment
        ctk.CTkLabel(grid, text="Alignement bords:", font=("Segoe UI", 11)).grid(row=2, column=0, sticky="w", pady=4)
        ctk.CTkSegmentedButton(
            grid,
            values=["none", "inner"],
            variable=self.edge_alignment,
            height=28,
            corner_radius=6
        ).grid(row=2, column=1, sticky="e", pady=4)

        # Show center lines checkbox
        ctk.CTkCheckBox(
            card.content,
            text="Afficher lignes de centre (debug)",
            variable=self.show_center_lines,
            corner_radius=4
        ).pack(anchor="w", pady=(8, 0))

        # Visual preview
        self.align_preview = ctk.CTkLabel(
            card.content,
            text=self._get_alignment_preview(),
            font=("Consolas", 9),
            text_color=COLORS["text_muted"],
            justify="left"
        )
        self.align_preview.pack(anchor="w", pady=(8, 0))

        # Update preview on changes
        for var in [self.horizontal_alignment, self.vertical_alignment, self.edge_alignment]:
            var.trace_add("write", lambda *_: self.align_preview.configure(text=self._get_alignment_preview()))

    def _get_alignment_preview(self):
        """Génère un aperçu ASCII de l'alignement."""
        h = self.horizontal_alignment.get()
        v = self.vertical_alignment.get()

        if h == "left" and v == "top":
            return "┌─────────┐\n│ [█]     │\n│         │\n└─────────┘"
        elif h == "center" and v == "center":
            return "┌─────────┐\n│         │\n│   [█]   │\n└─────────┘"
        elif h == "right" and v == "bottom":
            return "┌─────────┐\n│         │\n│     [█] │\n└─────────┘"
        else:
            return f"Position: {h} / {v}"

    # ==================== Nouvelles cartes avancées ====================

    def _create_photo_style_card(self, parent):
        """Carte style des photos (bordures, ombres, coins arrondis)."""
        card = ModernCard(parent, "Style des photos", "🎨",
                         reset_callback=self._reset_photo_style,
                         collapsible=True, collapsed=True)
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

        # Border color
        row += 1
        ctk.CTkLabel(grid, text="Couleur bordure:", font=("Segoe UI", 11)).grid(row=row, column=0, sticky="w", pady=4)
        color_frame = ctk.CTkFrame(grid, fg_color="transparent")
        color_frame.grid(row=row, column=1, sticky="e", pady=4)

        self.border_color_preview = ctk.CTkFrame(color_frame, width=24, height=24, corner_radius=4,
                                                  fg_color=self.photo_border_color.get())
        self.border_color_preview.pack(side="left", padx=(0, 8))
        self.border_color_preview.pack_propagate(False)

        self.border_color_entry = ctk.CTkEntry(color_frame, textvariable=self.photo_border_color, width=80, height=28)
        self.border_color_entry.pack(side="left")
        self.photo_border_color.trace_add("write", lambda *_: self._update_border_color_preview())
        ModernToolTip(self.border_color_entry, "Code couleur hexadécimal (ex: #000000 pour noir)")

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

    def _update_border_color_preview(self):
        """Met à jour l'aperçu de la couleur de bordure."""
        try:
            color = self.photo_border_color.get()
            if color.startswith('#') and len(color) == 7:
                self.border_color_preview.configure(fg_color=color)
        except:
            pass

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
                         reset_callback=self._reset_watermark,
                         collapsible=True, collapsed=True)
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

    def _reset_watermark(self):
        """Réinitialise les paramètres de filigrane."""
        self.watermark_text.set("")
        self.watermark_opacity.set(0.3)
        self.watermark_font_size.set(36)
        self.log("Filigrane réinitialisé")

    def _create_content_card(self, parent):
        """Carte contenu et organisation."""
        card = ModernCard(parent, "Contenu et organisation", "📋",
                         reset_callback=self._reset_content,
                         collapsible=True, collapsed=True)
        card.pack(fill="x", pady=(0, 10))

        grid = ctk.CTkFrame(card.content, fg_color="transparent")
        grid.pack(fill="x")
        grid.grid_columnconfigure((0, 1), weight=1)

        # Group by
        row = 0
        ctk.CTkLabel(grid, text="Grouper par:", font=("Segoe UI", 11)).grid(row=row, column=0, sticky="w", pady=4)
        group_menu = ctk.CTkOptionMenu(
            grid,
            variable=self.group_by,
            values=["step", "date", "location"],
            width=120, height=28, corner_radius=6
        )
        group_menu.grid(row=row, column=1, sticky="e", pady=4)
        ModernToolTip(group_menu, "Méthode de regroupement des photos:\n• step = par étape du voyage\n• date = par jour\n• location = par lieu")

        # Date format
        row += 1
        ctk.CTkLabel(grid, text="Format date:", font=("Segoe UI", 11)).grid(row=row, column=0, sticky="w", pady=4)
        date_menu = ctk.CTkOptionMenu(
            grid,
            variable=self.date_format,
            values=["%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d", "%d %B %Y", "%B %d, %Y"],
            width=120, height=28, corner_radius=6
        )
        date_menu.grid(row=row, column=1, sticky="e", pady=4)
        ModernToolTip(date_menu, "Format d'affichage des dates dans l'album")

        # Checkboxes
        toc_cb = ctk.CTkCheckBox(
            card.content, text="Inclure table des matières",
            variable=self.include_toc, corner_radius=4
        )
        toc_cb.pack(anchor="w", pady=(8, 4))
        ModernToolTip(toc_cb, "Ajoute une table des matières au début du PDF avec liens vers chaque section")

        comments_cb = ctk.CTkCheckBox(
            card.content, text="Afficher les commentaires",
            variable=self.enable_comments, corner_radius=4
        )
        comments_cb.pack(anchor="w", pady=4)
        ModernToolTip(comments_cb, "Affiche les commentaires Polarsteps sous les photos")

        folders_cb = ctk.CTkCheckBox(
            card.content, text="Utiliser noms de dossiers comme titres",
            variable=self.use_folder_names, corner_radius=4
        )
        folders_cb.pack(anchor="w", pady=4)
        ModernToolTip(folders_cb, "Utilise les noms des dossiers comme titres de sections au lieu des métadonnées")

        mosaic_cb = ctk.CTkCheckBox(
            card.content, text="Mosaïque intelligente",
            variable=self.smart_mosaic, corner_radius=4
        )
        mosaic_cb.pack(anchor="w", pady=4)
        ModernToolTip(mosaic_cb, "Adapte automatiquement la disposition des photos selon leur orientation")

        fullpage_cb = ctk.CTkCheckBox(
            card.content, text="Photos pleine page (paysages)",
            variable=self.full_page_photos, corner_radius=4
        )
        fullpage_cb.pack(anchor="w", pady=4)
        ModernToolTip(fullpage_cb, "Affiche certaines photos panoramiques en pleine page pour plus d'impact")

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
                         reset_callback=self._reset_quality,
                         collapsible=True, collapsed=True)
        card.pack(fill="x", pady=(0, 10))

        grid = ctk.CTkFrame(card.content, fg_color="transparent")
        grid.pack(fill="x")
        grid.grid_columnconfigure((0, 1), weight=1)

        # PDF Quality
        row = 0
        ctk.CTkLabel(grid, text="Qualité PDF:", font=("Segoe UI", 11)).grid(row=row, column=0, sticky="w", pady=4)
        quality_menu = ctk.CTkOptionMenu(
            grid,
            variable=self.pdf_quality,
            values=["high", "medium", "low"],
            width=120, height=28, corner_radius=6
        )
        quality_menu.grid(row=row, column=1, sticky="e", pady=4)
        ModernToolTip(quality_menu, "Qualité de compression du PDF:\n• high = meilleure qualité, fichier plus gros\n• medium = équilibre qualité/taille\n• low = fichier compact, qualité réduite")

        # Cache quality
        row += 1
        ctk.CTkLabel(grid, text="Qualité cache:", font=("Segoe UI", 11)).grid(row=row, column=0, sticky="w", pady=4)
        cache_frame = ctk.CTkFrame(grid, fg_color="transparent")
        cache_frame.grid(row=row, column=1, sticky="e", pady=4)

        self.cache_slider = ctk.CTkSlider(
            cache_frame, from_=50, to=100, variable=self.cache_quality, width=80
        )
        self.cache_slider.pack(side="left", padx=(0, 4))
        self.cache_label = ctk.CTkLabel(cache_frame, text=f"{self.cache_quality.get()}%", width=45, font=("Segoe UI", 10))
        self.cache_label.pack(side="left")
        self.cache_quality.trace_add("write", lambda *_: self.cache_label.configure(text=f"{int(self.cache_quality.get())}%"))
        ModernToolTip(self.cache_slider, "Qualité JPEG des images en cache (50-100%)")

        # Use cache checkbox
        cache_cb = ctk.CTkCheckBox(
            card.content, text="Utiliser le cache d'images",
            variable=self.use_cache, corner_radius=4
        )
        cache_cb.pack(anchor="w", pady=(8, 4))
        ModernToolTip(cache_cb, "Met en cache les conversions d'images pour accélérer les générations suivantes")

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
        """Carte génération automatique des titres depuis la structure de dossiers."""
        card = ModernCard(parent, "Titres automatiques", "🏷️",
                         reset_callback=self._reset_auto_titles,
                         collapsible=True, collapsed=True)
        card.pack(fill="x", pady=(0, 10))

        # Enable/disable toggle
        enable_cb = ctk.CTkCheckBox(
            card.content,
            text="Activer la génération automatique des titres",
            variable=self.auto_titles_enabled,
            corner_radius=4,
            command=self._on_auto_titles_toggle
        )
        enable_cb.pack(anchor="w", pady=(0, 8))
        ModernToolTip(enable_cb, "Génère automatiquement les titres de sections à partir des noms de dossiers.\nAnalyse intelligente: année, mois, lieu, type d'événement, etc.")

        # Options frame (will be enabled/disabled)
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

        # Bouton de test
        test_btn = ctk.CTkButton(
            self.auto_titles_options,
            text="🔍 Tester sur le dossier actuel",
            command=self._test_auto_titles,
            width=200, height=32, corner_radius=6,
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

        # Initial state
        self._on_auto_titles_toggle()

    def _on_auto_titles_toggle(self):
        """Active/désactive les options de titres automatiques."""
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
        """Réinitialise les paramètres de titres automatiques."""
        self.auto_titles_enabled.set(False)
        self.auto_titles_template.set("{Lieu} — {Date}")
        self.auto_titles_fallback.set("{Nom}")
        self.auto_titles_clean_indices.set(True)
        self.auto_titles_normalize_dates.set(True)
        self.auto_titles_capitalize.set(True)
        self.auto_titles_preview.configure(text="")
        self._on_auto_titles_toggle()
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
        """Crée le pied de page avec boutons d'action."""
        footer = ctk.CTkFrame(self.main_container, fg_color=COLORS["bg_card"], corner_radius=12)
        footer.pack(fill="x", padx=20, pady=20)

        # Status
        status_frame = ctk.CTkFrame(footer, fg_color="transparent")
        status_frame.pack(fill="x", padx=16, pady=(16, 8))

        self.status_label = ctk.CTkLabel(
            status_frame,
            textvariable=self.status_text,
            font=("Segoe UI", 11),
            text_color=COLORS["text_muted"]
        )
        self.status_label.pack(side="left")

        # Progress bar
        self.progress_bar = ctk.CTkProgressBar(footer, height=6, corner_radius=3)
        self.progress_bar.pack(fill="x", padx=16, pady=(0, 12))
        self.progress_bar.set(0)

        # Buttons
        btn_frame = ctk.CTkFrame(footer, fg_color="transparent")
        btn_frame.pack(fill="x", padx=16, pady=(0, 16))

        ctk.CTkButton(
            btn_frame,
            text="👁️ Aperçu",
            command=self.preview_album,
            width=140,
            height=42,
            corner_radius=8,
            fg_color=COLORS["secondary"],
            hover_color=COLORS["text"]
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            btn_frame,
            text="📄 Générer PDF",
            command=self.generate_album,
            width=160,
            height=42,
            corner_radius=8,
            fg_color=COLORS["success"],
            hover_color="#059669"
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            btn_frame,
            text="📂 Ouvrir dossier",
            command=self.open_output_folder,
            width=140,
            height=42,
            corner_radius=8,
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"]
        ).pack(side="right")

        ctk.CTkButton(
            btn_frame,
            text="💾 Sauvegarder config",
            command=self.save_config,
            width=160,
            height=42,
            corner_radius=8,
            fg_color=COLORS["warning"],
            hover_color="#D97706"
        ).pack(side="right", padx=(0, 10))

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
        if not self._validate_inputs():
            return

        self.log("Génération de l'aperçu...")
        self.progress_bar.start()

        threading.Thread(target=self._preview_thread, daemon=True).start()

    def _preview_thread(self):
        """Thread pour la génération d'aperçu."""
        try:
            input_path = Path(self.input_folder.get())
            trip_file = input_path / "trip.json"

            with open(trip_file, 'r', encoding='utf-8') as f:
                trip_data = json.load(f)

            trip = Trip.from_json(trip_data, input_folder=input_path)

            # Limiter à 2 étapes pour l'aperçu
            original_steps = trip.steps
            trip.steps = trip.steps[:2]

            preview_path = Path(self.output_file.get()).parent / "preview_temp.pdf"

            pdf = self._create_pdf_generator(str(preview_path))
            pdf.generate_pdf(trip)

            trip.steps = original_steps

            self.after(0, lambda: self._on_preview_success(str(preview_path)))

        except Exception as e:
            error_msg = str(e)
            self.after(0, lambda msg=error_msg: self._on_error(msg))
        finally:
            self.after(0, self.progress_bar.stop)

    def _on_preview_success(self, path):
        self.log("Aperçu généré!")
        self.progress_bar.stop()
        self.progress_bar.set(0)

        if sys.platform == "win32":
            os.startfile(path)
        elif sys.platform == "darwin":
            subprocess.run(["open", path])
        else:
            subprocess.run(["xdg-open", path])

    def generate_album(self):
        """Génère le PDF complet."""
        if not self._validate_inputs():
            return

        self.log("Génération du PDF...")
        self.progress_bar.start()

        threading.Thread(target=self._generate_thread, daemon=True).start()

    def _generate_thread(self):
        """Thread pour la génération complète."""
        try:
            input_path = Path(self.input_folder.get())
            trip_file = input_path / "trip.json"

            with open(trip_file, 'r', encoding='utf-8') as f:
                trip_data = json.load(f)

            trip = Trip.from_json(trip_data, input_folder=input_path)

            pdf = self._create_pdf_generator(self.output_file.get())
            pdf.generate_pdf(trip)

            self.after(0, self._on_success)

        except Exception as e:
            error_msg = str(e)
            self.after(0, lambda msg=error_msg: self._on_error(msg))
        finally:
            self.after(0, self.progress_bar.stop)

    def _create_pdf_generator(self, output_path):
        """Crée une instance PDFGenerator avec les paramètres actuels."""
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
            # === Impression ===
            print_margins=self.print_margins.get(),
            crop_marks=self.crop_marks.get(),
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
            auto_titles_capitalize=self.auto_titles_capitalize.get()
        )

    def _on_success(self):
        self.log("PDF généré avec succès!")
        self.progress_bar.stop()
        self.progress_bar.set(1)

        messagebox.showinfo(
            "Succès",
            f"Album généré avec succès!\n\n{self.output_file.get()}"
        )

    def _on_error(self, error):
        self.log(f"Erreur: {error}")
        self.progress_bar.stop()
        self.progress_bar.set(0)

        messagebox.showerror("Erreur", f"Une erreur est survenue:\n\n{error}")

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


def main():
    app = AlbumMakerGUI()
    app.mainloop()


if __name__ == "__main__":
    main()
