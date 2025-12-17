"""
Utilitaires pour la gestion des chemins de fichiers.
"""

import re
import unicodedata
from pathlib import Path
from typing import List


def clean_folder_name(name: str) -> str:
    """
    Nettoie un nom de dossier en supprimant les caractères spéciaux et accents.

    Args:
        name: Nom du dossier à nettoyer

    Returns:
        str: Nom nettoyé et normalisé
    """
    if not name:
        return ""

    name = ''.join(
        c for c in unicodedata.normalize('NFD', name)
        if unicodedata.category(c) != 'Mn'
    )

    special_chars = r'[#&()[\]{}<>!@$%^*+=|\\:;\'",?~`]'
    cleaned = re.sub(special_chars, '', name)
    cleaned = cleaned.replace(' ', '-')
    cleaned = re.sub(r'\-+', '-', cleaned)
    cleaned = cleaned.strip('-')

    return cleaned.lower()


def list_files_in_folder(folder_path: Path, dir_has_to_exist: bool = True) -> List[Path]:
    """
    Liste tous les fichiers d'un dossier et de ses sous-dossiers.

    Args:
        folder_path: Chemin du dossier à parcourir
        dir_has_to_exist: Si True, lève une exception si le dossier n'existe pas

    Returns:
        List[Path]: Liste des chemins de fichiers trouvés
    """
    folder = Path(folder_path)
    if not folder.is_dir():
        if dir_has_to_exist:
            raise NotADirectoryError(f"{folder_path} n'est pas un dossier valide")
        return []

    return [item for item in folder.rglob("*") if item.is_file()]
