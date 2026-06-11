from pathlib import Path
import logging
import re
from typing import Optional, Union, List, Tuple, Dict
import os
import math
import random
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading

from reportlab.lib.pagesizes import letter, landscape
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.units import inch
from reportlab.lib.colors import HexColor
from PIL import Image
import tempfile

# Support HEIC/HEIF (Apple formats)
try:
    from pillow_heif import register_heif_opener
    register_heif_opener()
    HEIF_SUPPORT = True
except ImportError:
    HEIF_SUPPORT = False

# Support RAW formats (NEF, CR2, ARW, DNG, etc.)
try:
    import rawpy
    import imageio
    RAW_SUPPORT = True
except ImportError:
    RAW_SUPPORT = False

from .models import Trip, Step
from .font_manager import get_font_manager, UNICODE_RANGES, LANGUAGE_FONTS


class GenerationCancelled(Exception):
    """Levee quand l'utilisateur annule la generation en cours (Lot A audit).

    Interceptee par l'IHM pour distinguer une annulation volontaire d'une
    vraie erreur (pas de popup d'erreur dans ce cas).
    """


class PDFGenerator:
    """Generates a PDF for Polarsteps Trip objects with improved reliability and photo layout."""

    def detect_language_in_trip(self, trip: Trip) -> dict:
        """
        Analyzes an entire Trip object to detect Thai, Japanese, Javanese and Indonesian.
        Sets a global font to be used throughout the document.

        Args:
            trip: A Trip object to analyze

        Returns:
            Dictionary with global font settings for the document
        """
        # Initialize language detection flags
        has_japanese = False
        has_thai = False
        has_javanese = False
        has_indonesian = False

        # Collect all text for Indonesian detection (needs more context)
        all_text = [trip.name]

        # Check trip name
        has_japanese = has_japanese or self.contains_japanese(trip.name)
        has_thai = has_thai or self.contains_thai(trip.name)
        has_javanese = has_javanese or self.contains_javanese(trip.name)

        # Check each step for special characters
        for step in trip.steps:
            # Collect text for Indonesian detection
            all_text.extend([step.name, step.location.name, step.location.country])
            if step.description:
                all_text.append(step.description)

            # Check step name and location
            has_japanese = has_japanese or self.contains_japanese(step.name)
            has_japanese = has_japanese or self.contains_japanese(step.location.name)
            has_japanese = has_japanese or self.contains_japanese(step.location.country)

            has_thai = has_thai or self.contains_thai(step.name)
            has_thai = has_thai or self.contains_thai(step.location.name)
            has_thai = has_thai or self.contains_thai(step.location.country)

            has_javanese = has_javanese or self.contains_javanese(step.name)
            has_javanese = has_javanese or self.contains_javanese(step.location.name)
            has_javanese = has_javanese or self.contains_javanese(step.location.country)

            # Check description
            if step.description:
                has_japanese = has_japanese or self.contains_japanese(step.description)
                has_thai = has_thai or self.contains_thai(step.description)
                has_javanese = has_javanese or self.contains_javanese(step.description)

            # Check comments
            for comment in step.comments:
                all_text.append(comment.text)
                has_japanese = has_japanese or self.contains_japanese(comment.text)
                has_thai = has_thai or self.contains_thai(comment.text)
                has_javanese = has_javanese or self.contains_javanese(comment.text)

            # If all special character languages are detected, we can stop checking those
            if has_japanese and has_thai and has_javanese:
                break

        # Check for Indonesian in all collected text
        combined_text = ' '.join(all_text)
        has_indonesian = self.contains_indonesian(combined_text)

        # Log detected languages
        detected_langs = []
        if has_japanese:
            detected_langs.append("japonais")
        if has_thai:
            detected_langs.append("thaï")
        if has_javanese:
            detected_langs.append("javanais")
        if has_indonesian:
            detected_langs.append("indonésien")

        if detected_langs:
            self.logger.info(f"Langues détectées: {', '.join(detected_langs)}")

        # Determine global fonts based on detected languages
        # Priority: Japanese > Thai > Javanese > Default
        # This is because Japanese fonts often have good CJK coverage
        global_fonts = {
            'MAIN': self.MAIN_FONT,
            'BOLD': self.BOLD_FONT,
            'ITALIC': self.ITALIC_FONT,
            'HEADING': self.HEADING_FONT,
            'TITLE': self.TITLE_HEADING_FONT,
            'CAPTION': self.CAPTION_FONT,
            'DESCRIPTION': self.DESCRIPTION_FONT
        }

        # Apply Japanese/CJK fonts if detected (highest priority)
        if has_japanese and "NotoSansCJKjp" in self.available_fonts:
            global_fonts['MAIN'] = ("NotoSansCJKjp", self.MAIN_FONT[1])
            global_fonts['BOLD'] = ("NotoSansCJKjp-Bold", self.BOLD_FONT[1])
            global_fonts['HEADING'] = ("NotoSansCJKjp-Bold", self.HEADING_FONT[1])
            global_fonts['TITLE'] = ("NotoSansCJKjp-Bold", self.TITLE_HEADING_FONT[1])
            global_fonts['DESCRIPTION'] = ("NotoSansCJKjp", self.DESCRIPTION_FONT[1])
        # Apply Thai fonts if detected
        elif has_thai and "NotoSansThai" in self.available_fonts:
            global_fonts['MAIN'] = ("NotoSansThai", self.MAIN_FONT[1])
            global_fonts['BOLD'] = ("NotoSansThai-Bold", self.BOLD_FONT[1])
            global_fonts['HEADING'] = ("NotoSansThai-Bold", self.HEADING_FONT[1])
            global_fonts['TITLE'] = ("NotoSansThai-Bold", self.TITLE_HEADING_FONT[1])
            global_fonts['DESCRIPTION'] = ("NotoSansThai", self.DESCRIPTION_FONT[1])
        # Apply Korean fonts if detected
        elif "NotoSansKR" in self.available_fonts:
            # Check for Korean characters in combined text
            korean_detected = any(0xAC00 <= ord(c) <= 0xD7AF for c in combined_text)
            if korean_detected:
                global_fonts['MAIN'] = ("NotoSansKR", self.MAIN_FONT[1])
                global_fonts['BOLD'] = ("NotoSansKR-Bold", self.BOLD_FONT[1])
                global_fonts['HEADING'] = ("NotoSansKR-Bold", self.HEADING_FONT[1])
                global_fonts['TITLE'] = ("NotoSansKR-Bold", self.TITLE_HEADING_FONT[1])
                global_fonts['DESCRIPTION'] = ("NotoSansKR", self.DESCRIPTION_FONT[1])
        # Apply Chinese fonts if detected
        elif "NotoSansSC" in self.available_fonts:
            # Check for Chinese characters
            chinese_detected = any(0x4E00 <= ord(c) <= 0x9FFF for c in combined_text)
            if chinese_detected:
                global_fonts['MAIN'] = ("NotoSansSC", self.MAIN_FONT[1])
                global_fonts['BOLD'] = ("NotoSansSC-Bold", self.BOLD_FONT[1])
                global_fonts['HEADING'] = ("NotoSansSC-Bold", self.HEADING_FONT[1])
                global_fonts['TITLE'] = ("NotoSansSC-Bold", self.TITLE_HEADING_FONT[1])
                global_fonts['DESCRIPTION'] = ("NotoSansSC", self.DESCRIPTION_FONT[1])

        return global_fonts

    @staticmethod
    def get_available_font(font_list, available_fonts):
        """Retourne la première police disponible de la liste avec sa taille."""
        for name, size in font_list:
            if name in available_fonts:
                return (name, size)
        return None

    # Définir les attributs de classe pour les polices
    available_fonts = set()
    registered_fonts = {}

    # Register Unicode fonts - using DejaVu or Noto Sans which have good Unicode support
    # Compléter la section des polices
    try:
        # Add current script directory fonts path to the beginning of the search list
        script_dir = os.path.dirname(os.path.abspath(__file__))
        fonts_dir = os.path.join(script_dir, 'fonts')

        # Polices avec chemins - format: nom_police -> liste de chemins possibles (priorité décroissante)
        # Le font_manager télécharge les polices à la racine du dossier fonts
        # IMPORTANT: Utiliser uniquement des polices TTF (pas OTF) pour compatibilité ReportLab
        base_fonts = {
            # DejaVu - polices de base européennes (téléchargées par font_manager)
            'DejaVuSans': ['DejaVuSans.ttf', 'DejaVu/DejaVuSans.ttf'],
            'DejaVuSans-Bold': ['DejaVuSans-Bold.ttf', 'DejaVu/DejaVuSans-Bold.ttf'],
            # Polices thaïlandaises (téléchargées par font_manager à la racine)
            'NotoSansThai': ['NotoSansThai-Regular.ttf', 'NotoSansThai/full/ttf/NotoSansThai-Regular.ttf'],
            'NotoSansThai-Bold': ['NotoSansThai-Bold.ttf', 'NotoSansThai/full/ttf/NotoSansThai-Bold.ttf'],
            # Polices japonaises (TTF uniquement - pas OTF pour ReportLab)
            'NotoSansJP': ['NotoSansJP-Regular.ttf'],
            'NotoSansJP-Bold': ['NotoSansJP-Bold.ttf'],
            # Polices coréennes (TTF)
            'NotoSansKR': ['NotoSansKR-Regular.ttf'],
            'NotoSansKR-Bold': ['NotoSansKR-Bold.ttf'],
            # Polices chinoises (TTF)
            'NotoSansSC': ['NotoSansSC-Regular.ttf'],
            'NotoSansSC-Bold': ['NotoSansSC-Bold.ttf'],
            # Polices arabes
            'NotoSansArabic': ['NotoSansArabic-Regular.ttf'],
            'NotoSansArabic-Bold': ['NotoSansArabic-Bold.ttf'],
            # Polices hébraïques
            'NotoSansHebrew': ['NotoSansHebrew-Regular.ttf'],
            'NotoSansHebrew-Bold': ['NotoSansHebrew-Bold.ttf'],
            # Polices hindi/devanagari
            'NotoSansDevanagari': ['NotoSansDevanagari-Regular.ttf'],
            'NotoSansDevanagari-Bold': ['NotoSansDevanagari-Bold.ttf'],
        }

        # Register base fonts - essayer chaque chemin possible
        for font_name, font_paths in base_fonts.items():
            font_registered = False
            for font_file in font_paths:
                font_path = os.path.join(fonts_dir, font_file)
                if os.path.exists(font_path):
                    try:
                        pdfmetrics.registerFont(TTFont(font_name, font_path))
                        registered_fonts[font_name] = font_path
                        available_fonts.add(font_name)
                        logging.info(f"Police enregistrée : {font_name} depuis {font_path}")
                        font_registered = True
                        break
                    except Exception as font_error:
                        logging.error(f"Erreur lors de l'enregistrement de la police {font_name}: {font_error}")
            if not font_registered:
                logging.debug(f"Police non disponible : {font_name}")
        
        # Définir les listes de polices avec leurs tailles
        # DejaVu est la police par défaut (européenne), puis les polices spécialisées
        FONT_LISTS = {
            'MAIN': [("DejaVuSans", 11), ("NotoSansThai", 11), ("NotoSansCJKjp", 11), ("NotoSansArabic", 11), ("NotoSansHebrew", 11), ("NotoSansDevanagari", 11)],
            'BOLD': [("DejaVuSans-Bold", 11), ("NotoSansThai-Bold", 11), ("NotoSansCJKjp-Bold", 11), ("NotoSansArabic-Bold", 11), ("NotoSansHebrew-Bold", 11), ("NotoSansDevanagari-Bold", 11)],
            'ITALIC': [("DejaVuSans", 11)],
            'HEADING': [("DejaVuSans-Bold", 16), ("NotoSansThai-Bold", 16), ("NotoSansCJKjp-Bold", 16)],
            'TITLE': [("DejaVuSans-Bold", 28), ("NotoSansThai-Bold", 28), ("NotoSansCJKjp-Bold", 28)],
            'CAPTION': [("DejaVuSans", 9)],
            'DESCRIPTION': [("DejaVuSans", 10), ("NotoSansThai", 10), ("NotoSansCJKjp", 10)]
        }
        
        # Sélectionner les polices disponibles ou utiliser Helvetica comme repli
        MAIN_FONT = ("Helvetica", 11)
        BOLD_FONT = ("Helvetica-Bold", 11)
        ITALIC_FONT = ("Helvetica-Oblique", 11)
        HEADING_FONT = ("Helvetica-Bold", 16)
        TITLE_HEADING_FONT = ("Helvetica-Bold", 28)
        CAPTION_FONT = ("Helvetica-Oblique", 9)
        DESCRIPTION_FONT = ("Helvetica", 10)

        # Override with available fonts if found
        for name, size in FONT_LISTS['MAIN']:
            if name in available_fonts:
                MAIN_FONT = (name, size)
                break
        for name, size in FONT_LISTS['BOLD']:
            if name in available_fonts:
                BOLD_FONT = (name, size)
                break
        for name, size in FONT_LISTS['ITALIC']:
            if name in available_fonts:
                ITALIC_FONT = (name, size)
                break
        for name, size in FONT_LISTS['HEADING']:
            if name in available_fonts:
                HEADING_FONT = (name, size)
                break
        for name, size in FONT_LISTS['TITLE']:
            if name in available_fonts:
                TITLE_HEADING_FONT = (name, size)
                break
        for name, size in FONT_LISTS['CAPTION']:
            if name in available_fonts:
                CAPTION_FONT = (name, size)
                break
        for name, size in FONT_LISTS['DESCRIPTION']:
            if name in available_fonts:
                DESCRIPTION_FONT = (name, size)
                break
    except Exception as e:
        # Log the exception for debugging
        logging.error(f"Erreur d'enregistrement des polices : {e}")
        # Fallback to Helvetica
        MAIN_FONT = ("Helvetica", 11)
        BOLD_FONT = ("Helvetica-Bold", 11)
        ITALIC_FONT = ("Helvetica-Oblique", 11)
        HEADING_FONT = ("Helvetica-Bold", 16)
        TITLE_HEADING_FONT = ("Helvetica-Bold", 28)
        CAPTION_FONT = ("Helvetica-Oblique", 9)
        DESCRIPTION_FONT = ("Helvetica", 10)
    
    # Définir une palette de couleurs (à ajouter après les définitions de police)
    PRIMARY_COLOR = HexColor("#1A3A5F")  # Bleu profond
    SECONDARY_COLOR = HexColor("#E8985E")  # Orange doux
    TERTIARY_COLOR = HexColor("#E0E0E0")  # Gris clair
    BACKGROUND_COLOR = HexColor("#F9F9F9")  # Fond très légèrement grisé
    
    # Minimum space required at bottom of page before forcing a new page
    MIN_SPACE_REQUIRED = 8
    
    # Page margins and spacing
    MARGIN = 20
    PHOTO_SPACING = 8  # Espacement fixe entre les photos (1.5 fois la marge)
    
    def __init__(self, output: str, landscape_mode: bool = False, photos_per_page: int = 2,
                 include_cover: bool = True, skip_missing_photos: bool = True,
                 input_folder: Optional[str] = None, theme_name: str = "Classique",
                 page_format: str = "Letter", cover_image: Optional[str] = None,
                 page_margin: int = 20, photo_spacing: int = 8,
                 line_spacing: float = 1.2, text_alignment: str = "left",
                 print_margins: bool = False, crop_marks: bool = False, book_mode: bool = False,
                 auto_sort: str = "date", smart_mosaic: bool = False, center_images: bool = True,
                 horizontal_alignment: str = "center", vertical_alignment: str = "center",
                 edge_alignment: str = "none", text_columns: int = 1,
                 show_center_lines: bool = False, max_workers: int = 4,
                 auto_titles_enabled: bool = False, auto_titles_template: str = "{Lieu} — {Date}",
                 auto_titles_fallback: str = "{Nom}", auto_titles_clean_indices: bool = True,
                 auto_titles_normalize_dates: bool = True, auto_titles_capitalize: bool = True,
                 # === Lot E : reconciliation IHM <-> PDFGenerator ===
                 # Typographie (effectif : override des tuples FONT correspondants)
                 title_font_size: Optional[int] = None,
                 subtitle_font_size: Optional[int] = None,
                 body_font_size: Optional[int] = None,
                 caption_font_size: Optional[int] = None,
                 # Typographie (expose only : non encore utilises dans le rendu)
                 date_font_size: int = 12,
                 location_font_size: int = 14,
                 comment_font_size: int = 10,
                 paragraph_spacing: int = 10,
                 # Layout (expose only)
                 full_page_photos: bool = False,
                 # Print (effectif : nouvelle methode draw_bleed_marks)
                 bleed_marks: bool = False,
                 # Watermark (effectif : draw_watermark appele dans new_page)
                 watermark_text: str = "",
                 watermark_opacity: float = 0.3,
                 watermark_font_size: int = 36,
                 # Watermark — refonte 2026.7 (effectif)
                 watermark_position: str = "center",   # haut-g/haut-d/centre/bas-g/bas-d
                 watermark_rotation: int = 0,           # -90 a +90 deg
                 watermark_color: str = "#000000",
                 watermark_bold: bool = False,
                 watermark_italic: bool = True,
                 # Photos style — refonte 2026.7 (effectif)
                 photo_border_width: float = 0.0,
                 photo_border_color: str = "#000000",
                 photo_border_radius: float = 0.0,
                 photo_shadow: bool = False,
                 # Contenu (effectif partiel : date_format est utilisable)
                 enable_comments: bool = False,
                 use_folder_names: bool = False,
                 include_toc: bool = False,
                 date_format: str = "%d/%m/%Y",
                 group_by: str = "step",
                 # Qualite / cache (expose only)
                 pdf_quality: str = "high",
                 use_cache: bool = True,
                 cache_quality: int = 85,
                 # === Lot A audit 2026-06 : options reellement appliquees ===
                 show_page_numbers: bool = False,
                 header_text: str = "",
                 footer_text: str = "",
                 cover_h_align: str = "center",
                 cover_v_align: str = "center",
                 cancel_event: Optional[threading.Event] = None) -> None:
        """Initialize the PDF generator.

        Args:
            output: Path to save the generated PDF
            landscape_mode: Whether to use landscape orientation
            photos_per_page: Number of photos per page (1-9)
            include_cover: Whether to include a cover page
            skip_missing_photos: Whether to skip missing photos instead of showing placeholders
            input_folder: Base directory used for resolving relative photo paths
            theme_name: Name of the color theme to use
            page_format: Page format (A3, A4, A5, Letter, Legal)
            cover_image: Path to cover image (optional)
            page_margin: Page margins in mm (default: 20)
            photo_spacing: Spacing between photos in mm (default: 8)
            line_spacing: Line spacing multiplier (default: 1.2)
            text_alignment: Text alignment (left, center, right, justify)
            print_margins: Add print safety margins (default: False)
            crop_marks: Add crop marks (default: False)
            book_mode: Adjust inner margins for book binding (default: False)
            auto_sort: Sort photos by date, location, quality, or none (default: date)
            smart_mosaic: Deprecated, kept for compatibility (layout is always smart)
            center_images: Center images on page (default: True) - legacy, use horizontal/vertical_alignment
            horizontal_alignment: Horizontal alignment (left, center, right) - default: center
            vertical_alignment: Vertical alignment (top, center, bottom) - default: center
            edge_alignment: Edge alignment mode (none, inner, outer) - align photos by their edges
            text_columns: Number of columns for text layout (1, 2, or 3) - default: 1
            show_center_lines: Show center lines for alignment debugging (default: False)
            max_workers: Number of CPU threads for parallel photo analysis (1-16, default: 4)
            auto_titles_enabled: Enable automatic title generation from folder names
            auto_titles_template: Template for auto-generated titles (e.g., "{Lieu} — {Date}")
            auto_titles_fallback: Fallback template when parsing fails
            auto_titles_clean_indices: Remove numeric indices from folder names
            auto_titles_normalize_dates: Normalize date formats in titles
            auto_titles_capitalize: Capitalize words in titles
        """
        # Initialiser le gestionnaire de polices
        self.font_manager = get_font_manager()
        self.font_manager.ensure_base_fonts()

        self.register_japanese_fonts()
        self.filename = output
        self.canvas = None
        self.landscape_mode = landscape_mode
        self.photos_per_page = min(max(photos_per_page, 1), 9)  # Limit to 1-9 photos per page
        self.max_workers = min(max(max_workers, 1), 16)  # Limit to 1-16 threads
        self.include_cover = include_cover
        self.skip_missing_photos = skip_missing_photos
        self.input_folder = Path(input_folder) if input_folder else Path.cwd()
        self.theme_name = theme_name
        self.page_format = page_format
        self.cover_image = Path(cover_image) if cover_image else None

        # Advanced options
        self.MARGIN = page_margin  # Override class constant with instance variable
        self.PHOTO_SPACING = photo_spacing  # Override class constant
        self.line_spacing = line_spacing
        self.text_alignment = text_alignment
        self.print_margins = print_margins
        self.center_images = center_images  # Legacy option
        self.horizontal_alignment = horizontal_alignment  # left, center, right
        self.vertical_alignment = vertical_alignment  # top, center, bottom
        self.edge_alignment = edge_alignment  # none, inner, outer
        self.text_columns = max(1, min(3, text_columns))  # 1, 2, or 3 columns
        self.show_center_lines = show_center_lines  # Show center lines for debugging
        self.crop_marks = crop_marks
        self.book_mode = book_mode
        self.auto_sort = auto_sort
        self.page_number = 0  # Track page numbers for book mode

        # Auto titles settings
        self.auto_titles_enabled = auto_titles_enabled
        self.auto_titles_template = auto_titles_template
        self.auto_titles_fallback = auto_titles_fallback
        self.auto_titles_clean_indices = auto_titles_clean_indices
        self.auto_titles_normalize_dates = auto_titles_normalize_dates
        self.auto_titles_capitalize = auto_titles_capitalize
        self.title_generator = None
        if auto_titles_enabled:
            from ..utils.folder_title_generator import FolderTitleGenerator
            self.title_generator = FolderTitleGenerator(
                template=auto_titles_template,
                fallback_template=auto_titles_fallback,
                clean_indices=auto_titles_clean_indices,
                normalize_dates=auto_titles_normalize_dates,
                capitalize_words=auto_titles_capitalize
            )

        # === Lot E : reconciliation IHM <-> PDFGenerator ===
        # Override des tailles de police IHM si fournies (effectif).
        # Les tuples FONT sont des constantes de classe (nom_police, taille) ;
        # on cree des copies d'instance pour ne pas polluer les autres
        # instances de PDFGenerator.
        if title_font_size is not None:
            self.TITLE_HEADING_FONT = (self.TITLE_HEADING_FONT[0], int(title_font_size))
        if subtitle_font_size is not None:
            self.HEADING_FONT = (self.HEADING_FONT[0], int(subtitle_font_size))
        if body_font_size is not None:
            self.MAIN_FONT = (self.MAIN_FONT[0], int(body_font_size))
            self.BOLD_FONT = (self.BOLD_FONT[0], int(body_font_size))
            self.ITALIC_FONT = (self.ITALIC_FONT[0], int(body_font_size))
        if caption_font_size is not None:
            self.CAPTION_FONT = (self.CAPTION_FONT[0], int(caption_font_size))
            self.DESCRIPTION_FONT = (self.DESCRIPTION_FONT[0], int(caption_font_size))

        # Typographie additionnelle (expose uniquement, pas d'usage actuel
        # dans le rendu - reservee aux evolutions futures).
        self.date_font_size = int(date_font_size)
        self.location_font_size = int(location_font_size)
        self.comment_font_size = int(comment_font_size)
        self.paragraph_spacing = int(paragraph_spacing)
        self.full_page_photos = bool(full_page_photos)

        # Impression : bleed_marks (effectif via draw_bleed_marks).
        self.bleed_marks = bool(bleed_marks)

        # Filigrane — base (effectif via draw_watermark dans new_page).
        self.watermark_text = str(watermark_text or "")
        self.watermark_opacity = max(0.0, min(1.0, float(watermark_opacity)))
        self.watermark_font_size = int(watermark_font_size)
        # Filigrane — options avancees (refonte 2026.7)
        # position : haut-g, haut-d, centre, bas-g, bas-d, ou "center" (compat)
        self.watermark_position = str(watermark_position or "center")
        self.watermark_rotation = max(-90, min(90, int(watermark_rotation)))
        self.watermark_color = str(watermark_color or "#000000")
        self.watermark_bold = bool(watermark_bold)
        self.watermark_italic = bool(watermark_italic)

        # Style photos — TOUTES options effectives (refonte 2026.7).
        # photo_border_width est en pt (reportlab natif). 0 = pas de bordure.
        self.photo_border_width = max(0.0, float(photo_border_width))
        self.photo_border_color = str(photo_border_color or "#000000")
        # radius est en pt aussi, capé pour rester subtil
        self.photo_border_radius = max(0.0, float(photo_border_radius))
        self.photo_shadow = bool(photo_shadow)

        # Contenu : date_format est utilisable depuis les helpers, les
        # autres sont exposes pour usage futur.
        self.enable_comments = bool(enable_comments)
        self.use_folder_names = bool(use_folder_names)
        self.include_toc = bool(include_toc)
        self.date_format = str(date_format or "%d/%m/%Y")
        self.group_by = str(group_by or "step")

        # Qualite / cache : exposes uniquement (pas d'integration moteur).
        self.pdf_quality = str(pdf_quality)
        self.use_cache = bool(use_cache)
        self.cache_quality = max(50, min(100, int(cache_quality)))

        # === Lot A audit : extras de page (effectifs via draw_page_extras) ===
        self.show_page_numbers = bool(show_page_numbers)
        self.header_text = str(header_text or "")
        self.footer_text = str(footer_text or "")
        # Alignement dedie de la photo de couverture (page 1)
        self.cover_h_align = str(cover_h_align or "center")
        self.cover_v_align = str(cover_v_align or "center")
        # Annulation cooperative : testee entre chaque etape et chaque page
        # de photos (voir _check_cancelled).
        self.cancel_event = cancel_event

        # Import settings to get page formats
        from ..config.settings import Settings
        from ..config.themes import get_theme

        # Set page size based on format and orientation
        page_formats = Settings.PAGE_FORMATS
        base_size = page_formats.get(page_format, letter)
        self.pagesize = landscape(base_size) if landscape_mode else base_size
        self.width, self.height = self.pagesize
        self.y_position = self.height - self.MARGIN

        # Load theme colors
        self.theme = get_theme(theme_name)

        # Apply theme colors
        self.PRIMARY_COLOR = HexColor(self.theme.get('primary_color', '#1A3A5F'))
        self.SECONDARY_COLOR = HexColor(self.theme.get('secondary_color', '#E8E8E8'))
        self.TERTIARY_COLOR = HexColor(self.theme.get('accent_color', '#C9A961'))
        self.BACKGROUND_COLOR = HexColor(self.theme.get('background_color', '#FFFFFF'))
        self.TEXT_COLOR = HexColor(self.theme.get('text_color', '#2C2C2C'))
        
        # Photo placement configurations based on photos_per_page
        self.photo_layouts = {
            4: [(0, 0.5, 0.5, 0.5), (0.5, 0.5, 0.5, 0.5), (0, 0, 0.5, 0.5), (0.5, 0, 0.5, 0.5)],  # 2x2 grid
            3: [(0, 0.5, 1.0, 0.5), (0, 0, 0.5, 0.5), (0.5, 0, 0.5, 0.5)],  # 1 large top, 2 small bottom
            2: [(0, 0.5, 1.0, 0.5), (0, 0, 1.0, 0.5)],  # Two photos stacked vertically
            1: [(0, 0, 1.0, 1.0)]  # Single photo takes full page
        }
        
        # Set up logging
        self.logger = logging.getLogger(__name__)
        if not self.logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
            handler.setFormatter(formatter)
            self.logger.addHandler(handler)
            self.logger.setLevel(logging.INFO)

    def contains_thai(self, text: str) -> bool:
        """Détecte si le texte contient des caractères thaïs."""
        return any(0x0E00 <= ord(c) <= 0x0E7F for c in text)

    def contains_japanese(self, text: str) -> bool:
        """Détecte si le texte contient des caractères japonais."""
        return any((0x3040 <= ord(c) <= 0x309F) or  # Hiragana
                (0x30A0 <= ord(c) <= 0x30FF) or      # Katakana
                (0x4E00 <= ord(c) <= 0x9FFF) for c in text)  # Kanji (CJK Unified)

    def contains_javanese(self, text: str) -> bool:
        """Détecte si le texte contient des caractères javanais (utilisés en Indonésie)."""
        return any(0xA980 <= ord(c) <= 0xA9DF for c in text)  # Javanese block

    def contains_indonesian(self, text: str) -> bool:
        """Détecte si le texte contient des mots indonésiens courants."""
        # Mots indonésiens/malais courants pour la détection
        indonesian_words = [
            'dan', 'yang', 'di', 'ke', 'dari', 'untuk', 'dengan', 'ini', 'itu',
            'adalah', 'pada', 'tidak', 'juga', 'akan', 'atau', 'ada', 'bisa',
            'sudah', 'saya', 'kami', 'mereka', 'kita', 'anda', 'dia', 'nya',
            'sangat', 'lebih', 'banyak', 'seperti', 'hanya', 'antara', 'setelah',
            'karena', 'sebelum', 'dapat', 'harus', 'jadi', 'saat', 'waktu',
            'tempat', 'pulau', 'pantai', 'gunung', 'kota', 'desa', 'jalan',
            'bali', 'jakarta', 'jawa', 'sumatra', 'lombok', 'flores', 'komodo'
        ]
        text_lower = text.lower()
        # Compter le nombre de mots indonésiens trouvés
        matches = sum(1 for word in indonesian_words if f' {word} ' in f' {text_lower} ')
        # Si plus de 2 mots indonésiens sont trouvés, c'est probablement de l'indonésien
        return matches >= 2

    def contains_special_chars(self, text: str) -> dict:
        """Détecte tous les systèmes d'écriture spéciaux dans le texte."""
        return {
            'thai': self.contains_thai(text),
            'japanese': self.contains_japanese(text),
            'javanese': self.contains_javanese(text),
            'indonesian': self.contains_indonesian(text)
        }

    def _collect_all_text(self, trip: Trip) -> str:
        """Collecte tout le texte d'un voyage pour la détection de langue."""
        texts = [trip.name]

        for step in trip.steps:
            texts.append(step.name)
            texts.append(step.location.name)
            texts.append(step.location.country)
            if step.description:
                texts.append(step.description)
            for comment in step.comments:
                texts.append(comment.text)

        return ' '.join(texts)

    def resolve_photo_path(self, photo_path: Union[Path, str]) -> Path:
        """Résout le chemin de la photo vers un chemin absolu.
        
        Args:
            photo_path: Chemin relatif ou absolu de la photo
            
        Returns:
            Chemin absolu vers la photo
        """
        if isinstance(photo_path, str):
            # Si c'est une URL, extraire le nom du fichier
            if photo_path.startswith(('http://', 'https://')):
                # Extraire l'UUID de l'URL (dernière partie après le dernier underscore)
                parts = photo_path.split('_')
                if len(parts) > 1:
                    uuid = parts[-1]
                    # Nettoyer l'UUID des éventuelles extensions
                    uuid = uuid.split('.')[0]
                    # Construire le nom du fichier local
                    local_filename = f"{uuid}.jpg"
                    path = Path(local_filename)
                else:
                    path = Path(photo_path.split('/')[-1])
            else:
                path = Path(photo_path)
        else:
            path = photo_path
            
        # Essayer plusieurs stratégies de résolution
        possible_paths = [
            path,  # Chemin original
            self.input_folder / path,  # Relatif au dossier d'entrée
            Path.cwd() / path,  # Relatif au dossier courant
            # Essayer avec le nom du fichier seul
            self.input_folder / path.name,
            # Chercher dans un sous-dossier 'photos'
            self.input_folder / "photos" / path.name,
            # Chercher dans le dossier photos avec l'UUID
            self.input_folder / "photos" / f"{path.stem}.jpg",
            # Chercher directement avec l'UUID
            self.input_folder / f"{path.stem}.jpg"
        ]
        
        for possible_path in possible_paths:
            if possible_path.exists():
                self.logger.info(f"Photo trouvée: {possible_path}")
                return possible_path
            
        self.logger.warning(f"Photo non trouvée: {photo_path}")
        self.logger.info(f"Chemins essayés: {[str(p) for p in possible_paths]}")
        return path

    def generate_pdf(self, trip: Trip, log_callback=None) -> None:
        """Generate PDF for trip.

        Args:
            trip: Trip object to generate PDF for
            log_callback: Optional callback for logging messages (used for font download progress)
        """
        self.doc = Canvas(self.filename, pagesize=self.pagesize)
        self.y = self.height - self.MARGIN

        # Collecter tout le texte pour détecter les langues
        all_text = self._collect_all_text(trip)

        # Télécharger automatiquement les polices nécessaires pour les langues détectées
        detected_langs = self.font_manager.detect_languages(all_text)
        if detected_langs:
            self.logger.info(f"Langues détectées: {detected_langs}")
            for lang in detected_langs:
                if lang in LANGUAGE_FONTS:
                    if log_callback:
                        log_callback(f"Verification des polices pour {lang}...")
                    self.font_manager.ensure_language_fonts(lang, callback=log_callback)

        # Re-enregistrer les polices après téléchargement
        self.register_japanese_fonts()

        # Detect language once for the entire document
        self.global_fonts = self.detect_language_in_trip(trip)

        if self.include_cover:
            self.generate_front_cover(trip)

        for step in trip.steps:
            self._check_cancelled()
            self.generate_step_pages(step)

        # Ajouter deux pages de couverture finales
        self.generate_back_cover(trip)
        self.new_page()  # Page blanche supplémentaire

        self.doc.save()

    def _check_cancelled(self) -> None:
        """Leve GenerationCancelled si l'annulation a ete demandee (Lot A)."""
        if self.cancel_event is not None and self.cancel_event.is_set():
            raise GenerationCancelled("Generation annulee par l'utilisateur")

    def generate_front_cover(self, trip: Trip) -> None:
        """Generate a front cover page with trip photo."""
        self.new_page()

        # Utiliser les polices globales détectées si disponibles
        title_font = self.global_fonts['TITLE'] if hasattr(self, 'global_fonts') else self.TITLE_HEADING_FONT
        main_font = self.global_fonts['MAIN'] if hasattr(self, 'global_fonts') else self.MAIN_FONT

        # Titre du voyage - utilise le nom du voyage au lieu d'un texte codé en dur
        self.doc.setFont(*title_font)
        title_text = self.filter_supported_chars(trip.name, title_font[0])
        title_width = self.doc.stringWidth(title_text, title_font[0], title_font[1])
        self.doc.drawString((self.width - title_width) / 2, self.height - 100, title_text)

        # Dates du voyage
        self.doc.setFont(*main_font)
        y_pos = self.height - 150

        # Formater les dates selon le format choisi par l'utilisateur (B-02)
        start_date = trip.start_date.strftime(self.date_format)
        end_date = trip.end_date.strftime(self.date_format)

        date_text = self.filter_supported_chars(f"{start_date} - {end_date}", main_font[0])
        date_width = self.doc.stringWidth(date_text, main_font[0], main_font[1])
        self.doc.drawString((self.width - date_width) / 2, y_pos, date_text)
        
        # Photo de couverture
        cover_photo_path = None

        # 1. Utiliser l'image de couverture spécifiée par l'utilisateur si fournie
        if self.cover_image and self.cover_image.exists():
            cover_photo_path = self.cover_image
            self.logger.info(f"Image de couverture personnalisée spécifiée: {cover_photo_path}")

        # 2. Sinon, chercher une image personnalisée nommée "couverture.*" dans le dossier source
        elif hasattr(self, 'input_folder') and self.input_folder:
            for ext in ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.heic', '.heif', '.nef', '.cr2', '.arw', '.dng']:
                possible_path = self.input_folder / f"couverture{ext}"
                if possible_path.exists():
                    cover_photo_path = possible_path
                    self.logger.info(f"Image de couverture personnalisée trouvée: {possible_path}")
                    break

        # 3. Si aucune image personnalisée n'est trouvée, utiliser l'image par défaut du voyage
        if cover_photo_path is None and trip.cover_photo_path:
            cover_photo_path = self.resolve_photo_path(trip.cover_photo_path)
        
        # 4. Afficher l'image (personnalisée ou par défaut)
        if cover_photo_path and cover_photo_path.exists():
            try:
                # Utiliser open_image pour supporter RAW/HEIC
                img = self.open_image(cover_photo_path)
                img_width, img_height = img.size
                img.close()

                # Calculer les dimensions pour l'image en respectant les marges
                max_width = self.width - (2 * self.MARGIN)
                max_height = self.height - (2 * self.MARGIN) - 200  # Espace pour titre et dates

                # Calculer le ratio pour conserver les proportions
                ratio = min(max_width / img_width, max_height / img_height)
                new_width = img_width * ratio
                new_height = img_height * ratio

                # Position selon l'alignement dedie couverture (B-01, Lot A) :
                # zone utile = page moins marges, moins 200 pt reserves en haut
                # pour le titre et les dates.
                zone_top = self.height - self.MARGIN - 200
                zone_bottom = self.MARGIN
                zone_h = zone_top - zone_bottom

                if self.cover_h_align == "left":
                    x = self.MARGIN
                elif self.cover_h_align == "right":
                    x = self.width - self.MARGIN - new_width
                else:  # center
                    x = (self.width - new_width) / 2

                if self.cover_v_align == "top":
                    y = zone_top - new_height
                elif self.cover_v_align == "bottom":
                    y = zone_bottom
                else:  # center
                    y = zone_bottom + (zone_h - new_height) / 2

                # S'assurer que l'image ne dépasse pas les marges
                if x < self.MARGIN:
                    x = self.MARGIN
                if y < self.MARGIN:
                    y = self.MARGIN

                # Obtenir le chemin compatible (converti si RAW)
                image_path = self.get_supported_image_path(cover_photo_path)
                self.doc.drawImage(
                    image_path,
                    x, y,
                    width=new_width,
                    height=new_height,
                    preserveAspectRatio=True
                )
            except Exception as e:
                self.logger.error(f"❌ Erreur lors du chargement de la photo de couverture: {e}")

    def generate_back_cover(self, trip: Trip) -> None:
        """Generate blank pages at the end of the book."""
        # Ajouter deux pages blanches avant la dernière de couverture
        self.new_page()  # Première page blanche
        self.new_page()  # Deuxième page blanche
        
        # Dernière page blanche
        self.new_page()

    def generate_step_pages(self, step: Step) -> None:
        """Generate pages for a step with left-aligned content while maintaining vertical centering."""
        self.new_page()

        # Calculer la largeur de contenu optimale (80% de la largeur de page)
        content_width = self.width - (4 * self.MARGIN)
        left_margin = 2 * self.MARGIN

        # Ajouter une marge supplémentaire en haut de la page avant le titre
        self.y_position -= 2 * self.MARGIN

        # Vérifier s'il y a assez d'espace
        if not self.check_space(45):
            self.new_page()

        # Formater la date selon le format choisi par l'utilisateur (B-02)
        formatted_date = step.date.strftime(self.date_format)

        # Use global fonts instead of per-element detection
        title_font = self.global_fonts['HEADING'] if hasattr(self, 'global_fonts') else self.HEADING_FONT

        # Générer le titre automatiquement si activé
        if self.auto_titles_enabled and self.title_generator:
            # Utiliser le nom de l'étape comme base pour l'analyse
            auto_title = self.title_generator.generate_title(step.name)
            title_text = auto_title if auto_title else f"{step.name} - {formatted_date}"
        else:
            # Title with appropriate font
            title_text = f"{step.name} - {formatted_date}"
        self.doc.setFont(*title_font)
        self.doc.drawString(left_margin, self.y_position, title_text)
        self.y_position -= 25
        
        # Location with appropriate font
        location_text = f"{step.location.name}, {step.location.country}"
        location_font = self.global_fonts['BOLD'] if hasattr(self, 'global_fonts') else self.BOLD_FONT
        self.doc.setFont(*location_font)
        self.doc.drawString(left_margin, self.y_position, location_text)
        self.y_position -= 25
        
        # Description with appropriate font
        if step.description:
            # Pass the global font information
            desc_font = self.global_fonts['DESCRIPTION'] if hasattr(self, 'global_fonts') else self.DESCRIPTION_FONT
            self.left_aligned_long_text(
                step.description, 
                is_description=True, 
                left_margin=left_margin,
                content_width=content_width,
                custom_font=desc_font
            )
        
        # Comments alignés à gauche — seulement si l'option est activee (B-02)
        if step.comments and self.enable_comments:
            # Titre des commentaires aligné à gauche
            self.doc.setFont(*title_font)
            self.doc.drawString(left_margin, self.y_position, "Commentaires")
            self.y_position -= 25
            
            for comment in step.comments:
                # Display commenter name with bold font
                comment_name_font = self.global_fonts['BOLD'] if hasattr(self, 'global_fonts') else self.BOLD_FONT
                self.left_aligned_long_text(
                    f"{comment.follower.name}:", 
                    bold=True, 
                    left_margin=left_margin,
                    content_width=content_width,
                    custom_font=comment_name_font
                )
                
                # Display comment text with main font
                comment_text_font = self.global_fonts['MAIN'] if hasattr(self, 'global_fonts') else self.MAIN_FONT
                self.left_aligned_long_text(
                    comment.text, 
                    left_margin=left_margin,
                    content_width=content_width,
                    custom_font=comment_text_font
                )
        
        # Photos
        if step.photos:
            step_info = {
                "name": step.name,
                "date": formatted_date,
                "location": f"{step.location.name}, {step.location.country}"
            }
            self.generate_step_photo_pages(step.photos, {"step": step_info})
            
    def calculate_alignment_position(self, content_width: float, content_height: float,
                                       usable_width: float, usable_height: float,
                                       margin: float) -> Tuple[float, float]:
        """Calculate position based on horizontal and vertical alignment settings.

        Args:
            content_width: Width of the content to position
            content_height: Height of the content to position
            usable_width: Available width for positioning
            usable_height: Available height for positioning
            margin: Page margin

        Returns:
            Tuple (x_pos, y_pos) for the content's bottom-left corner
        """
        # Calculate horizontal position
        if self.horizontal_alignment == "left":
            x_pos = margin
        elif self.horizontal_alignment == "right":
            x_pos = self.width - margin - content_width
        else:  # center (default)
            x_pos = (self.width - content_width) / 2

        # Calculate vertical position (y is from bottom in PDF coordinates)
        if self.vertical_alignment == "top":
            y_pos = self.height - margin - content_height
        elif self.vertical_alignment == "bottom":
            y_pos = margin
        else:  # center (default)
            y_pos = (self.height - content_height) / 2

        return x_pos, y_pos

    def calculate_edge_aligned_positions(self, photos_dimensions: List[Tuple[float, float]],
                                          margin: float, spacing: float) -> List[Tuple[float, float]]:
        """Calculate positions for multiple photos with edge alignment (inner edges aligned).

        For 2 photos side by side: inner edges align on vertical center line
        For 2 photos stacked: inner edges align on horizontal center line

        Args:
            photos_dimensions: List of (width, height) for each photo
            margin: Page margin
            spacing: Spacing between photos

        Returns:
            List of (x_pos, y_pos) for each photo
        """
        positions = []
        num_photos = len(photos_dimensions)

        if num_photos == 0:
            return positions

        page_center_x = self.width / 2
        page_center_y = self.height / 2
        half_spacing = spacing / 2

        if num_photos == 1:
            # Single photo: center it
            w, h = photos_dimensions[0]
            x = page_center_x - w / 2
            y = page_center_y - h / 2
            positions.append((x, y))

        elif num_photos == 2:
            w1, h1 = photos_dimensions[0]
            w2, h2 = photos_dimensions[1]

            # Check if photos are arranged horizontally (side by side) or vertically (stacked)
            total_width_horizontal = w1 + w2 + spacing
            total_height_vertical = h1 + h2 + spacing

            # Determine arrangement based on aspect ratios - landscape photos side by side, portrait stacked
            avg_aspect = (w1/h1 + w2/h2) / 2

            if avg_aspect >= 1:  # Landscape orientation - side by side
                # Inner edges meet at center with spacing
                # Photo 1: right edge at center - half_spacing
                # Photo 2: left edge at center + half_spacing
                x1 = page_center_x - half_spacing - w1
                x2 = page_center_x + half_spacing

                # Vertically center both photos, aligning their inner (closest to center) edges
                max_height = max(h1, h2)

                if self.edge_alignment == "inner":
                    # Align bottom edges (inner horizontal edge toward center)
                    y1 = page_center_y - h1 / 2
                    y2 = page_center_y - h2 / 2
                else:
                    # Default: center each photo vertically
                    y1 = page_center_y - h1 / 2
                    y2 = page_center_y - h2 / 2

                positions.append((x1, y1))
                positions.append((x2, y2))

            else:  # Portrait orientation - stack vertically
                # Inner edges meet at center with spacing
                # Photo 1 (top): bottom edge at center + half_spacing
                # Photo 2 (bottom): top edge at center - half_spacing
                y1 = page_center_y + half_spacing
                y2 = page_center_y - half_spacing - h2

                # Horizontally center both
                x1 = page_center_x - w1 / 2
                x2 = page_center_x - w2 / 2

                positions.append((x1, y1))
                positions.append((x2, y2))

        elif num_photos == 3:
            # Three photos: arrange based on orientations
            widths = [d[0] for d in photos_dimensions]
            heights = [d[1] for d in photos_dimensions]

            total_width = sum(widths) + (num_photos - 1) * spacing
            max_height = max(heights)

            # Start from left, centered horizontally
            start_x = page_center_x - total_width / 2
            x_pos = start_x

            for i, (w, h) in enumerate(photos_dimensions):
                # Align inner edges: photos on left align right edge, photos on right align left edge
                if self.edge_alignment == "inner":
                    # Bottom edges aligned on horizontal center
                    y = page_center_y - h / 2
                else:
                    y = page_center_y - h / 2

                positions.append((x_pos, y))
                x_pos += w + spacing

        elif num_photos == 4:
            # 2x2 grid with inner edges aligned to center
            w1, h1 = photos_dimensions[0]
            w2, h2 = photos_dimensions[1]
            w3, h3 = photos_dimensions[2]
            w4, h4 = photos_dimensions[3]

            # Top row
            row1_height = max(h1, h2)
            # Bottom row
            row2_height = max(h3, h4)

            # Inner edges at center
            x1 = page_center_x - half_spacing - w1
            x2 = page_center_x + half_spacing
            x3 = page_center_x - half_spacing - w3
            x4 = page_center_x + half_spacing

            y1 = page_center_y + half_spacing
            y2 = page_center_y + half_spacing
            y3 = page_center_y - half_spacing - h3
            y4 = page_center_y - half_spacing - h4

            positions = [(x1, y1), (x2, y2), (x3, y3), (x4, y4)]

        else:
            # Fallback: simple grid layout
            for i, (w, h) in enumerate(photos_dimensions):
                x = margin + (i % 3) * (w + spacing)
                y = self.height - margin - h - (i // 3) * (h + spacing)
                positions.append((x, y))

        return positions

    def draw_center_lines(self):
        """Draw center lines on the page for debugging/alignment visualization."""
        if not getattr(self, 'show_center_lines', False):
            return

        # Vérifier que le canvas existe (stocké dans self.doc)
        if not hasattr(self, 'doc') or self.doc is None:
            return

        # Save state
        self.doc.saveState()

        # Set line style - thin gray dashed line
        self.doc.setStrokeColor(HexColor("#CCCCCC"))
        self.doc.setLineWidth(0.5)
        self.doc.setDash(3, 3)

        # Vertical center line
        center_x = self.width / 2
        self.doc.line(center_x, 0, center_x, self.height)

        # Horizontal center line
        center_y = self.height / 2
        self.doc.line(0, center_y, self.width, center_y)

        # Restore state
        self.doc.restoreState()

    def _generate_grid_page(self, photos_with_info: List[Tuple[Path, float, bool]],
                            margin: float, spacing: float,
                            usable_width: float, usable_height: float) -> None:
        """Génère une page avec photos en grille - méthode universelle.

        Algorithme:
        1. Déterminer le nombre optimal de colonnes/lignes
        2. Calculer une hauteur uniforme pour toutes les photos
        3. Calculer la largeur de chaque photo selon son ratio
        4. Vérifier que la largeur totale tient dans la page, sinon réduire
        5. Appliquer le centrage horizontal/vertical selon les options utilisateur
        """
        num_photos = len(photos_with_info)
        if num_photos == 0:
            return

        # === ÉTAPE 1: Déterminer la grille optimale ===
        cols, rows = self._calculate_optimal_grid(num_photos)

        # === ÉTAPE 2: Calculer la hauteur uniforme pour toutes les photos ===
        # Hauteur disponible = zone utilisable - espacements entre lignes
        available_height = usable_height - (rows - 1) * spacing
        row_height = available_height / rows

        # === ÉTAPE 3: Calculer les dimensions de chaque photo ===
        # Organiser les photos par lignes
        photo_rows = []
        for row_idx in range(rows):
            start_idx = row_idx * cols
            end_idx = min(start_idx + cols, num_photos)
            row_photos = photos_with_info[start_idx:end_idx]
            photo_rows.append(row_photos)

        # Calculer les largeurs pour chaque ligne en préservant les ratios
        all_row_data = []  # Liste de listes: [[(path, w, h), ...], ...]

        for row_photos in photo_rows:
            row_data = []
            for photo_path, aspect_ratio, is_landscape in row_photos:
                # Largeur basée sur la hauteur uniforme et le ratio
                photo_h = row_height
                photo_w = photo_h * aspect_ratio
                row_data.append([photo_path, photo_w, photo_h, aspect_ratio])
            all_row_data.append(row_data)

        # === ÉTAPE 4: Vérifier et ajuster si la largeur dépasse ===
        # Trouver le facteur d'échelle minimal nécessaire pour que toutes les lignes tiennent
        scale_factor = 1.0

        for row_data in all_row_data:
            if not row_data:
                continue
            # Largeur totale de la ligne = somme des largeurs + espacements
            total_row_width = sum(item[1] for item in row_data) + (len(row_data) - 1) * spacing

            if total_row_width > usable_width:
                # Calculer le facteur nécessaire pour cette ligne
                needed_scale = usable_width / total_row_width
                scale_factor = min(scale_factor, needed_scale)

        # Appliquer le facteur d'échelle (avec une marge de sécurité de 2%)
        scale_factor = scale_factor * 0.98  # Marge de sécurité
        scale_factor = max(0.3, scale_factor)  # Minimum 30%

        # Recalculer les dimensions avec ce facteur si nécessaire
        if scale_factor < 1.0:
            for row_data in all_row_data:
                for item in row_data:
                    item[2] = row_height * scale_factor  # nouvelle hauteur
                    item[1] = item[2] * item[3]  # nouvelle largeur

        # === ÉTAPE 5: Calculer les positions avec centrage ===
        photo_data = []  # [(path, x, y, w, h), ...]

        # Calculer la hauteur totale réelle de la mosaïque
        actual_row_height = row_height * scale_factor
        total_mosaic_height = rows * actual_row_height + (rows - 1) * spacing

        # Position Y de départ selon l'alignement vertical
        if self.vertical_alignment == "top":
            start_y = self.height - margin
        elif self.vertical_alignment == "bottom":
            start_y = margin + total_mosaic_height
        else:  # center
            start_y = self.height / 2 + total_mosaic_height / 2

        # Parcourir chaque ligne
        current_y = start_y

        for row_idx, row_data in enumerate(all_row_data):
            if not row_data:
                continue

            # Calculer la largeur totale de cette ligne
            total_row_width = sum(item[1] for item in row_data) + (len(row_data) - 1) * spacing

            # Position X de départ selon l'alignement horizontal
            if self.horizontal_alignment == "left":
                start_x = margin
            elif self.horizontal_alignment == "right":
                start_x = self.width - margin - total_row_width
            else:  # center
                start_x = (self.width - total_row_width) / 2

            # Placer chaque photo de la ligne
            current_x = start_x
            for photo_path, photo_w, photo_h, _ in row_data:
                # Position Y: haut de la ligne moins la hauteur (PDF: origine en bas)
                photo_y = current_y - photo_h
                photo_data.append((photo_path, current_x, photo_y, photo_w, photo_h))
                current_x += photo_w + spacing

            # Passer à la ligne suivante
            current_y -= actual_row_height + spacing

        # === ÉTAPE 6: Appliquer l'alignement inner si activé ===
        if self.edge_alignment == "inner" and num_photos >= 2:
            photo_data = self._apply_inner_alignment_v2(photo_data, cols, rows, spacing)

        # Dessiner toutes les photos
        for photo_path, x, y, w, h in photo_data:
            self.photo_with_position(photo_path, x, y, w, h)

    def _calculate_optimal_grid(self, num_photos: int) -> Tuple[int, int]:
        """Calcule le nombre optimal de colonnes et lignes pour N photos."""
        if num_photos == 1:
            return (1, 1)
        elif num_photos == 2:
            return (2, 1)
        elif num_photos == 3:
            return (3, 1)
        elif num_photos == 4:
            return (2, 2)
        elif num_photos == 5:
            return (3, 2)  # 3 + 2
        elif num_photos == 6:
            return (3, 2)
        elif num_photos == 7:
            return (4, 2)  # 4 + 3
        elif num_photos == 8:
            return (4, 2)
        elif num_photos == 9:
            return (3, 3)
        elif num_photos == 10:
            return (5, 2)
        else:
            # Pour plus de 10 photos, calculer dynamiquement
            cols = min(5, math.ceil(math.sqrt(num_photos)))
            rows = math.ceil(num_photos / cols)
            return (cols, rows)

    def _apply_inner_alignment_v2(self, photo_data: List[Tuple], cols: int, rows: int,
                                   spacing: float) -> List[Tuple]:
        """Applique l'alignement inner v2 - bords intérieurs alignés au centre de la page."""
        if not photo_data or len(photo_data) < 2:
            return photo_data

        page_center_x = self.width / 2
        page_center_y = self.height / 2
        half_spacing = spacing / 2

        # Réorganiser les données par position dans la grille
        new_data = []

        for i, (photo_path, orig_x, orig_y, w, h) in enumerate(photo_data):
            row = i // cols
            col = i % cols

            # Calculer la nouvelle position X
            if cols == 1:
                x = page_center_x - w / 2
            elif cols == 2:
                if col == 0:
                    x = page_center_x - half_spacing - w
                else:
                    x = page_center_x + half_spacing
            else:
                # Pour 3+ colonnes: centrer la colonne du milieu
                center_col = cols // 2
                if col < center_col:
                    x = page_center_x - half_spacing - w - (center_col - 1 - col) * (w + spacing)
                elif col == center_col and cols % 2 == 1:
                    x = page_center_x - w / 2
                else:
                    offset_from_center = col - center_col if cols % 2 == 1 else col - center_col
                    x = page_center_x + half_spacing + (offset_from_center - (0 if cols % 2 == 1 else 0)) * (w + spacing)

            # Calculer la nouvelle position Y
            if rows == 1:
                y = page_center_y - h / 2
            elif rows == 2:
                if row == 0:
                    y = page_center_y + half_spacing
                else:
                    y = page_center_y - half_spacing - h
            else:
                center_row = rows // 2
                if row < center_row:
                    y = page_center_y + half_spacing + (center_row - 1 - row) * (h + spacing)
                elif row == center_row and rows % 2 == 1:
                    y = page_center_y - h / 2
                else:
                    y = page_center_y - half_spacing - h - (row - center_row - (0 if rows % 2 == 1 else 0)) * (h + spacing)

            new_data.append((photo_path, x, y, w, h))

        return new_data

    def _apply_inner_alignment(self, photo_data: List[Tuple], cols: int, rows: int,
                                spacing: float, center_x: float, center_y: float) -> List[Tuple]:
        """Applique l'alignement inner (bords intérieurs alignés au centre)."""
        if not photo_data:
            return photo_data

        half_spacing = spacing / 2
        new_data = []

        for i, (photo_path, _, _, w, h) in enumerate(photo_data):
            row = i // cols
            col = i % cols

            # Position X : aligner les bords intérieurs au centre vertical
            if cols == 1:
                x = center_x - w / 2
            elif col < cols / 2:
                # Colonne de gauche : bord droit vers le centre
                x = center_x - half_spacing - w - (cols // 2 - 1 - col) * (w + spacing)
                if cols == 2:
                    x = center_x - half_spacing - w
            else:
                # Colonne de droite : bord gauche vers le centre
                x = center_x + half_spacing + (col - cols // 2) * (w + spacing)
                if cols == 2:
                    x = center_x + half_spacing

            # Position Y : aligner les bords intérieurs au centre horizontal
            if rows == 1:
                y = center_y - h / 2
            elif row < rows / 2:
                # Rangée du haut : bord bas vers le centre
                y = center_y + half_spacing + (rows // 2 - 1 - row) * (h + spacing)
                if rows == 2:
                    y = center_y + half_spacing
            else:
                # Rangée du bas : bord haut vers le centre
                y = center_y - half_spacing - h - (row - rows // 2) * (h + spacing)
                if rows == 2:
                    y = center_y - half_spacing - h

            new_data.append((photo_path, x, y, w, h))

        return new_data

    def _apply_global_alignment(self, photo_data: List[Tuple], margin: float,
                                 usable_width: float, usable_height: float) -> List[Tuple]:
        """Applique l'alignement global (gauche/centre/droite, haut/centre/bas)."""
        if not photo_data:
            return photo_data

        # Calculer le bounding box de toutes les photos
        min_x = min(x for _, x, _, _, _ in photo_data)
        max_x = max(x + w for _, x, _, w, _ in photo_data)
        min_y = min(y for _, _, y, _, _ in photo_data)
        max_y = max(y + h for _, _, y, _, h in photo_data)

        content_width = max_x - min_x
        content_height = max_y - min_y

        # Calculer le décalage selon l'alignement horizontal
        if self.horizontal_alignment == "left":
            offset_x = margin - min_x
        elif self.horizontal_alignment == "right":
            offset_x = (self.width - margin - content_width) - min_x
        else:  # center
            offset_x = (self.width - content_width) / 2 - min_x

        # Calculer le décalage selon l'alignement vertical
        if self.vertical_alignment == "top":
            offset_y = (self.height - margin - content_height) - min_y
        elif self.vertical_alignment == "bottom":
            offset_y = margin - min_y
        else:  # center
            offset_y = (self.height - content_height) / 2 - min_y

        # Appliquer le décalage
        return [(path, x + offset_x, y + offset_y, w, h) for path, x, y, w, h in photo_data]

    def _generate_edge_aligned_page(self, photos_with_info: List[Tuple[Path, float, bool]],
                                     margin: float, spacing: float,
                                     usable_width: float, usable_height: float) -> None:
        """Génère une page avec alignement des bords internes (inner edge alignment).

        Les bords intérieurs des photos (les plus proches du centre de la page) sont alignés
        pour créer une disposition homogène.
        """
        num_photos = len(photos_with_info)
        page_center_x = self.width / 2
        page_center_y = self.height / 2
        half_spacing = spacing / 2

        # Déterminer la disposition en grille
        if num_photos <= 2:
            cols = num_photos
            rows = 1
        elif num_photos <= 4:
            cols = 2
            rows = 2
        elif num_photos <= 6:
            cols = 3
            rows = 2
        elif num_photos <= 9:
            cols = 3
            rows = 3
        else:
            cols = 4
            rows = (num_photos + 3) // 4

        # Calculer les dimensions de cellule avec espacement
        cell_width = (usable_width - (cols - 1) * spacing) / cols
        cell_height = (usable_height - (rows - 1) * spacing) / rows

        # Calculer les dimensions optimales pour chaque photo
        dimensions = []
        for photo_path, aspect_ratio, is_landscape in photos_with_info:
            # Adapter la taille à la cellule tout en préservant le ratio
            if aspect_ratio > cell_width / cell_height:
                # Contrainte par la largeur
                w = cell_width * 0.95
                h = w / aspect_ratio
            else:
                # Contrainte par la hauteur
                h = cell_height * 0.95
                w = h * aspect_ratio
            dimensions.append((w, h))

        # Calculer les positions avec alignement des bords internes
        if num_photos == 2:
            w1, h1 = dimensions[0]
            w2, h2 = dimensions[1]

            # Photos côte à côte avec bords internes alignés au centre
            x1 = page_center_x - half_spacing - w1
            x2 = page_center_x + half_spacing

            # Verticalement centrées
            y1 = page_center_y - h1 / 2
            y2 = page_center_y - h2 / 2

            self.photo_with_position(photos_with_info[0][0], x1, y1, w1, h1)
            self.photo_with_position(photos_with_info[1][0], x2, y2, w2, h2)

        elif num_photos == 3:
            # 3 photos en ligne
            total_width = sum(d[0] for d in dimensions) + 2 * spacing
            start_x = page_center_x - total_width / 2
            x_pos = start_x

            for i, ((photo_path, aspect_ratio, is_landscape), (w, h)) in enumerate(zip(photos_with_info, dimensions)):
                y = page_center_y - h / 2
                self.photo_with_position(photo_path, x_pos, y, w, h)
                x_pos += w + spacing

        elif num_photos == 4:
            # Grille 2x2 avec bords internes alignés au centre
            w1, h1 = dimensions[0]
            w2, h2 = dimensions[1]
            w3, h3 = dimensions[2]
            w4, h4 = dimensions[3]

            # Positions X : bords internes au centre vertical
            x1 = page_center_x - half_spacing - w1
            x2 = page_center_x + half_spacing
            x3 = page_center_x - half_spacing - w3
            x4 = page_center_x + half_spacing

            # Positions Y : bords internes au centre horizontal
            y1 = page_center_y + half_spacing
            y2 = page_center_y + half_spacing
            y3 = page_center_y - half_spacing - h3
            y4 = page_center_y - half_spacing - h4

            self.photo_with_position(photos_with_info[0][0], x1, y1, w1, h1)
            self.photo_with_position(photos_with_info[1][0], x2, y2, w2, h2)
            self.photo_with_position(photos_with_info[2][0], x3, y3, w3, h3)
            self.photo_with_position(photos_with_info[3][0], x4, y4, w4, h4)

        else:
            # Grille générique pour 5+ photos avec espacement correct
            # Calculer la position de départ pour centrer la grille
            total_grid_width = cols * cell_width + (cols - 1) * spacing
            total_grid_height = rows * cell_height + (rows - 1) * spacing
            start_x = (self.width - total_grid_width) / 2
            start_y = (self.height + total_grid_height) / 2  # Y depuis le haut

            for i, ((photo_path, aspect_ratio, is_landscape), (w, h)) in enumerate(zip(photos_with_info, dimensions)):
                row = i // cols
                col = i % cols

                # Position de la cellule
                cell_x = start_x + col * (cell_width + spacing)
                cell_y = start_y - (row + 1) * cell_height - row * spacing

                # Centrer la photo dans sa cellule
                x = cell_x + (cell_width - w) / 2
                y = cell_y + (cell_height - h) / 2

                self.photo_with_position(photo_path, x, y, w, h)

    def sort_photos(self, photos: List[Path], sort_method: str) -> List[Path]:
        """Sort photos based on the specified method."""
        if sort_method == "date":
            # Sort by file modification time
            return sorted(photos, key=lambda p: p.stat().st_mtime if p.exists() else 0)
        elif sort_method == "location":
            # Sort by filename (often contains location info)
            return sorted(photos, key=lambda p: p.name)
        elif sort_method == "quality":
            # Sort by file size (larger files often indicate higher quality)
            return sorted(photos, key=lambda p: p.stat().st_size if p.exists() else 0, reverse=True)
        else:
            return photos

    def _analyze_single_photo(self, photo_path: Path) -> Optional[Tuple[Path, float, bool]]:
        """Analyse une seule photo et retourne ses informations.

        Args:
            photo_path: Chemin vers la photo

        Returns:
            Tuple (path, aspect_ratio, is_landscape) ou None si erreur
        """
        try:
            with self.open_image(photo_path) as img:
                width, height = img.size
                aspect_ratio = width / height
                is_landscape = width > height
                return (photo_path, aspect_ratio, is_landscape)
        except Exception as e:
            self.logger.warning(f"Erreur analyse photo {photo_path}: {e}")
            return None

    def _analyze_photos_parallel(self, photos: List[Path], max_workers: int = 4) -> List[Tuple[Path, float, bool]]:
        """Analyse les photos en parallèle pour extraire leurs dimensions.

        Args:
            photos: Liste des chemins de photos
            max_workers: Nombre de threads (défaut: 4)

        Returns:
            Liste de tuples (path, aspect_ratio, is_landscape)
        """
        results = []

        # Utiliser ThreadPoolExecutor pour paralléliser l'analyse
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            # Soumettre toutes les tâches
            future_to_photo = {
                executor.submit(self._analyze_single_photo, photo): photo
                for photo in photos
            }

            # Collecter les résultats dans l'ordre de soumission
            for photo in photos:
                # Trouver le future correspondant
                for future, p in future_to_photo.items():
                    if p == photo:
                        try:
                            result = future.result(timeout=10)  # 10s timeout par photo
                            if result:
                                results.append(result)
                        except Exception as e:
                            self.logger.warning(f"Timeout/erreur pour {photo}: {e}")
                            if not self.skip_missing_photos:
                                raise
                        break

        return results

    def generate_step_photo_pages(self, photos: List[Path], step_info: Dict[str, Dict[str, str]]) -> None:
        """Generate pages with photos for a step, respecting photos_per_page setting.

        Utilise le multithreading pour analyser les photos plus rapidement.
        """
        # Apply auto-sort if enabled
        if self.auto_sort != "none":
            photos = self.sort_photos(photos, self.auto_sort)

        # Analyser toutes les photos en parallèle (4 threads par défaut)
        self.logger.info(f"Analyse de {len(photos)} photos...")
        all_photos_with_info = self._analyze_photos_parallel(photos, max_workers=self.max_workers)
        self.logger.info(f"Analyse terminee: {len(all_photos_with_info)} photos valides")

        # Grouper les photos par lots selon photos_per_page
        photos_per_page = self.photos_per_page

        for i in range(0, len(all_photos_with_info), photos_per_page):
            # Annulation cooperative entre chaque page de photos (Lot A)
            self._check_cancelled()
            # Prendre un groupe de photos selon photos_per_page
            group = all_photos_with_info[i:i + photos_per_page]
            self._generate_photo_page(group, self.MARGIN)

    def _generate_photo_page(self, photos_with_info: List[Tuple[Path, float, bool]], margin: int) -> None:
        """Génère une page avec des photos selon leur orientation et nombre.

        Gère les cas spécifiques:
        - 1 photo: centrée, adaptée à l'orientation
        - 2 photos paysage: côte à côte
        - 2 photos portrait: côte à côte
        - 3 photos portrait: côte à côte
        - 4 photos paysage: grille 2x2
        - Autres cas: grille générique
        """
        self.new_page()

        # Draw center lines if enabled (for debugging alignment)
        self.draw_center_lines()

        # Paramètres
        MARGIN = self.MARGIN
        SPACING = self.PHOTO_SPACING

        # Espace utilisable
        usable_width = self.width - (2 * MARGIN)
        usable_height = self.height - (2 * MARGIN)

        num_photos = len(photos_with_info)

        # Séparer les photos par orientation
        landscape_photos = [(p, r) for p, r, is_l in photos_with_info if is_l]
        portrait_photos = [(p, r) for p, r, is_l in photos_with_info if not is_l]
        
        # Cas spécifique: Une seule photo (quelle que soit son orientation)
        if len(photos_with_info) == 1:
            # Récupérer les données directement depuis l'élément unique
            photo_path, aspect_ratio, is_landscape = photos_with_info[0]

            # Calculer les dimensions optimales
            if is_landscape:
                # Pour les photos au format paysage
                if aspect_ratio * usable_height <= usable_width:
                    # Contrainte par la hauteur
                    height = usable_height * 0.9  # Utiliser 90% de la hauteur disponible
                    width = height * aspect_ratio
                else:
                    # Contrainte par la largeur
                    width = usable_width * 0.9  # Utiliser 90% de la largeur disponible
                    height = width / aspect_ratio
            else:
                # Pour les photos au format portrait
                if usable_width / aspect_ratio <= usable_height:
                    # Contrainte par la largeur
                    width = usable_width * 0.7  # Utiliser 70% de la largeur disponible
                    height = width / aspect_ratio
                else:
                    # Contrainte par la hauteur
                    height = usable_height * 0.9  # Utiliser 90% de la hauteur disponible
                    width = height * aspect_ratio

            # Position de l'image selon les options d'alignement
            x_pos, y_pos = self.calculate_alignment_position(width, height, usable_width, usable_height, MARGIN)

            # Dessiner la photo
            self.photo_with_position(photo_path, x_pos, y_pos, width, height)
            return
        
        # Cas 1: Quatre photos horizontales en grille 2x2
        if len(landscape_photos) == 4 and len(portrait_photos) == 0:
            # Définir un espacement réduit (70% de l'espacement normal)
            reduced_spacing = SPACING

            # Calculer la largeur maximale pour chaque photo en tenant compte de l'espacement réduit
            max_width = (usable_width - reduced_spacing) / 2

            # Réduire légèrement la largeur pour garantir un bon espacement
            max_width = max_width * 0.95

            # Calculer les dimensions en préservant les ratios
            heights = []
            widths = []
            for photo, aspect_ratio in landscape_photos:
                width = max_width
                height = width / aspect_ratio
                heights.append(height)
                widths.append(width)

            # Calculer les hauteurs par rangée
            row1_heights = [heights[0], heights[1]]
            row2_heights = [heights[2], heights[3]]

            # Calculer les dimensions totales de la grille
            total_grid_width = 2 * max_width + reduced_spacing
            total_grid_height = max(row1_heights) + max(row2_heights) + reduced_spacing

            # Calculer la position de base selon l'alignement
            base_x, base_y = self.calculate_alignment_position(total_grid_width, total_grid_height,
                                                                usable_width, usable_height, MARGIN)

            # Dessiner les photos en grille 2x2
            for i, ((photo, aspect_ratio), width, height) in enumerate(zip(landscape_photos, widths, heights)):
                row = i // 2
                col = i % 2

                # Position x relative à la base
                x = base_x + col * (max_width + reduced_spacing)

                # Position y relative à la base
                if row == 0:
                    # Rangée supérieure
                    y = base_y + total_grid_height - height
                else:  # row == 1
                    # Rangée inférieure
                    y = base_y + max(row2_heights) - height

                self.photo_with_position(photo, x, y, width, height)
        # Cas 2: Deux photos horizontales
        elif len(landscape_photos) == 2 and len(portrait_photos) == 0:
            # Calculer la largeur maximale pour chaque photo en tenant compte de l'espacement fixe
            max_width = (usable_width - SPACING) / 2

            # Réduire légèrement la largeur pour garantir un bon espacement
            max_width = max_width * 0.95

            # Calculer les dimensions en préservant les ratios
            heights = []
            widths = []
            for _, aspect_ratio in landscape_photos:
                width = max_width
                height = width / aspect_ratio
                heights.append(height)
                widths.append(width)

            # Calculer les dimensions totales
            total_width = sum(widths) + SPACING
            max_height = max(heights)

            # Calculer la position de base selon l'alignement
            base_x, base_y = self.calculate_alignment_position(total_width, max_height,
                                                                usable_width, usable_height, MARGIN)

            # Dessiner les photos côte à côte avec l'espacement fixe
            x_pos = base_x
            for (photo, _), width, height in zip(landscape_photos, widths, heights):
                # Centrer verticalement chaque photo par rapport à la hauteur max
                y_offset = (max_height - height) / 2
                self.photo_with_position(photo, x_pos, base_y + y_offset, width, height)
                x_pos += width + SPACING
        
        # Cas 3: Photos portrait multiples (2+) - côte à côte ou en quinconce
        elif len(portrait_photos) >= 2 and len(landscape_photos) == 0:
            num_photos = len(portrait_photos)

            # Pour deux photos portrait : toujours côte à côte
            if num_photos == 2:
                # Calculer la largeur maximale pour chaque photo
                max_width = (usable_width - SPACING) / 2

                # Calculer les dimensions en préservant les ratios
                heights = []
                widths = []
                for photo, aspect_ratio in portrait_photos:
                    # Pour les photos portrait, aspect_ratio = width/height < 1
                    height_if_max_width = max_width / aspect_ratio

                    if height_if_max_width <= usable_height:
                        # La photo peut utiliser la largeur maximale
                        width = max_width
                        height = height_if_max_width
                    else:
                        # La photo doit être contrainte par la hauteur
                        height = usable_height
                        width = height * aspect_ratio

                    heights.append(height)
                    widths.append(width)

                # Calculer les dimensions totales
                total_width = sum(widths) + SPACING
                max_height = max(heights)

                # Calculer la position de base selon l'alignement
                base_x, base_y = self.calculate_alignment_position(total_width, max_height,
                                                                    usable_width, usable_height, MARGIN)

                # Dessiner les photos côte à côte
                x_pos = base_x
                for i, ((photo, aspect_ratio), width, height) in enumerate(zip(portrait_photos, widths, heights)):
                    # Centrer verticalement chaque photo par rapport à la hauteur max
                    y_offset = (max_height - height) / 2
                    self.photo_with_position(photo, x_pos, base_y + y_offset, width, height)
                    x_pos += width + SPACING
            
            # Cas spécifique: Trois photos portrait - disposition côte à côte avec espacement
            elif len(portrait_photos) == 3 and len(landscape_photos) == 0:
                # Calculer la largeur maximale pour chaque photo avec espacement
                max_width = (usable_width - 2 * SPACING) / 3

                # Calculer les dimensions pour chaque photo en préservant les ratios
                dimensions = []
                for _, aspect_ratio in portrait_photos:
                    # Pour les photos portrait, aspect_ratio = width/height < 1
                    height_if_max_width = max_width / aspect_ratio

                    if height_if_max_width <= usable_height:
                        width = max_width
                        height = height_if_max_width
                    else:
                        height = usable_height
                        width = height * aspect_ratio

                    dimensions.append((width, height))

                # Calculer les dimensions totales
                total_width = sum(d[0] for d in dimensions) + 2 * SPACING
                max_height = max(d[1] for d in dimensions)

                # Calculer la position de base selon l'alignement
                base_x, base_y = self.calculate_alignment_position(total_width, max_height,
                                                                    usable_width, usable_height, MARGIN)

                # Dessiner les 3 photos côte à côte avec espacement
                x_pos = base_x
                for i, ((photo, _), (width, height)) in enumerate(zip(portrait_photos, dimensions)):
                    # Centrer verticalement chaque photo par rapport à la hauteur max
                    y_offset = (max_height - height) / 2
                    self.photo_with_position(photo, x_pos, base_y + y_offset, width, height)
                    x_pos += width + SPACING

            # Pour quatre photos portrait ou plus : disposition en grille
            elif num_photos >= 4:
                # Déterminer le nombre de colonnes
                if num_photos <= 4:
                    cols = 2  # 2x2 grid
                else:
                    cols = 3  # 3x2 grid pour 5-6 photos

                rows = math.ceil(num_photos / cols)

                # Calculer les dimensions des cellules avec espacement réduit
                REDUCED_SPACING = SPACING   # Réduire légèrement l'espacement pour un regroupement plus serré
                cell_width = (usable_width - (cols - 1) * REDUCED_SPACING) / cols
                cell_height = (usable_height - (rows - 1) * REDUCED_SPACING) / rows

                # Organiser les photos en lignes
                photo_rows = [portrait_photos[i:i+cols] for i in range(0, num_photos, cols)]

                # Calculer les dimensions
                all_dimensions = []
                total_grid_height = 0

                for row in photo_rows:
                    row_dimensions = []
                    for _, aspect_ratio in row:
                        if cell_height * aspect_ratio <= cell_width:
                            # Contrainte par la hauteur
                            height = cell_height
                            width = height * aspect_ratio
                        else:
                            # Contrainte par la largeur
                            width = cell_width
                            height = width / aspect_ratio

                        row_dimensions.append((width, height))
                    all_dimensions.append(row_dimensions)

                    # Calculer la hauteur maximale de chaque ligne
                    row_height = max(h for w, h in row_dimensions)
                    total_grid_height += row_height + (REDUCED_SPACING if len(all_dimensions) > 1 else 0)

                # Calculer les dimensions totales de la grille
                max_row_width = max(sum(w for w, h in row_dims) + REDUCED_SPACING * (len(row_dims) - 1)
                                    for row_dims in all_dimensions)

                # Calculer la position de base selon l'alignement
                base_x, base_y = self.calculate_alignment_position(max_row_width, total_grid_height,
                                                                    usable_width, usable_height, MARGIN)

                # Dessiner les photos ligne par ligne
                y_pos = base_y + total_grid_height
                for row_idx, row in enumerate(photo_rows):
                    row_dimensions = all_dimensions[row_idx]
                    row_height = max(h for w, h in row_dimensions)

                    # Centrer horizontalement chaque ligne par rapport à la largeur max
                    total_row_width = sum(w for w, h in row_dimensions) + REDUCED_SPACING * (len(row) - 1)
                    x_start = base_x + (max_row_width - total_row_width) / 2

                    # Dessiner la ligne
                    x_pos = x_start
                    for (photo, _), (width, height) in zip(row, row_dimensions):
                        # Centrer verticalement chaque photo dans sa cellule
                        y_offset = (row_height - height) / 2
                        y_pos_photo = y_pos - row_height + y_offset

                        # Dessiner la photo
                        self.photo_with_position(photo, x_pos, y_pos_photo, width, height)
                        x_pos += width + REDUCED_SPACING

                    # Passer à la ligne suivante
                    y_pos -= row_height + REDUCED_SPACING
                    
                # Cas spécifique: Deux photos paysage empilées (ce cas n'est plus atteint car déjà traité)
        elif len(landscape_photos) == 2 and len(portrait_photos) == 0:
            layout_choice = random.randint(0, 1)

            if layout_choice == 0:
                # Option 1: Empilées verticalement
                spacing = SPACING  # Espacement fixe
                max_height = (usable_height - spacing) / 2

                # Calculer dimensions optimisées
                heights = []
                widths = []
                for photo, aspect_ratio in landscape_photos:
                    # Pour les photos paysage (aspect_ratio > 1)
                    width_if_max_height = max_height * aspect_ratio

                    if width_if_max_height <= usable_width:
                        # La photo peut utiliser toute la hauteur disponible
                        height = max_height
                        width = width_if_max_height
                    else:
                        # La photo est limitée par la largeur
                        width = usable_width * 0.9  # 90% de la largeur pour garantir des marges
                        height = width / aspect_ratio

                    heights.append(height)
                    widths.append(width)

                # Calculer l'espace vertical total nécessaire
                total_height = sum(heights) + spacing

                # Calculer les dimensions totales
                max_width = max(widths)

                # Calculer la position de base selon l'alignement
                base_x, base_y = self.calculate_alignment_position(max_width, total_height,
                                                                    usable_width, usable_height, MARGIN)

                # Dessiner les photos
                y_pos = base_y + total_height
                for i, ((photo, aspect_ratio), width, height) in enumerate(zip(landscape_photos, widths, heights)):
                    # Centrer horizontalement chaque photo par rapport à la largeur max
                    x_pos = base_x + (max_width - width) / 2
                    y_pos -= height
                    self.photo_with_position(photo, x_pos, y_pos, width, height)
                    y_pos -= spacing
        else:
            # Cas génériques pour 5-9 photos ou orientations mixtes
            # Déterminer le nombre optimal de colonnes selon le nombre de photos
            total_photos = len(photos_with_info)

            # Grilles optimales pour chaque nombre de photos:
            # 5 photos: 3 cols x 2 rows (3 + 2)
            # 6 photos: 3 cols x 2 rows (3 + 3)
            # 7 photos: 4 cols x 2 rows (4 + 3)
            # 8 photos: 4 cols x 2 rows (4 + 4)
            # 9 photos: 3 cols x 3 rows (3 + 3 + 3)
            if total_photos <= 2:
                cols = total_photos
            elif total_photos <= 4:
                cols = 2
            elif total_photos <= 6:
                cols = 3
            elif total_photos <= 8:
                cols = 4
            else:  # 9 photos
                cols = 3

            rows = math.ceil(total_photos / cols)

            # Calculer les dimensions des cellules
            cell_width = (usable_width - ((cols - 1) * SPACING)) / cols
            cell_height = (usable_height - ((rows - 1) * SPACING)) / rows

            # Organiser les photos en lignes
            photo_rows = [photos_with_info[i:i+cols] for i in range(0, total_photos, cols)]

            # Calculer les dimensions pour chaque photo
            all_dimensions = []
            for row in photo_rows:
                row_dimensions = []
                for _, aspect_ratio, is_landscape in row:
                    if is_landscape:
                        # Pour une photo paysage
                        if cell_width / aspect_ratio <= cell_height:
                            # Contrainte par la largeur
                            width = cell_width
                            height = width / aspect_ratio
                        else:
                            # Contrainte par la hauteur
                            height = cell_height
                            width = height * aspect_ratio
                    else:
                        # Pour une photo portrait
                        if cell_height * aspect_ratio <= cell_width:
                            # Contrainte par la hauteur
                            height = cell_height
                            width = height * aspect_ratio
                        else:
                            # Contrainte par la largeur
                            width = cell_width
                            height = width / aspect_ratio

                    row_dimensions.append((width, height))
                all_dimensions.append(row_dimensions)

            # Calculer la hauteur totale de toutes les lignes
            total_rows_height = 0
            for row_idx, row in enumerate(photo_rows):
                row_dimensions = all_dimensions[row_idx]
                row_height = max(h for w, h in row_dimensions)
                total_rows_height += row_height + (SPACING if row_idx < len(photo_rows) - 1 else 0)

            # Calculer la largeur maximale parmi toutes les lignes
            max_row_width = max(sum(w for w, h in row_dims) + SPACING * (len(row_dims) - 1)
                                for row_dims in all_dimensions)

            # Calculer la position de base selon l'alignement
            base_x, base_y = self.calculate_alignment_position(max_row_width, total_rows_height,
                                                                usable_width, usable_height, MARGIN)

            # Dessiner les photos ligne par ligne
            y_pos = base_y + total_rows_height
            for row_idx, row in enumerate(photo_rows):
                row_dimensions = all_dimensions[row_idx]
                row_height = max(h for w, h in row_dimensions)

                # Calculer la largeur totale de cette ligne
                total_row_width = sum(w for w, h in row_dimensions) + SPACING * (len(row) - 1)
                x_start = base_x + (max_row_width - total_row_width) / 2

                # Dessiner chaque photo dans cette ligne
                x_pos = x_start
                for (photo, _, _), (width, height) in zip(row, row_dimensions):
                    # Centrer la photo verticalement dans sa cellule
                    y_offset = (row_height - height) / 2
                    y_pos_photo = y_pos - row_height + y_offset
                    self.photo_with_position(photo, x_pos, y_pos_photo, width, height)
                    x_pos += width + SPACING

                # Passer à la ligne suivante
                y_pos -= row_height + SPACING

    # Extensions RAW supportées
    RAW_EXTENSIONS = {'.nef', '.cr2', '.cr3', '.arw', '.dng', '.orf', '.rw2', '.pef', '.srw', '.raf'}
    # Extensions HEIC/HEIF supportées
    HEIF_EXTENSIONS = {'.heic', '.heif'}
    # Extensions standard supportées nativement
    STANDARD_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff', '.tif'}

    def convert_raw_to_jpeg(self, photo_path: Path) -> str:
        """Convertit une image RAW en JPEG temporaire."""
        if not RAW_SUPPORT:
            raise ImportError("rawpy n'est pas installé. Installez avec: pip install rawpy imageio")

        try:
            with rawpy.imread(str(photo_path)) as raw:
                rgb = raw.postprocess()

            # Créer un fichier temporaire JPEG
            temp_file = tempfile.NamedTemporaryFile(suffix='.jpg', delete=False)
            temp_path = temp_file.name
            temp_file.close()

            # Sauvegarder en JPEG
            imageio.imwrite(temp_path, rgb)
            self.logger.info(f"RAW converti: {photo_path.name} -> {temp_path}")
            return temp_path
        except Exception as e:
            self.logger.error(f"Erreur conversion RAW {photo_path}: {e}")
            raise

    def get_supported_image_path(self, photo_path: Union[Path, str]) -> str:
        """Retourne un chemin d'image compatible (convertit RAW/HEIC si nécessaire)."""
        if isinstance(photo_path, str):
            photo_path = Path(photo_path)

        ext = photo_path.suffix.lower()

        # Format standard - retourner directement
        if ext in self.STANDARD_EXTENSIONS or ext in self.HEIF_EXTENSIONS:
            return str(photo_path)

        # Format RAW - convertir en JPEG
        if ext in self.RAW_EXTENSIONS:
            if RAW_SUPPORT:
                return self.convert_raw_to_jpeg(photo_path)
            else:
                self.logger.warning(f"Format RAW non supporté (rawpy manquant): {photo_path}")
                return str(photo_path)

        # Format inconnu - essayer quand même
        return str(photo_path)

    def open_image(self, photo_path: Union[Path, str]) -> Image.Image:
        """Ouvre une image, supportant les formats RAW et HEIC."""
        if isinstance(photo_path, str):
            photo_path = Path(photo_path)

        ext = photo_path.suffix.lower()

        # Format RAW - convertir d'abord
        if ext in self.RAW_EXTENSIONS:
            if RAW_SUPPORT:
                temp_path = self.convert_raw_to_jpeg(photo_path)
                return Image.open(temp_path)
            else:
                raise ImportError(f"Format RAW non supporté: {photo_path}")

        # HEIC/HEIF et formats standard - Pillow gère directement (avec pillow-heif)
        return Image.open(photo_path)

    def photo_with_position(self, photo_path: Union[Path, str],
                              x: float, y: float,
                              width: float, height: float) -> None:
        """Add a photo at specific position with specific dimensions.

        Applique en plus les options de style photo definies sur l'instance :
          - photo_shadow : ombre portee (offset 3 pt, alpha 0.2)
          - photo_border_width + photo_border_color : bordure autour
          - photo_border_radius : coins arrondis (clip dans un rect rond)
        """
        try:
            image_path = self.get_supported_image_path(photo_path)

            # ── 1. Ombre portee (avant l'image, pour qu'elle soit derriere) ──
            shadow = bool(getattr(self, "photo_shadow", False))
            if shadow:
                self.doc.saveState()
                try:
                    self.doc.setFillAlpha(0.18)
                except Exception:
                    pass
                self.doc.setFillGray(0.2)
                offset = 3.0
                radius = float(getattr(self, "photo_border_radius", 0.0) or 0.0)
                if radius > 0:
                    self.doc.roundRect(
                        x + offset, y - offset,
                        width, height, radius,
                        stroke=0, fill=1,
                    )
                else:
                    self.doc.rect(
                        x + offset, y - offset,
                        width, height, stroke=0, fill=1,
                    )
                self.doc.restoreState()

            # ── 2. L'image elle-meme ──
            self.doc.drawImage(
                image_path,
                x, y,
                width=width, height=height,
            )

            # ── 3. Bordure (apres l'image, pour qu'elle soit dessus) ──
            border_w = float(getattr(self, "photo_border_width", 0.0) or 0.0)
            if border_w > 0:
                from reportlab.lib.colors import HexColor
                try:
                    border_color = HexColor(
                        getattr(self, "photo_border_color", "#000000") or "#000000"
                    )
                except Exception:
                    border_color = HexColor("#000000")
                self.doc.saveState()
                self.doc.setStrokeColor(border_color)
                self.doc.setLineWidth(border_w)
                radius = float(getattr(self, "photo_border_radius", 0.0) or 0.0)
                if radius > 0:
                    self.doc.roundRect(
                        x, y, width, height, radius, stroke=1, fill=0,
                    )
                else:
                    self.doc.rect(x, y, width, height, stroke=1, fill=0)
                self.doc.restoreState()
        except Exception as e:
            print(f"Erreur lors du chargement de l'image {photo_path}: {e}")
            if not self.skip_missing_photos:
                raise

    def new_page(self) -> None:
        """Start a new page."""
        self.doc.showPage()
        self.page_number += 1
        self.width, self.height = self.pagesize

        # Dessiner le fond de page (important pour le mode sombre)
        self.doc.setFillColor(self.BACKGROUND_COLOR)
        self.doc.rect(0, 0, self.width, self.height, fill=1, stroke=0)

        # Définir la couleur de texte par défaut
        self.doc.setFillColor(self.TEXT_COLOR)

        # Adjust margins for book mode (inner margin for binding)
        if self.book_mode:
            # Add extra margin on inner side (left for odd pages, right for even pages)
            inner_margin_extra = 15
            if self.page_number % 2 == 1:  # Odd page (right side in book)
                self.current_left_margin = self.MARGIN + inner_margin_extra
                self.current_right_margin = self.MARGIN
            else:  # Even page (left side in book)
                self.current_left_margin = self.MARGIN
                self.current_right_margin = self.MARGIN + inner_margin_extra
        else:
            self.current_left_margin = self.MARGIN
            self.current_right_margin = self.MARGIN

        self.y_position = self.height - self.MARGIN

        # Add crop marks if enabled
        if self.crop_marks:
            self.draw_crop_marks()

        # Add bleed marks if enabled (Lot E)
        if getattr(self, "bleed_marks", False):
            self.draw_bleed_marks()

        # Add print margins guide if enabled
        if self.print_margins:
            self.draw_print_margins()

        # Add watermark if configured (Lot E)
        if getattr(self, "watermark_text", ""):
            # On ne place pas le filigrane sur la couverture (page 1).
            if self.page_number > 1:
                self.draw_watermark()

        # Extras de page (B-01, Lot A) : en-tete, pied de page, numero.
        # Jamais sur la couverture (page 1 quand elle est incluse).
        is_cover = self.include_cover and self.page_number == 1
        if not is_cover and (self.header_text or self.footer_text
                             or self.show_page_numbers):
            self.draw_page_extras()

    def draw_page_extras(self) -> None:
        """En-tete, pied de page et numero de page (B-01, Lot A audit).

        Le numero de page est concatene au pied de page s'il y en a un,
        sinon il est affiche seul, centre en bas.
        """
        try:
            font = self.CAPTION_FONT
            self.doc.saveState()
            self.doc.setFillColor(self.TEXT_COLOR)
            self.doc.setFont(font[0], font[1])

            if self.header_text:
                text = self.filter_supported_chars(self.header_text, font[0])
                w = self.doc.stringWidth(text, font[0], font[1])
                y = self.height - max(12.0, self.MARGIN * 0.6)
                self.doc.drawString((self.width - w) / 2, y, text)

            footer = self.filter_supported_chars(self.footer_text, font[0])
            if self.show_page_numbers:
                footer = (f"{footer}   ·   {self.page_number}"
                          if footer else str(self.page_number))
            if footer:
                w = self.doc.stringWidth(footer, font[0], font[1])
                y = max(6.0, self.MARGIN * 0.35)
                self.doc.drawString((self.width - w) / 2, y, footer)

            self.doc.restoreState()
        except Exception as exc:
            self.logger.warning(f"Page extras failed: {exc}")

    def draw_crop_marks(self) -> None:
        """Draw crop marks at page corners."""
        mark_length = 20
        margin = 10

        self.doc.setStrokeColorRGB(0, 0, 0)
        self.doc.setLineWidth(0.5)

        # Top-left
        self.doc.line(0, self.height - margin, mark_length, self.height - margin)
        self.doc.line(margin, self.height, margin, self.height - mark_length)

        # Top-right
        self.doc.line(self.width - mark_length, self.height - margin, self.width, self.height - margin)
        self.doc.line(self.width - margin, self.height, self.width - margin, self.height - mark_length)

        # Bottom-left
        self.doc.line(0, margin, mark_length, margin)
        self.doc.line(margin, 0, margin, mark_length)

        # Bottom-right
        self.doc.line(self.width - mark_length, margin, self.width, margin)
        self.doc.line(self.width - margin, 0, self.width - margin, mark_length)

    def draw_print_margins(self) -> None:
        """Draw print margin guides (safety area for binding)."""
        bleed_margin = 15  # Safety margin for print and binding

        self.doc.setStrokeColorRGB(0.7, 0.7, 0.7)
        self.doc.setLineWidth(0.3)
        self.doc.setDash([2, 2])  # Dashed line

        # Draw inner rectangle showing safe print area
        self.doc.rect(bleed_margin, bleed_margin,
                     self.width - (2 * bleed_margin),
                     self.height - (2 * bleed_margin))

        self.doc.setDash([])  # Reset to solid line

    def draw_bleed_marks(self) -> None:
        """Draw bleed marks (extra cut indicators, Lot E).

        Marks placees au-dela de la zone safe pour indiquer la zone de
        fond perdu (typiquement 3-5 mm). Differentes des crop marks :
        indiquent un debord pour eviter les bords blancs apres decoupe.
        """
        bleed = 9   # ~3 mm a 72 DPI
        mark_len = 8

        # Couleur magenta cyan tradi-impression
        self.doc.setStrokeColorRGB(0.0, 0.6, 0.6)
        self.doc.setLineWidth(0.4)
        self.doc.setDash([3, 2])

        # 4 segments horizontaux et verticaux a l'exterieur de la marge
        # safe, marquant la zone de bleed.
        for x in (bleed, self.width - bleed):
            self.doc.line(x - mark_len, bleed, x + mark_len, bleed)
            self.doc.line(x - mark_len, self.height - bleed,
                           x + mark_len, self.height - bleed)
        for y in (bleed, self.height - bleed):
            self.doc.line(bleed, y - mark_len, bleed, y + mark_len)
            self.doc.line(self.width - bleed, y - mark_len,
                           self.width - bleed, y + mark_len)

        self.doc.setDash([])
        # Restore couleur de texte
        self.doc.setFillColor(self.TEXT_COLOR)

    def draw_watermark(self) -> None:
        """Draw a watermark text on the current page (refonte 2026.7).

        Honore les options avancees : position (5 ancrages), rotation,
        couleur, gras, italique. Opacite simulee via alpha PDF 1.4.
        """
        text = getattr(self, "watermark_text", "")
        if not text:
            return
        try:
            # Choix de la police (gras/italique selon options)
            bold = bool(getattr(self, "watermark_bold", False))
            italic = bool(getattr(self, "watermark_italic", True))
            if bold and italic and hasattr(self, "BOLD_FONT"):
                font_name = self.BOLD_FONT[0]
            elif bold and hasattr(self, "BOLD_FONT"):
                font_name = self.BOLD_FONT[0]
            elif italic and hasattr(self, "ITALIC_FONT"):
                font_name = self.ITALIC_FONT[0]
            else:
                font_name = self.MAIN_FONT[0]

            font_size = int(getattr(self, "watermark_font_size", 36))
            opacity = float(getattr(self, "watermark_opacity", 0.3))
            position = str(getattr(self, "watermark_position", "center"))
            rotation = int(getattr(self, "watermark_rotation", 0))
            color_hex = str(getattr(self, "watermark_color", "#000000"))

            # Convertit hex -> reportlab Color
            from reportlab.lib.colors import HexColor
            try:
                fg_color = HexColor(color_hex)
            except Exception:
                fg_color = HexColor("#000000")

            self.doc.saveState()
            try:
                self.doc.setFillAlpha(opacity)
                self.doc.setStrokeAlpha(opacity)
            except Exception:
                pass
            self.doc.setFillColor(fg_color)
            self.doc.setFont(font_name, font_size)

            # Calcul du point d'ancrage selon la position choisie.
            # En PDF, l'origine (0,0) est en BAS A GAUCHE de la page.
            margin = 30  # 30 pt = ~1 cm
            text_width = self.doc.stringWidth(text, font_name, font_size)
            placements = {
                "haut-g": (margin + text_width / 2,
                            self.height - margin - font_size / 2),
                "haut-d": (self.width - margin - text_width / 2,
                            self.height - margin - font_size / 2),
                "centre": (self.width / 2, self.height / 2),
                "center": (self.width / 2, self.height / 2),  # alias compat
                "bas-g":  (margin + text_width / 2, margin + font_size / 2),
                "bas-d":  (self.width - margin - text_width / 2,
                           margin + font_size / 2),
            }
            cx, cy = placements.get(position, placements["centre"])

            # Si rotation = 0 et position centre, on garde la diagonale -30°
            # historique pour rester reconnaissable comme "filigrane".
            effective_rotation = rotation
            if rotation == 0 and position in ("centre", "center"):
                effective_rotation = -30

            self.doc.translate(cx, cy)
            self.doc.rotate(effective_rotation)
            self.doc.drawString(-text_width / 2, -font_size / 2, text)
            self.doc.restoreState()
            # Restore couleur de texte par defaut.
            self.doc.setFillColor(self.TEXT_COLOR)
        except Exception as exc:
            self.logger.warning(f"Watermark failed: {exc}")

    def check_space(self, needed_space: int) -> bool:
        """Check if there is enough space on the current page."""
        return self.y_position - needed_space >= self.MIN_SPACE_REQUIRED

    def wrap_text(self, text: str, max_width: int, font: tuple = None) -> List[str]:
        """Wrap text to fit within max_width, en utilisant la même police pour tout le texte."""
        if font is None:
            font = self.MAIN_FONT
        
        # Utiliser la police fournie sans la changer, car la langue a déjà été détectée
        # et la police appropriée a été sélectionnée dans left_aligned_long_text
        self.doc.setFont(*font)
        
        words = text.split()
        lines = []
        current_line = []
        current_width = 0
        
        for word in words:
            # Calculer la largeur du mot avec la police définie
            word_width = self.doc.stringWidth(word)
            
            if current_line and current_width + word_width + self.doc.stringWidth(' ') > max_width:
                lines.append(' '.join(current_line))
                current_line = [word]
                current_width = word_width
            else:
                if current_line:
                    current_width += self.doc.stringWidth(' ') + word_width
                else:
                    current_width = word_width
                current_line.append(word)
        
        if current_line:
            lines.append(' '.join(current_line))
        
        return lines

    def filter_supported_chars(self, text: str, font_name: str) -> str:
        """Filters characters not supported by the font while preserving formatting.
        
        Args:
            text: Text to filter
            font_name: Font name
            
        Returns:
            Filtered text that preserves newlines and formatting
        """
        if font_name not in self.registered_fonts or not text:
            return text
            
        filtered_text = ""
        current_font = pdfmetrics.getFont(font_name)
        
        # Special characters to always preserve
        preserved_chars = {'\n', '\r', '\t', ' '}
        
        for char in text:
            if char in preserved_chars:
                # Always preserve newlines and other formatting characters
                filtered_text += char
            elif current_font.face.charWidths.get(ord(char), None) is not None:
                # Character is supported by the font
                filtered_text += char
            else:
                # Replace unsupported visible characters with spaces
                filtered_text += " "
                
        return filtered_text
        
    def left_aligned_long_text(self, text: str, is_description: bool = False, left_margin=None,
                        content_width=None, bold: bool = False, custom_font=None) -> None:
        """Affiche un texte long avec support multi-colonnes et espacement forcé pour les sauts de ligne."""
        if not text:
            return

        # Si les marges ne sont pas spécifiées, utiliser les valeurs par défaut
        if left_margin is None:
            left_margin = (self.width - (self.width * 1)) / 2
        if content_width is None:
            content_width = self.width

        # Use global fonts or custom font as needed
        if custom_font:
            font = custom_font
        elif bold:
            font = self.global_fonts['BOLD'] if hasattr(self, 'global_fonts') else self.BOLD_FONT
        elif is_description:
            font = self.global_fonts['DESCRIPTION'] if hasattr(self, 'global_fonts') else self.DESCRIPTION_FONT
        else:
            font = self.global_fonts['MAIN'] if hasattr(self, 'global_fonts') else self.MAIN_FONT

        # Filtrer les caractères non supportés
        filtered_text = self.filter_supported_chars(text, font[0])

        # Définir les espacements (utilise self.line_spacing)
        standard_line_height = font[1] * self.line_spacing  # Espacement configurable
        paragraph_break_height = font[1] * (self.line_spacing + 0.4)  # Espacement entre paragraphes

        # Multi-column support for descriptions
        num_columns = self.text_columns if is_description else 1
        column_gap = 15  # Espacement entre colonnes en points
        column_width = (content_width - (num_columns - 1) * column_gap) / num_columns

        # Transformer le texte en préservant explicitement les sauts de ligne
        paragraphs = []
        for paragraph in filtered_text.split('\n'):
            # Gérer les paragraphes vides comme marqueurs de saut de ligne
            if not paragraph.strip():
                paragraphs.append(None)  # None = saut de ligne intentionnel
            else:
                # Wrap le texte du paragraphe selon la largeur de colonne
                wrapped_lines = self.wrap_text(paragraph, column_width, font)
                paragraphs.append(wrapped_lines)

        # Vérifier s'il y a assez d'espace pour au moins quelques lignes
        if self.y_position - (3 * standard_line_height) < self.MARGIN:
            self.new_page()
            # Ajouter une marge supplémentaire en haut de la nouvelle page
            self.y_position -= self.MARGIN

        if num_columns == 1:
            # Mode simple colonne (comportement original)
            for i, paragraph in enumerate(paragraphs):
                if paragraph is None:  # Saut de ligne intentionnel
                    self.y_position -= paragraph_break_height
                    continue

                for line in paragraph:
                    if self.y_position - standard_line_height < self.MARGIN:
                        self.new_page()
                        self.y_position -= self.MARGIN

                    self.doc.setFont(*font)
                    self._draw_aligned_line(line, left_margin, content_width, font)
                    self.y_position -= standard_line_height
        else:
            # Mode multi-colonnes
            # Collecter toutes les lignes avec leurs types (texte ou saut de paragraphe)
            all_lines = []
            for paragraph in paragraphs:
                if paragraph is None:
                    all_lines.append(('break', None))
                else:
                    for line in paragraph:
                        all_lines.append(('text', line))
                    # Ajouter un petit espace après chaque paragraphe
                    all_lines.append(('para_end', None))

            # Calculer la hauteur disponible pour les colonnes
            available_height = self.y_position - self.MARGIN - self.MARGIN
            start_y = self.y_position

            # Distribuer les lignes dans les colonnes
            current_column = 0
            column_y = start_y

            for line_type, line_text in all_lines:
                if line_type == 'break':
                    column_y -= paragraph_break_height
                elif line_type == 'para_end':
                    column_y -= standard_line_height * 0.3  # Petit espace entre paragraphes
                else:
                    # Vérifier s'il faut passer à la colonne suivante
                    if column_y - standard_line_height < self.MARGIN + self.MARGIN:
                        current_column += 1
                        column_y = start_y

                        # Si toutes les colonnes sont pleines, nouvelle page
                        if current_column >= num_columns:
                            self.new_page()
                            self.y_position -= self.MARGIN
                            start_y = self.y_position
                            current_column = 0
                            column_y = start_y

                    # Calculer la position x de la colonne courante
                    col_x = left_margin + current_column * (column_width + column_gap)

                    self.doc.setFont(*font)
                    self._draw_aligned_line(line_text, col_x, column_width, font, column_y)
                    column_y -= standard_line_height

            # Mettre à jour y_position à la position la plus basse utilisée
            self.y_position = min(column_y, self.y_position - standard_line_height)

    def _draw_aligned_line(self, line: str, x_margin: float, width: float, font: tuple, y_pos: float = None) -> None:
        """Dessine une ligne de texte avec l'alignement spécifié."""
        if y_pos is None:
            y_pos = self.y_position

        if self.text_alignment == "center":
            line_width = self.doc.stringWidth(line, font[0], font[1])
            x_pos = x_margin + (width - line_width) / 2
            self.doc.drawString(x_pos, y_pos, line)
        elif self.text_alignment == "right":
            line_width = self.doc.stringWidth(line, font[0], font[1])
            x_pos = x_margin + width - line_width
            self.doc.drawString(x_pos, y_pos, line)
        elif self.text_alignment == "justify":
            words = line.split()
            if len(words) > 1:
                words_width = sum(self.doc.stringWidth(word, font[0], font[1]) for word in words)
                total_space = width - words_width
                space_between = total_space / (len(words) - 1)
                current_x = x_margin
                for word in words:
                    self.doc.drawString(current_x, y_pos, word)
                    current_x += self.doc.stringWidth(word, font[0], font[1]) + space_between
            else:
                self.doc.drawString(x_margin, y_pos, line)
        else:  # left (default)
            self.doc.drawString(x_margin, y_pos, line)

    def draw_justified_text(self, text: str, x: float, y: float, width: float, font: tuple) -> None:
        """Draw justified text by distributing spaces evenly."""
        words = text.split()
        if len(words) <= 1:
            self.doc.drawString(x, y, text)
            return

        # Calculate total width of words without spaces
        words_width = sum(self.doc.stringWidth(word, font[0], font[1]) for word in words)

        # Calculate total space to distribute
        total_space = width - words_width
        space_between = total_space / (len(words) - 1) if len(words) > 1 else 0

        # Draw words with calculated spacing
        current_x = x
        for word in words:
            self.doc.drawString(current_x, y, word)
            word_width = self.doc.stringWidth(word, font[0], font[1])
            current_x += word_width + space_between
    
    def register_japanese_fonts(self):
        """Enregistre les polices asiatiques téléchargées par le font_manager."""
        try:
            fonts_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts')

            # Liste des polices à tenter d'enregistrer avec leurs chemins possibles
            # Le font_manager télécharge les polices à la racine du dossier fonts
            special_fonts = {
                # Polices japonaises/CJK
                'NotoSansCJKjp': ['NotoSansCJKjp-Regular.otf', 'NotoSansJP/static/NotoSansJP-Regular.ttf'],
                'NotoSansCJKjp-Bold': ['NotoSansCJKjp-Bold.otf', 'NotoSansJP/static/NotoSansJP-Bold.ttf'],
                # Polices thaïlandaises
                'NotoSansThai': ['NotoSansThai-Regular.ttf', 'NotoSansThai/full/ttf/NotoSansThai-Regular.ttf'],
                'NotoSansThai-Bold': ['NotoSansThai-Bold.ttf', 'NotoSansThai/full/ttf/NotoSansThai-Bold.ttf'],
                # Polices coréennes
                'NotoSansKR': ['NotoSansKR-Regular.otf', 'NotoSansCJKkr-Regular.otf'],
                'NotoSansKR-Bold': ['NotoSansKR-Bold.otf', 'NotoSansCJKkr-Bold.otf'],
                # Polices chinoises
                'NotoSansSC': ['NotoSansSC-Regular.otf', 'NotoSansCJKsc-Regular.otf'],
                'NotoSansSC-Bold': ['NotoSansSC-Bold.otf', 'NotoSansCJKsc-Bold.otf'],
                # Polices arabes
                'NotoSansArabic': ['NotoSansArabic-Regular.ttf'],
                'NotoSansArabic-Bold': ['NotoSansArabic-Bold.ttf'],
                # Polices hébraïques
                'NotoSansHebrew': ['NotoSansHebrew-Regular.ttf'],
                'NotoSansHebrew-Bold': ['NotoSansHebrew-Bold.ttf'],
                # Polices hindi/devanagari
                'NotoSansDevanagari': ['NotoSansDevanagari-Regular.ttf'],
                'NotoSansDevanagari-Bold': ['NotoSansDevanagari-Bold.ttf'],
            }

            for font_name, font_paths in special_fonts.items():
                if font_name in self.available_fonts:
                    continue  # Déjà enregistrée

                for font_file in font_paths:
                    font_path = os.path.join(fonts_dir, font_file)
                    if os.path.exists(font_path):
                        try:
                            pdfmetrics.registerFont(TTFont(font_name, font_path))
                            self.registered_fonts[font_name] = font_path
                            self.available_fonts.add(font_name)
                            logging.info(f"Police spéciale enregistrée : {font_name} depuis {font_path}")
                            break
                        except Exception as font_error:
                            logging.error(f"Erreur lors de l'enregistrement de la police {font_name}: {font_error}")

            # Vérifier quelles polices sont disponibles
            available_langs = []
            if any(f in self.available_fonts for f in ['NotoSansCJKjp', 'NotoSansCJKjp-Bold']):
                available_langs.append("japonais/chinois")
            if any(f in self.available_fonts for f in ['NotoSansThai', 'NotoSansThai-Bold']):
                available_langs.append("thaï")
            if any(f in self.available_fonts for f in ['NotoSansKR', 'NotoSansKR-Bold']):
                available_langs.append("coréen")
            if any(f in self.available_fonts for f in ['NotoSansArabic', 'NotoSansArabic-Bold']):
                available_langs.append("arabe")
            if any(f in self.available_fonts for f in ['NotoSansHebrew', 'NotoSansHebrew-Bold']):
                available_langs.append("hébreu")
            if any(f in self.available_fonts for f in ['NotoSansDevanagari', 'NotoSansDevanagari-Bold']):
                available_langs.append("hindi")

            if available_langs:
                logging.info(f"Support multi-langues activé : {', '.join(available_langs)}")

        except Exception as e:
            logging.error(f"Erreur générale lors de l'enregistrement des polices spéciales: {e}")