"""
Font Manager - Télécharge et gère les polices pour le support multilingue.
Télécharge automatiquement les polices asiatiques depuis GitHub/Google Fonts.
"""

import os
import logging
from pathlib import Path
from urllib.request import urlretrieve
from urllib.error import URLError

logger = logging.getLogger(__name__)

# URLs de téléchargement direct pour les polices (sources officielles Google)
# Note: ReportLab ne supporte PAS les polices OTF avec outlines PostScript
# Il faut utiliser des polices TTF (TrueType) pour la compatibilité
FONT_URLS = {
    # DejaVu - police de base avec bon support Unicode européen
    'DejaVuSans.ttf': 'https://github.com/dejavu-fonts/dejavu-fonts/raw/master/ttf/DejaVuSans.ttf',
    'DejaVuSans-Bold.ttf': 'https://github.com/dejavu-fonts/dejavu-fonts/raw/master/ttf/DejaVuSans-Bold.ttf',

    # Noto Sans JP pour japonais (polices TTF statiques - compatibles ReportLab)
    'NotoSansJP-Regular.ttf': 'https://github.com/google/fonts/raw/main/ofl/notosansjp/NotoSansJP%5Bwght%5D.ttf',
    'NotoSansJP-Bold.ttf': 'https://github.com/google/fonts/raw/main/ofl/notosansjp/NotoSansJP%5Bwght%5D.ttf',

    # Noto Sans Thai - police variable (utilisée pour Regular et Bold)
    'NotoSansThai-Regular.ttf': 'https://github.com/google/fonts/raw/main/ofl/notosansthai/NotoSansThai%5Bwdth%2Cwght%5D.ttf',
    'NotoSansThai-Bold.ttf': 'https://github.com/google/fonts/raw/main/ofl/notosansthai/NotoSansThai%5Bwdth%2Cwght%5D.ttf',

    # Noto Sans Arabic - police variable
    'NotoSansArabic-Regular.ttf': 'https://github.com/google/fonts/raw/main/ofl/notosansarabic/NotoSansArabic%5Bwdth%2Cwght%5D.ttf',
    'NotoSansArabic-Bold.ttf': 'https://github.com/google/fonts/raw/main/ofl/notosansarabic/NotoSansArabic%5Bwdth%2Cwght%5D.ttf',

    # Noto Sans Hebrew - police variable
    'NotoSansHebrew-Regular.ttf': 'https://github.com/google/fonts/raw/main/ofl/notosanshebrew/NotoSansHebrew%5Bwdth%2Cwght%5D.ttf',
    'NotoSansHebrew-Bold.ttf': 'https://github.com/google/fonts/raw/main/ofl/notosanshebrew/NotoSansHebrew%5Bwdth%2Cwght%5D.ttf',

    # Noto Sans Devanagari (Hindi) - police variable
    'NotoSansDevanagari-Regular.ttf': 'https://github.com/google/fonts/raw/main/ofl/notosansdevanagari/NotoSansDevanagari%5Bwdth%2Cwght%5D.ttf',
    'NotoSansDevanagari-Bold.ttf': 'https://github.com/google/fonts/raw/main/ofl/notosansdevanagari/NotoSansDevanagari%5Bwdth%2Cwght%5D.ttf',

    # Noto Sans Korean (TTF version)
    'NotoSansKR-Regular.ttf': 'https://github.com/google/fonts/raw/main/ofl/notosanskr/NotoSansKR%5Bwght%5D.ttf',
    'NotoSansKR-Bold.ttf': 'https://github.com/google/fonts/raw/main/ofl/notosanskr/NotoSansKR%5Bwght%5D.ttf',

    # Noto Sans Simplified Chinese (TTF version)
    'NotoSansSC-Regular.ttf': 'https://github.com/google/fonts/raw/main/ofl/notosanssc/NotoSansSC%5Bwght%5D.ttf',
    'NotoSansSC-Bold.ttf': 'https://github.com/google/fonts/raw/main/ofl/notosanssc/NotoSansSC%5Bwght%5D.ttf',
}

