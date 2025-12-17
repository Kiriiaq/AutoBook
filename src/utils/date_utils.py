"""
Utilitaires pour la gestion des dates.
"""

from datetime import datetime


def parse_date(date_value) -> datetime:
    """
    Convertit un timestamp Unix en objet datetime.

    Args:
        date_value: Timestamp Unix (string ou float)

    Returns:
        datetime: Objet datetime correspondant au timestamp
    """
    timestamp = float(date_value)
    return datetime.fromtimestamp(timestamp)
