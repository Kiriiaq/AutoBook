"""
Module de génération automatique de titres à partir de la structure de dossiers.

Analyse intelligente des noms de dossiers pour extraire:
- Année, mois, période
- Type d'événement (Voyage, Weekend, Vacances)
- Lieu (pays, ville, région)
- Date précise
- Sous-lieu / activité
- Appareil (optionnel)
"""

import re
import os
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, List, Tuple, Any
from dataclasses import dataclass, field


@dataclass
class FolderMetadata:
    """Métadonnées extraites d'un nom de dossier."""
    raw_name: str
    year: Optional[int] = None
    month: Optional[int] = None
    day: Optional[int] = None
    event_type: Optional[str] = None
    location: Optional[str] = None
    sub_location: Optional[str] = None
    activity: Optional[str] = None
    device: Optional[str] = None
    confidence: float = 0.0  # 0.0 à 1.0

    def to_dict(self) -> Dict[str, Any]:
        """Convertit en dictionnaire."""
        return {
            'raw_name': self.raw_name,
            'year': self.year,
            'month': self.month,
            'day': self.day,
            'event_type': self.event_type,
            'location': self.location,
            'sub_location': self.sub_location,
            'activity': self.activity,
            'device': self.device,
            'confidence': self.confidence
        }


class FolderTitleGenerator:
    """Générateur de titres intelligents à partir de la structure de dossiers."""

    # Mois en français et anglais
    MONTHS_FR = {
        'janvier': 1, 'février': 2, 'mars': 3, 'avril': 4,
        'mai': 5, 'juin': 6, 'juillet': 7, 'août': 8,
        'septembre': 9, 'octobre': 10, 'novembre': 11, 'décembre': 12,
        'janv': 1, 'févr': 2, 'avr': 4, 'juil': 7, 'sept': 9,
        'oct': 10, 'nov': 11, 'déc': 12
    }

    MONTHS_EN = {
        'january': 1, 'february': 2, 'march': 3, 'april': 4,
        'may': 5, 'june': 6, 'july': 7, 'august': 8,
        'september': 9, 'october': 10, 'november': 11, 'december': 12,
        'jan': 1, 'feb': 2, 'mar': 3, 'apr': 4, 'jun': 6,
        'jul': 7, 'aug': 8, 'sep': 9, 'oct': 10, 'nov': 11, 'dec': 12
    }

    # Types d'événements reconnus
    EVENT_TYPES = {
        'voyage': 'Voyage',
        'vacances': 'Vacances',
        'weekend': 'Weekend',
        'we': 'Weekend',
        'trip': 'Voyage',
        'holidays': 'Vacances',
        'vacation': 'Vacances',
        'ski': 'Vacances Ski',
        'randonnée': 'Randonnée',
        'rando': 'Randonnée',
        'hike': 'Randonnée',
        'hiking': 'Randonnée',
        'mariage': 'Mariage',
        'wedding': 'Mariage',
        'anniversaire': 'Anniversaire',
        'birthday': 'Anniversaire',
        'noel': 'Noël',
        'christmas': 'Noël',
        'nouvel an': 'Nouvel An',
        'new year': 'Nouvel An',
        'fête': 'Fête',
        'party': 'Fête',
        'concert': 'Concert',
        'festival': 'Festival',
        'expo': 'Exposition',
        'exposition': 'Exposition',
        'musée': 'Musée',
        'museum': 'Musée',
        'plage': 'Plage',
        'beach': 'Plage',
        'camping': 'Camping',
        'roadtrip': 'Road Trip',
        'road trip': 'Road Trip',
        'city trip': 'City Trip',
        'citytrip': 'City Trip'
    }

    # Appareils photo reconnus
    DEVICES = {
        'iphone': 'iPhone',
        'samsung': 'Samsung',
        'pixel': 'Google Pixel',
        'gopro': 'GoPro',
        'drone': 'Drone',
        'dji': 'DJI',
        'canon': 'Canon',
        'nikon': 'Nikon',
        'sony': 'Sony',
        'fuji': 'Fujifilm',
        'fujifilm': 'Fujifilm',
        'olympus': 'Olympus',
        'panasonic': 'Panasonic',
        'leica': 'Leica'
    }

    # Mots à ignorer (articles, prépositions)
    STOP_WORDS = {
        'le', 'la', 'les', 'un', 'une', 'des', 'du', 'de', 'à', 'au', 'aux',
        'en', 'et', 'ou', 'the', 'a', 'an', 'of', 'in', 'at', 'to', 'and', 'or',
        'with', 'for', 'on', 'by'
    }

    # Patterns de dates
    DATE_PATTERNS = [
        # YYYY_MM_DD, YYYY-MM-DD, YYYY.MM.DD
        (r'(\d{4})[_\-\.](\d{1,2})[_\-\.](\d{1,2})', 'ymd'),
        # DD_MM_YYYY, DD-MM-YYYY, DD.MM.YYYY
        (r'(\d{1,2})[_\-\.](\d{1,2})[_\-\.](\d{4})', 'dmy'),
        # YYYY_MM, YYYY-MM
        (r'(\d{4})[_\-\s](\d{1,2})(?![_\-\.\d])', 'ym'),
        # MM_YYYY (moins courant)
        (r'(\d{1,2})[_\-\s](\d{4})', 'my'),
        # YYYYMMDD
        (r'(\d{4})(\d{2})(\d{2})', 'ymd_compact'),
        # Année seule
        (r'\b(20\d{2})\b', 'y'),
        (r'\b(19\d{2})\b', 'y'),
    ]

    def __init__(self,
                 template: str = "{Lieu} — {Date}",
                 fallback_template: str = "{Nom}",
                 clean_indices: bool = True,
                 normalize_dates: bool = True,
                 capitalize_words: bool = True):
        """
        Initialise le générateur de titres.

        Args:
            template: Template de titre (ex: "{Lieu} — {Date}", "{Type} {Lieu}")
            fallback_template: Template de secours si données insuffisantes
            clean_indices: Supprimer les indices numériques (01_, 001_, etc.)
            normalize_dates: Normaliser le format des dates
            capitalize_words: Mettre en majuscule la première lettre de chaque mot
        """
        self.template = template
        self.fallback_template = fallback_template
        self.clean_indices = clean_indices
        self.normalize_dates = normalize_dates
        self.capitalize_words = capitalize_words

    def parse_folder_name(self, folder_name: str) -> FolderMetadata:
        """
        Analyse un nom de dossier et extrait les métadonnées.

        Args:
            folder_name: Nom du dossier à analyser

        Returns:
            FolderMetadata avec les informations extraites
        """
        metadata = FolderMetadata(raw_name=folder_name)

        # Nettoyer le nom
        cleaned = self._clean_name(folder_name)

        # Extraire la date
        date_info = self._extract_date(cleaned)
        if date_info:
            metadata.year = date_info.get('year')
            metadata.month = date_info.get('month')
            metadata.day = date_info.get('day')
            # Retirer la date du texte pour analyser le reste
            cleaned = date_info.get('remaining', cleaned)

        # Extraire le type d'événement
        event_info = self._extract_event_type(cleaned)
        if event_info:
            metadata.event_type = event_info.get('type')
            cleaned = event_info.get('remaining', cleaned)

        # Extraire l'appareil
        device_info = self._extract_device(cleaned)
        if device_info:
            metadata.device = device_info.get('device')
            cleaned = device_info.get('remaining', cleaned)

        # Le reste est probablement le lieu
        location = self._extract_location(cleaned)
        if location:
            metadata.location = location

        # Calculer le niveau de confiance
        metadata.confidence = self._calculate_confidence(metadata)

        return metadata

    def _clean_name(self, name: str) -> str:
        """Nettoie un nom de dossier."""
        cleaned = name

        # Supprimer les indices numériques au début (01_, 001_, etc.)
        if self.clean_indices:
            cleaned = re.sub(r'^\d{1,3}[_\-\.\s]+', '', cleaned)
            # Aussi à la fin
            cleaned = re.sub(r'[_\-\.\s]+\d{1,3}$', '', cleaned)

        # Remplacer les séparateurs par des espaces
        cleaned = re.sub(r'[_\-\.]+', ' ', cleaned)

        # Supprimer les espaces multiples
        cleaned = re.sub(r'\s+', ' ', cleaned).strip()

        return cleaned

    def _extract_date(self, text: str) -> Optional[Dict[str, Any]]:
        """Extrait les informations de date du texte."""
        result = {}
        remaining = text

        for pattern, format_type in self.DATE_PATTERNS:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                if format_type == 'ymd':
                    result['year'] = int(match.group(1))
                    result['month'] = int(match.group(2))
                    result['day'] = int(match.group(3))
                elif format_type == 'dmy':
                    result['day'] = int(match.group(1))
                    result['month'] = int(match.group(2))
                    result['year'] = int(match.group(3))
                elif format_type == 'ym':
                    result['year'] = int(match.group(1))
                    result['month'] = int(match.group(2))
                elif format_type == 'my':
                    result['month'] = int(match.group(1))
                    result['year'] = int(match.group(2))
                elif format_type == 'ymd_compact':
                    result['year'] = int(match.group(1))
                    result['month'] = int(match.group(2))
                    result['day'] = int(match.group(3))
                elif format_type == 'y':
                    result['year'] = int(match.group(1))

                # Retirer la date du texte
                remaining = text[:match.start()] + text[match.end():]
                remaining = re.sub(r'\s+', ' ', remaining).strip()
                break

        # Chercher aussi les mois en texte
        if 'month' not in result:
            for month_name, month_num in {**self.MONTHS_FR, **self.MONTHS_EN}.items():
                if month_name in text.lower():
                    result['month'] = month_num
                    remaining = re.sub(rf'\b{month_name}\b', '', remaining, flags=re.IGNORECASE)
                    remaining = re.sub(r'\s+', ' ', remaining).strip()
                    break

        if result:
            result['remaining'] = remaining
            return result
        return None

    def _extract_event_type(self, text: str) -> Optional[Dict[str, str]]:
        """Extrait le type d'événement du texte."""
        text_lower = text.lower()

        for keyword, event_type in self.EVENT_TYPES.items():
            # Chercher le mot complet
            pattern = rf'\b{re.escape(keyword)}\b'
            if re.search(pattern, text_lower):
                remaining = re.sub(pattern, '', text, flags=re.IGNORECASE)
                remaining = re.sub(r'\s+', ' ', remaining).strip()
                return {'type': event_type, 'remaining': remaining}

        return None

    def _extract_device(self, text: str) -> Optional[Dict[str, str]]:
        """Extrait le nom d'appareil du texte."""
        text_lower = text.lower()

        for keyword, device_name in self.DEVICES.items():
            pattern = rf'\b{re.escape(keyword)}\b'
            if re.search(pattern, text_lower):
                remaining = re.sub(pattern, '', text, flags=re.IGNORECASE)
                remaining = re.sub(r'\s+', ' ', remaining).strip()
                return {'device': device_name, 'remaining': remaining}

        return None

    def _extract_location(self, text: str) -> Optional[str]:
        """Extrait le lieu du texte restant."""
        if not text:
            return None

        # Nettoyer les mots vides
        words = text.split()
        filtered = [w for w in words if w.lower() not in self.STOP_WORDS]

        if not filtered:
            return None

        location = ' '.join(filtered)

        # Capitaliser si demandé
        if self.capitalize_words:
            location = self._capitalize_location(location)

        return location

    def _capitalize_location(self, text: str) -> str:
        """Met en majuscule correctement un nom de lieu."""
        words = text.split()
        result = []

        for word in words:
            # Garder les acronymes en majuscules
            if word.isupper() and len(word) <= 3:
                result.append(word)
            # Capitaliser le premier caractère
            else:
                result.append(word.capitalize())

        return ' '.join(result)

    def _calculate_confidence(self, metadata: FolderMetadata) -> float:
        """Calcule le niveau de confiance de l'extraction."""
        score = 0.0
        max_score = 5.0

        if metadata.year:
            score += 1.0
        if metadata.month:
            score += 0.5
        if metadata.day:
            score += 0.5
        if metadata.event_type:
            score += 1.0
        if metadata.location:
            score += 2.0

        return min(score / max_score, 1.0)

    def format_date(self, metadata: FolderMetadata, format_str: str = "%d %B %Y") -> Optional[str]:
        """
        Formate la date extraite.

        Args:
            metadata: Métadonnées avec les infos de date
            format_str: Format de sortie (strftime)

        Returns:
            Date formatée ou None
        """
        if not metadata.year:
            return None

        # Construire une date partielle
        year = metadata.year
        month = metadata.month or 1
        day = metadata.day or 1

        try:
            date = datetime(year, month, day)

            # Si on n'a pas le jour, utiliser un format sans jour
            if not metadata.day:
                if not metadata.month:
                    return str(year)
                else:
                    # Format mois/année
                    months_fr = ['', 'Janvier', 'Février', 'Mars', 'Avril', 'Mai', 'Juin',
                                'Juillet', 'Août', 'Septembre', 'Octobre', 'Novembre', 'Décembre']
                    return f"{months_fr[month]} {year}"

            # Format complet
            months_fr = ['', 'Janvier', 'Février', 'Mars', 'Avril', 'Mai', 'Juin',
                        'Juillet', 'Août', 'Septembre', 'Octobre', 'Novembre', 'Décembre']
            return f"{day} {months_fr[month]} {year}"

        except ValueError:
            return str(year)

    def generate_title(self, folder_path: str) -> str:
        """
        Génère un titre à partir d'un chemin de dossier.

        Args:
            folder_path: Chemin complet du dossier

        Returns:
            Titre généré
        """
        path = Path(folder_path)
        folder_name = path.name

        # Analyser le nom du dossier
        metadata = self.parse_folder_name(folder_name)

        # Si confiance trop basse, utiliser le template de secours
        if metadata.confidence < 0.3:
            return self._apply_fallback_template(folder_name, metadata)

        # Appliquer le template principal
        return self._apply_template(metadata)

    def _apply_template(self, metadata: FolderMetadata) -> str:
        """Applique le template de titre aux métadonnées."""
        result = self.template

        # Remplacements disponibles
        replacements = {
            '{Lieu}': metadata.location or '',
            '{Location}': metadata.location or '',
            '{Type}': metadata.event_type or '',
            '{Event}': metadata.event_type or '',
            '{Date}': self.format_date(metadata) or '',
            '{Année}': str(metadata.year) if metadata.year else '',
            '{Year}': str(metadata.year) if metadata.year else '',
            '{Mois}': self._get_month_name(metadata.month) if metadata.month else '',
            '{Month}': self._get_month_name(metadata.month) if metadata.month else '',
            '{Appareil}': metadata.device or '',
            '{Device}': metadata.device or '',
            '{Activité}': metadata.activity or '',
            '{Activity}': metadata.activity or '',
            '{SousLieu}': metadata.sub_location or '',
            '{SubLocation}': metadata.sub_location or '',
            '{Nom}': metadata.raw_name,
            '{Name}': metadata.raw_name
        }

        for placeholder, value in replacements.items():
            result = result.replace(placeholder, value)

        # Nettoyer les séparateurs orphelins
        result = re.sub(r'\s*[—\-–]\s*$', '', result)  # Fin
        result = re.sub(r'^\s*[—\-–]\s*', '', result)  # Début
        result = re.sub(r'\s*[—\-–]\s*[—\-–]\s*', ' — ', result)  # Doubles
        result = re.sub(r'\s+', ' ', result).strip()

        # Si le résultat est vide, utiliser le fallback
        if not result:
            return self._apply_fallback_template(metadata.raw_name, metadata)

        return result

    def _apply_fallback_template(self, folder_name: str, metadata: FolderMetadata) -> str:
        """Applique le template de secours."""
        cleaned = self._clean_name(folder_name)

        if self.capitalize_words:
            cleaned = self._capitalize_location(cleaned)

        result = self.fallback_template
        result = result.replace('{Nom}', cleaned)
        result = result.replace('{Name}', cleaned)

        return result

    def _get_month_name(self, month: int) -> str:
        """Retourne le nom du mois en français."""
        months = ['', 'Janvier', 'Février', 'Mars', 'Avril', 'Mai', 'Juin',
                  'Juillet', 'Août', 'Septembre', 'Octobre', 'Novembre', 'Décembre']
        if 1 <= month <= 12:
            return months[month]
        return ''

    def analyze_folder_structure(self, root_path: str) -> List[Dict[str, Any]]:
        """
        Analyse la structure complète d'un dossier et génère les titres.

        Args:
            root_path: Chemin racine à analyser

        Returns:
            Liste de dictionnaires avec chemin, métadonnées et titre généré
        """
        results = []
        root = Path(root_path)

        if not root.exists():
            return results

        # Analyser le dossier racine
        root_metadata = self.parse_folder_name(root.name)
        results.append({
            'path': str(root),
            'level': 0,
            'metadata': root_metadata.to_dict(),
            'title': self.generate_title(str(root))
        })

        # Analyser les sous-dossiers
        for item in sorted(root.iterdir()):
            if item.is_dir() and not item.name.startswith('.'):
                self._analyze_recursive(item, results, level=1)

        return results

    def _analyze_recursive(self, path: Path, results: List[Dict], level: int):
        """Analyse récursive des sous-dossiers."""
        metadata = self.parse_folder_name(path.name)
        results.append({
            'path': str(path),
            'level': level,
            'metadata': metadata.to_dict(),
            'title': self.generate_title(str(path))
        })

        # Limiter la profondeur
        if level >= 3:
            return

        for item in sorted(path.iterdir()):
            if item.is_dir() and not item.name.startswith('.'):
                self._analyze_recursive(item, results, level + 1)


# Templates prédéfinis
TITLE_TEMPLATES = {
    "Lieu et Date": "{Lieu} — {Date}",
    "Date et Lieu": "{Date} — {Lieu}",
    "Type et Lieu": "{Type} {Lieu}",
    "Lieu seul": "{Lieu}",
    "Complet": "{Type} {Lieu} — {Date}",
    "Nom original": "{Nom}"
}


def get_template_names() -> List[str]:
    """Retourne la liste des templates disponibles."""
    return list(TITLE_TEMPLATES.keys())


def get_template(name: str) -> str:
    """Retourne un template par son nom."""
    return TITLE_TEMPLATES.get(name, TITLE_TEMPLATES["Lieu et Date"])