# Mapping des langues vers les polices requises (TTF uniquement pour ReportLab)
LANGUAGE_FONTS = {
    'japanese': ['NotoSansJP-Regular.ttf', 'NotoSansJP-Bold.ttf'],
    'thai': ['NotoSansThai-Regular.ttf', 'NotoSansThai-Bold.ttf'],
    'arabic': ['NotoSansArabic-Regular.ttf', 'NotoSansArabic-Bold.ttf'],
    'hebrew': ['NotoSansHebrew-Regular.ttf', 'NotoSansHebrew-Bold.ttf'],
    'hindi': ['NotoSansDevanagari-Regular.ttf', 'NotoSansDevanagari-Bold.ttf'],
    'korean': ['NotoSansKR-Regular.ttf', 'NotoSansKR-Bold.ttf'],
    'chinese': ['NotoSansSC-Regular.ttf', 'NotoSansSC-Bold.ttf'],
}

# Plages Unicode pour la détection de langue
UNICODE_RANGES = {
    'japanese': [
        (0x3040, 0x309F),  # Hiragana
        (0x30A0, 0x30FF),  # Katakana
        (0x4E00, 0x9FFF),  # CJK Unified Ideographs (Kanji)
    ],
    'thai': [
        (0x0E00, 0x0E7F),  # Thai
    ],
    'arabic': [
        (0x0600, 0x06FF),  # Arabic
        (0x0750, 0x077F),  # Arabic Supplement
    ],
    'hebrew': [
        (0x0590, 0x05FF),  # Hebrew
    ],
    'hindi': [
        (0x0900, 0x097F),  # Devanagari
    ],
    'korean': [
        (0xAC00, 0xD7AF),  # Hangul Syllables
        (0x1100, 0x11FF),  # Hangul Jamo
    ],
    'chinese': [
        (0x4E00, 0x9FFF),  # CJK Unified Ideographs
        (0x3400, 0x4DBF),  # CJK Extension A
    ],
}


