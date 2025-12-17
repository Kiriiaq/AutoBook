"""
Utilitaires pour la manipulation de fichiers JSON.
"""

import json
from pathlib import Path


def load_json_from_file(path: Path) -> dict:
    """
    Charge un fichier JSON avec support Unicode.

    Args:
        path: Chemin vers le fichier JSON

    Returns:
        dict: Contenu du fichier JSON parsé
    """
    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def save_json_to_file(data: dict, path: Path, indent: int = 4) -> None:
    """
    Sauvegarde des données dans un fichier JSON.

    Args:
        data: Données à sauvegarder
        path: Chemin vers le fichier de destination
        indent: Nombre d'espaces pour l'indentation (par défaut: 4)
    """
    with open(path, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=indent, ensure_ascii=False)
