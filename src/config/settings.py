"""
Configuration par défaut du générateur d'albums.
"""

import os
import json
from pathlib import Path
from typing import Optional, Dict, Any
from reportlab.lib.pagesizes import letter, landscape, A3, A4, A5, legal
from reportlab.lib.units import cm
from .themes import COLOR_THEMES, get_theme


class Settings:
    """Configuration de l'application."""

    # Configuration file path in user directory
    CONFIG_FILE = os.path.join(os.path.expanduser("~"), ".album_maker_config.json")

    # Page format presets
    PAGE_FORMATS = {
        "A3": A3,
        "A4": A4,
        "A5": A5,
        "Letter": letter,
        "Legal": legal,
        # Photo formats
        "10x15cm": (10*cm, 15*cm),
        "13x18cm": (13*cm, 18*cm),
        "15x21cm": (15*cm, 21*cm),
        "20x30cm": (20*cm, 30*cm),
        # Square formats
        "20x20cm": (20*cm, 20*cm),
        "30x30cm": (30*cm, 30*cm),
        # Panoramic formats
        "21x10cm": (21*cm, 10*cm),
        "30x15cm": (30*cm, 15*cm)
    }

    @classmethod
    def get_margin_limits(cls, page_format: str, landscape_mode: bool = False) -> tuple:
        """
        Calcule les limites de marge appropriées selon le format de page.

        Args:
            page_format: Nom du format de page
            landscape_mode: True si orientation paysage

        Returns:
            Tuple (min_margin, max_margin, default_margin) en mm
        """
        base_size = cls.PAGE_FORMATS.get(page_format, letter)
        if landscape_mode:
            base_size = landscape(base_size)

        width, height = base_size
        # Convertir en mm (72 points = 1 inch = 25.4 mm)
        width_mm = width * 25.4 / 72
        height_mm = height * 25.4 / 72

        # Utiliser la plus petite dimension pour calculer les limites
        min_dimension = min(width_mm, height_mm)

        # Marges: minimum 3mm, maximum 15% de la plus petite dimension, défaut 5%
        min_margin = 3
        max_margin = int(min_dimension * 0.15)
        default_margin = int(min_dimension * 0.05)

        # Garantir des valeurs raisonnables
        max_margin = max(max_margin, 10)  # Au moins 10mm max
        default_margin = max(default_margin, 5)  # Au moins 5mm par défaut

        return (min_margin, max_margin, default_margin)

    @classmethod
    def get_spacing_limits(cls, page_format: str, landscape_mode: bool = False) -> tuple:
        """
        Calcule les limites d'espacement appropriées selon le format de page.

        Args:
            page_format: Nom du format de page
            landscape_mode: True si orientation paysage

        Returns:
            Tuple (min_spacing, max_spacing, default_spacing) en mm
        """
        base_size = cls.PAGE_FORMATS.get(page_format, letter)
        if landscape_mode:
            base_size = landscape(base_size)

        width, height = base_size
        # Convertir en mm
        width_mm = width * 25.4 / 72
        height_mm = height * 25.4 / 72

        # Utiliser la plus petite dimension pour calculer les limites
        min_dimension = min(width_mm, height_mm)

        # Espacement: minimum 0mm, maximum 8% de la plus petite dimension, défaut 2%
        min_spacing = 0
        max_spacing = int(min_dimension * 0.08)
        default_spacing = int(min_dimension * 0.02)

        # Garantir des valeurs raisonnables
        max_spacing = max(max_spacing, 5)  # Au moins 5mm max
        default_spacing = max(default_spacing, 2)  # Au moins 2mm par défaut

        return (min_spacing, max_spacing, default_spacing)

    @classmethod
    def get_page_dimensions_mm(cls, page_format: str, landscape_mode: bool = False) -> tuple:
        """
        Retourne les dimensions de la page en mm.

        Args:
            page_format: Nom du format de page
            landscape_mode: True si orientation paysage

        Returns:
            Tuple (width_mm, height_mm)
        """
        base_size = cls.PAGE_FORMATS.get(page_format, letter)
        if landscape_mode:
            base_size = landscape(base_size)

        width, height = base_size
        # Convertir en mm (72 points = 1 inch = 25.4 mm)
        width_mm = round(width * 25.4 / 72, 1)
        height_mm = round(height * 25.4 / 72, 1)

        return (width_mm, height_mm)

    def __init__(self, config_file: Optional[Path] = None):
        """
        Initialise les paramètres de configuration.

        Args:
            config_file: Chemin vers un fichier de configuration JSON (optionnel)
        """
        # Basic settings
        self.input_folder: Optional[Path] = None
        self.output_file: Path = Path("Livre.pdf")

        self.landscape_mode: bool = True
        self.include_cover: bool = True
        self.skip_missing_photos: bool = True
        self.photos_per_page: int = 2

        # Layout settings
        self.page_margin: int = 20
        self.photo_spacing: int = 8
        self.smart_mosaic: bool = False  # Adapt photo layout based on orientation
        self.full_page_photos: bool = False  # Some photos in full page

        self.pdf_quality: str = "high"

        self.enable_comments: bool = False

        self.log_level: str = "INFO"

        # Advanced settings
        # Theme and colors
        self.theme_name: str = "Classique"
        self.custom_colors: Dict[str, str] = {}

        # Photo styling
        self.photo_border_width: float = 0
        self.photo_border_color: str = "#000000"
        self.photo_border_radius: float = 0
        self.photo_shadow: bool = False
        self.photo_shadow_offset: tuple = (2, 2)
        self.photo_shadow_blur: float = 4

        # Watermark
        self.watermark_text: str = ""
        self.watermark_opacity: float = 0.3
        self.watermark_font_size: int = 36
        # B-10 audit : options filigrane avancees (refonte 2026.6+),
        # auparavant jamais persistees.
        self.watermark_position: str = "center"
        self.watermark_rotation: int = 0
        self.watermark_color: str = "#000000"
        self.watermark_bold: bool = False
        self.watermark_italic: bool = True

        # Page format
        self.page_format: str = "Letter"

        # Typography
        self.title_font_size: int = 24
        self.subtitle_font_size: int = 18
        self.date_font_size: int = 12
        self.location_font_size: int = 14
        self.body_font_size: int = 11
        self.comment_font_size: int = 10
        self.caption_font_size: int = 9
        self.line_spacing: float = 1.2  # Line height multiplier
        self.text_alignment: str = "left"  # left, center, right, justify
        self.paragraph_spacing: int = 10  # Space between paragraphs

        # Advanced options
        self.include_toc: bool = False
        self.date_format: str = "%d/%m/%Y"
        self.use_cache: bool = True
        self.cache_quality: int = 85

        # Print settings
        self.print_margins: bool = False  # Add print margins for binding
        self.bleed_marks: bool = False  # Add bleed for professional printing
        self.crop_marks: bool = False  # Add crop marks
        self.book_mode: bool = False  # Pages face-to-face with adjusted inner margins

        # Photo sorting
        self.auto_sort: str = "date"  # date, location, quality, none

        # Grouping options
        self.group_by: str = "step"  # step, date, location
        self.use_folder_names: bool = False  # Use folder names as section titles

        # Cover page image
        self.cover_image: Optional[Path] = None

        # Image alignment (advanced centering options)
        self.center_images: bool = True  # Legacy option, kept for compatibility
        self.horizontal_alignment: str = "center"  # left, center, right
        self.vertical_alignment: str = "center"  # top, center, bottom
        self.edge_alignment: str = "none"  # none, inner, outer - align photos by their edges
        # B-10 audit : alignement dedie de la photo de couverture (2026.10)
        self.cover_h_align: str = "center"
        self.cover_v_align: str = "center"

        # Text layout options
        self.text_columns: int = 1  # Number of columns for text (1, 2, or 3)

        # B-10 audit : options refonte 2026.8 (texte / photos / extras de
        # page) + performance, auparavant jamais persistees.
        self.title_color: str = "#0F172A"
        self.body_color: str = "#0F172A"
        self.title_italic: bool = False
        self.title_underline: bool = False
        self.photo_opacity: float = 1.0
        self.photo_rotation: int = 0
        self.photo_filter: str = "none"
        self.show_page_numbers: bool = False
        self.header_text: str = ""
        self.footer_text: str = ""
        self.decorative_border: bool = False
        self.max_workers: int = 4

        # === Génération automatique des titres ===
        self.auto_titles_enabled: bool = False  # Activer la génération auto des titres
        self.auto_titles_template: str = "{Lieu} — {Date}"  # Template de titre
        self.auto_titles_fallback: str = "{Nom}"  # Template de secours
        self.auto_titles_clean_indices: bool = True  # Supprimer les indices numériques
        self.auto_titles_normalize_dates: bool = True  # Normaliser les dates
        self.auto_titles_capitalize: bool = True  # Capitaliser les mots

        if config_file and config_file.exists():
            self._load_from_file(config_file)

    def _load_from_file(self, config_file: Path) -> None:
        """Charge la configuration depuis un fichier JSON."""
        with open(config_file, 'r', encoding='utf-8') as f:
            config = json.load(f)

        for key, value in config.items():
            if hasattr(self, key):
                if key in ['input_folder', 'output_file', 'cover_image'] and value:
                    setattr(self, key, Path(value))
                elif key == 'photo_shadow_offset' and isinstance(value, list):
                    setattr(self, key, tuple(value))
                else:
                    setattr(self, key, value)

    def save_to_file(self, config_file: Optional[Path] = None) -> None:
        """Sauvegarde la configuration dans un fichier JSON."""
        if config_file is None:
            config_file = Path(self.CONFIG_FILE)

        config = {
            # === Paramètres de base ===
            'input_folder': str(self.input_folder) if self.input_folder else None,
            'output_file': str(self.output_file),
            'landscape_mode': self.landscape_mode,
            'include_cover': self.include_cover,
            'skip_missing_photos': self.skip_missing_photos,
            'photos_per_page': self.photos_per_page,

            # === Mise en page ===
            'page_margin': self.page_margin,
            'photo_spacing': self.photo_spacing,
            'smart_mosaic': self.smart_mosaic,
            'full_page_photos': self.full_page_photos,
            'page_format': self.page_format,

            # === Qualité et performance ===
            'pdf_quality': self.pdf_quality,
            'log_level': self.log_level,
            'use_cache': self.use_cache,
            'cache_quality': self.cache_quality,

            # === Thème et couleurs ===
            'theme_name': self.theme_name,
            'custom_colors': self.custom_colors,

            # === Style des photos ===
            'photo_border_width': self.photo_border_width,
            'photo_border_color': self.photo_border_color,
            'photo_border_radius': self.photo_border_radius,
            'photo_shadow': self.photo_shadow,
            'photo_shadow_offset': list(self.photo_shadow_offset),
            'photo_shadow_blur': self.photo_shadow_blur,

            # === Filigrane ===
            'watermark_text': self.watermark_text,
            'watermark_opacity': self.watermark_opacity,
            'watermark_font_size': self.watermark_font_size,
            'watermark_position': self.watermark_position,
            'watermark_rotation': self.watermark_rotation,
            'watermark_color': self.watermark_color,
            'watermark_bold': self.watermark_bold,
            'watermark_italic': self.watermark_italic,

            # === Typographie ===
            'title_font_size': self.title_font_size,
            'subtitle_font_size': self.subtitle_font_size,
            'date_font_size': self.date_font_size,
            'location_font_size': self.location_font_size,
            'body_font_size': self.body_font_size,
            'comment_font_size': self.comment_font_size,
            'caption_font_size': self.caption_font_size,
            'line_spacing': self.line_spacing,
            'text_alignment': self.text_alignment,
            'paragraph_spacing': self.paragraph_spacing,

            # === Contenu et organisation ===
            'include_toc': self.include_toc,
            'date_format': self.date_format,
            'enable_comments': self.enable_comments,
            'group_by': self.group_by,
            'use_folder_names': self.use_folder_names,

            # === Impression ===
            'print_margins': self.print_margins,
            'bleed_marks': self.bleed_marks,
            'crop_marks': self.crop_marks,
            'book_mode': self.book_mode,

            # === Tri des photos ===
            'auto_sort': self.auto_sort,

            # === Image de couverture ===
            'cover_image': str(self.cover_image) if self.cover_image else None,

            # === Alignement des images ===
            'center_images': self.center_images,
            'horizontal_alignment': self.horizontal_alignment,
            'vertical_alignment': self.vertical_alignment,
            'edge_alignment': self.edge_alignment,
            'cover_h_align': self.cover_h_align,
            'cover_v_align': self.cover_v_align,

            # === Disposition du texte ===
            'text_columns': self.text_columns,

            # === Options 2026.8+ (B-10 audit) ===
            'title_color': self.title_color,
            'body_color': self.body_color,
            'title_italic': self.title_italic,
            'title_underline': self.title_underline,
            'photo_opacity': self.photo_opacity,
            'photo_rotation': self.photo_rotation,
            'photo_filter': self.photo_filter,
            'show_page_numbers': self.show_page_numbers,
            'header_text': self.header_text,
            'footer_text': self.footer_text,
            'decorative_border': self.decorative_border,
            'max_workers': self.max_workers,

            # === Génération automatique des titres ===
            'auto_titles_enabled': self.auto_titles_enabled,
            'auto_titles_template': self.auto_titles_template,
            'auto_titles_fallback': self.auto_titles_fallback,
            'auto_titles_clean_indices': self.auto_titles_clean_indices,
            'auto_titles_normalize_dates': self.auto_titles_normalize_dates,
            'auto_titles_capitalize': self.auto_titles_capitalize
        }

        with open(config_file, 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=4, ensure_ascii=False)

    def load_from_file(self, config_file: Optional[Path] = None) -> None:
        """Charge la configuration depuis un fichier JSON."""
        if config_file is None:
            config_file = Path(self.CONFIG_FILE)

        if config_file.exists():
            self._load_from_file(config_file)

    @property
    def page_size(self):
        """Retourne la taille de page selon l'orientation."""
        base_size = self.PAGE_FORMATS.get(self.page_format, letter)
        return landscape(base_size) if self.landscape_mode else base_size

    @property
    def current_theme(self) -> Dict[str, str]:
        """Retourne le thème actuel (avec couleurs personnalisées si définies)."""
        theme = get_theme(self.theme_name).copy()
        if self.custom_colors:
            theme.update(self.custom_colors)
        return theme

    def hex_to_rgb(self, hex_color: str) -> tuple:
        """Convertit une couleur hexadécimale en tuple RGB (0-1)."""
        hex_color = hex_color.lstrip('#')
        return tuple(int(hex_color[i:i+2], 16) / 255.0 for i in (0, 2, 4))


default_settings = Settings()