class FontManager:
    """Gestionnaire de polices avec téléchargement automatique et détection de langue."""

    def __init__(self, fonts_dir: Path = None):
        """
        Initialise le gestionnaire de polices.

        Args:
            fonts_dir: Répertoire où stocker les polices
        """
        if fonts_dir is None:
            # Utiliser le répertoire fonts du module
            self.fonts_dir = Path(__file__).parent / 'fonts'
        else:
            self.fonts_dir = Path(fonts_dir)

        # Créer le répertoire si nécessaire
        self.fonts_dir.mkdir(parents=True, exist_ok=True)

        self.available_fonts = {}
        self._scan_fonts()

    def _scan_fonts(self):
        """Scanne les polices disponibles dans le répertoire."""
        self.available_fonts = {}

        if not self.fonts_dir.exists():
            return

        # Scanner les polices TTF et OTF à la racine
        for font_file in self.fonts_dir.glob('*.ttf'):
            font_name = font_file.stem
            self.available_fonts[font_name] = font_file

        for font_file in self.fonts_dir.glob('*.otf'):
            font_name = font_file.stem
            self.available_fonts[font_name] = font_file

        logger.info(f"Polices disponibles: {list(self.available_fonts.keys())}")

    def detect_languages(self, text: str) -> set:
        """
        Détecte les langues présentes dans un texte.

        Args:
            text: Texte à analyser

        Returns:
            Set des langues détectées
        """
        detected = set()

        for char in text:
            code = ord(char)
            for lang, ranges in UNICODE_RANGES.items():
                for start, end in ranges:
                    if start <= code <= end:
                        detected.add(lang)
                        break

        return detected

    def ensure_fonts_for_text(self, text: str, callback=None) -> dict:
        """
        S'assure que les polices nécessaires pour un texte sont disponibles.

        Args:
            text: Texte à analyser
            callback: Fonction à appeler avec le message de progression

        Returns:
            Dictionnaire des polices disponibles par langue
        """
        detected_langs = self.detect_languages(text)
        fonts_by_lang = {}

        for lang in detected_langs:
            if lang in LANGUAGE_FONTS:
                lang_fonts = []
                for font_file in LANGUAGE_FONTS[lang]:
                    font_name = Path(font_file).stem
                    font_path = self.fonts_dir / font_file

                    if font_path.exists():
                        lang_fonts.append(font_path)
                    elif font_file in FONT_URLS:
                        if callback:
                            callback(f"Téléchargement de la police {font_name}...")
                        if self._download_font(FONT_URLS[font_file], font_path):
                            lang_fonts.append(font_path)
                            if callback:
                                callback(f"[OK] Police {font_name} telechargee")

                if lang_fonts:
                    fonts_by_lang[lang] = lang_fonts

        self._scan_fonts()
        return fonts_by_lang

    def ensure_font(self, font_name: str) -> Path:
        """
        S'assure qu'une police est disponible, la télécharge si nécessaire.

        Args:
            font_name: Nom de la police (sans extension)

        Returns:
            Chemin vers le fichier de police
        """
        # Vérifier si déjà disponible
        if font_name in self.available_fonts:
            return self.available_fonts[font_name]

        # Chercher dans les URLs directes
        for ext in ['.ttf', '.otf']:
            filename = font_name + ext
            if filename in FONT_URLS:
                font_path = self.fonts_dir / filename
                if self._download_font(FONT_URLS[filename], font_path):
                    self.available_fonts[font_name] = font_path
                    return font_path

        return None

    def ensure_base_fonts(self) -> dict:
        """
        S'assure que les polices de base (européennes) sont disponibles.

        Returns:
            Dictionnaire des polices disponibles
        """
        base_fonts = ['DejaVuSans', 'DejaVuSans-Bold']

        for font_name in base_fonts:
            self.ensure_font(font_name)

        self._scan_fonts()
        return self.available_fonts

    def ensure_language_fonts(self, language: str, callback=None) -> bool:
        """
        S'assure que les polices pour une langue spécifique sont disponibles.

        Args:
            language: Code de langue ('japanese', 'thai', 'arabic', etc.)
            callback: Fonction pour les messages de progression

        Returns:
            True si les polices sont disponibles
        """
        if language not in LANGUAGE_FONTS:
            return False

        success = True
        for font_file in LANGUAGE_FONTS[language]:
            font_name = Path(font_file).stem
            font_path = self.fonts_dir / font_file

            if not font_path.exists() and font_file in FONT_URLS:
                if callback:
                    callback(f"Téléchargement de {font_name}...")
                if not self._download_font(FONT_URLS[font_file], font_path):
                    success = False
                elif callback:
                    callback(f"[OK] {font_name} telechargee")

        self._scan_fonts()
        return success

    def _download_font(self, url: str, dest_path: Path) -> bool:
        """
        Télécharge une police depuis une URL.

        Args:
            url: URL de téléchargement
            dest_path: Chemin de destination

        Returns:
            True si téléchargement réussi
        """
        if dest_path.exists():
            logger.info(f"Police déjà présente: {dest_path}")
            return True

        try:
            logger.info(f"Téléchargement de {url}...")

            # Créer le répertoire parent si nécessaire
            dest_path.parent.mkdir(parents=True, exist_ok=True)

            # Télécharger
            urlretrieve(url, dest_path)

            logger.info(f"Police téléchargée: {dest_path}")
            return True

        except URLError as e:
            logger.warning(f"Erreur de téléchargement {url}: {e}")
            return False
        except Exception as e:
            logger.error(f"Erreur lors du téléchargement de {url}: {e}")
            return False

    def get_font_path(self, font_name: str) -> Path:
        """
        Retourne le chemin vers une police.

        Args:
            font_name: Nom de la police

        Returns:
            Chemin vers la police ou None si non disponible
        """
        return self.available_fonts.get(font_name)

    def has_font(self, font_name: str) -> bool:
        """Vérifie si une police est disponible."""
        return font_name in self.available_fonts

    def get_font_for_language(self, language: str, bold: bool = False) -> Path:
        """
        Retourne le chemin de la police appropriée pour une langue.

        Args:
            language: Code de langue
            bold: True pour la version bold

        Returns:
            Chemin vers la police ou None
        """
        if language not in LANGUAGE_FONTS:
            return None

        fonts = LANGUAGE_FONTS[language]
        idx = 1 if bold and len(fonts) > 1 else 0
        font_file = fonts[idx]
        font_name = Path(font_file).stem

        return self.available_fonts.get(font_name)


# Instance globale
_font_manager = None


def get_font_manager() -> FontManager:
    """Retourne l'instance globale du gestionnaire de polices."""
    global _font_manager
    if _font_manager is None:
        _font_manager = FontManager()
    return _font_manager
