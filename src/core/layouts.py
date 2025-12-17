"""
Module de disposition des photos pour la génération PDF.

Ce module gère les calculs de positionnement et de dimensionnement
des photos sur les pages PDF selon différentes configurations de grille.
"""

from dataclasses import dataclass
from typing import List, Tuple, Optional
from pathlib import Path
import math


@dataclass
class PhotoInfo:
    """Informations sur une photo pour le layout."""
    path: Path
    aspect_ratio: float
    is_landscape: bool

    @classmethod
    def from_tuple(cls, data: Tuple[Path, float, bool]) -> 'PhotoInfo':
        """Crée une instance depuis un tuple (path, ratio, is_landscape)."""
        return cls(path=data[0], aspect_ratio=data[1], is_landscape=data[2])


@dataclass
class PhotoPlacement:
    """Position et dimensions calculées pour une photo."""
    path: Path
    x: float
    y: float
    width: float
    height: float


@dataclass
class PageDimensions:
    """Dimensions de la page et espaces utilisables."""
    width: float
    height: float
    margin: float
    spacing: float

    @property
    def usable_width(self) -> float:
        return self.width - 2 * self.margin

    @property
    def usable_height(self) -> float:
        return self.height - 2 * self.margin

    @property
    def center_x(self) -> float:
        return self.width / 2

    @property
    def center_y(self) -> float:
        return self.height / 2


class GridCalculator:
    """Calcule les dispositions en grille pour les photos."""

    # Configurations de grille optimales selon le nombre de photos
    GRID_CONFIGS = {
        1: (1, 1),
        2: (2, 1),
        3: (3, 1),
        4: (2, 2),
        5: (3, 2),
        6: (3, 2),
        7: (3, 3),
        8: (3, 3),
        9: (3, 3),
        10: (4, 3),
    }

    @classmethod
    def get_grid_size(cls, num_photos: int) -> Tuple[int, int]:
        """Retourne (cols, rows) pour un nombre de photos donné."""
        if num_photos in cls.GRID_CONFIGS:
            return cls.GRID_CONFIGS[num_photos]
        # Pour plus de 10 photos, calcul dynamique
        cols = min(4, num_photos)
        rows = math.ceil(num_photos / cols)
        return (cols, rows)

    @classmethod
    def calculate_cell_size(cls, page: PageDimensions, cols: int, rows: int) -> Tuple[float, float]:
        """Calcule la taille d'une cellule de la grille."""
        cell_width = (page.usable_width - (cols - 1) * page.spacing) / cols
        cell_height = (page.usable_height - (rows - 1) * page.spacing) / rows
        return (cell_width, cell_height)


class PhotoSizer:
    """Calcule les dimensions optimales des photos."""

    # Utiliser 100% de la cellule car l'espacement est déjà dans le calcul de grille
    PHOTO_SCALE = 1.0

    @classmethod
    def fit_to_cell(cls, aspect_ratio: float, cell_width: float, cell_height: float,
                    scale: float = None) -> Tuple[float, float]:
        """
        Calcule les dimensions pour qu'une photo tienne dans une cellule.
        La photo remplit la cellule au maximum tout en préservant son ratio.

        Returns:
            (width, height) de la photo
        """
        if scale is None:
            scale = cls.PHOTO_SCALE

        cell_ratio = cell_width / cell_height

        if aspect_ratio > cell_ratio:
            # Photo plus large que la cellule -> contrainte par largeur
            width = cell_width * scale
            height = width / aspect_ratio
        else:
            # Photo plus haute que la cellule -> contrainte par hauteur
            height = cell_height * scale
            width = height * aspect_ratio

        return (width, height)

    @classmethod
    def fit_single_photo(cls, aspect_ratio: float, is_landscape: bool,
                         usable_width: float, usable_height: float) -> Tuple[float, float]:
        """Calcule les dimensions pour une photo unique centrée."""
        if is_landscape:
            scale_w, scale_h = 0.9, 0.9
        else:
            scale_w, scale_h = 0.7, 0.9

        if aspect_ratio * usable_height * scale_h <= usable_width * scale_w:
            height = usable_height * scale_h
            width = height * aspect_ratio
        else:
            width = usable_width * scale_w
            height = width / aspect_ratio

        return (width, height)


class LayoutEngine:
    """Moteur de calcul des layouts de photos."""

    def __init__(self, page: PageDimensions):
        self.page = page
        self.grid_calc = GridCalculator()
        self.sizer = PhotoSizer()

    def calculate_grid_layout(self, photos: List[PhotoInfo]) -> List[PhotoPlacement]:
        """
        Calcule le layout en grille pour une liste de photos.

        Args:
            photos: Liste des informations photos

        Returns:
            Liste des placements calculés
        """
        num_photos = len(photos)
        if num_photos == 0:
            return []

        # Cas spécial: une seule photo
        if num_photos == 1:
            return self._layout_single(photos[0])

        # Grille standard
        cols, rows = self.grid_calc.get_grid_size(num_photos)
        cell_width, cell_height = self.grid_calc.calculate_cell_size(self.page, cols, rows)

        placements = []
        for i, photo in enumerate(photos):
            row = i // cols
            col = i % cols

            # Dimensions de la photo
            width, height = self.sizer.fit_to_cell(
                photo.aspect_ratio, cell_width, cell_height
            )

            # Position de la cellule
            cell_x = self.page.margin + col * (cell_width + self.page.spacing)
            cell_y = (self.page.height - self.page.margin - cell_height
                      - row * (cell_height + self.page.spacing))

            # Centrer la photo dans sa cellule
            x = cell_x + (cell_width - width) / 2
            y = cell_y + (cell_height - height) / 2

            placements.append(PhotoPlacement(
                path=photo.path, x=x, y=y, width=width, height=height
            ))

        return placements

    def _layout_single(self, photo: PhotoInfo) -> List[PhotoPlacement]:
        """Layout pour une photo unique centrée."""
        width, height = self.sizer.fit_single_photo(
            photo.aspect_ratio,
            photo.is_landscape,
            self.page.usable_width,
            self.page.usable_height
        )

        x = self.page.margin + (self.page.usable_width - width) / 2
        y = self.page.margin + (self.page.usable_height - height) / 2

        return [PhotoPlacement(path=photo.path, x=x, y=y, width=width, height=height)]

    def calculate_two_columns(self, photos: List[PhotoInfo]) -> List[PhotoPlacement]:
        """Layout pour deux photos côte à côte."""
        if len(photos) != 2:
            return self.calculate_grid_layout(photos)

        spacing = self.page.spacing
        max_width = (self.page.usable_width - spacing) / 2 * 0.95

        placements = []
        widths = []
        heights = []

        for photo in photos:
            width = max_width
            height = width / photo.aspect_ratio
            widths.append(width)
            heights.append(height)

        # Centrer horizontalement
        total_width = sum(widths) + spacing
        x_start = self.page.margin + (self.page.usable_width - total_width) / 2

        # Centrer verticalement
        max_height = max(heights)
        center_y = self.page.center_y

        x_pos = x_start
        for i, (photo, width, height) in enumerate(zip(photos, widths, heights)):
            y = center_y - height / 2
            placements.append(PhotoPlacement(
                path=photo.path, x=x_pos, y=y, width=width, height=height
            ))
            x_pos += width + spacing

        return placements

    def calculate_two_rows(self, photos: List[PhotoInfo]) -> List[PhotoPlacement]:
        """Layout pour deux photos empilées verticalement."""
        if len(photos) != 2:
            return self.calculate_grid_layout(photos)

        spacing = self.page.spacing
        max_height = (self.page.usable_height - spacing) / 2

        placements = []
        center_y = self.page.center_y

        for i, photo in enumerate(photos):
            # Calculer dimensions
            height_if_max = max_height
            width_if_max = height_if_max * photo.aspect_ratio

            if width_if_max <= self.page.usable_width * 0.9:
                height = height_if_max
                width = width_if_max
            else:
                width = self.page.usable_width * 0.9
                height = width / photo.aspect_ratio

            # Centrer horizontalement
            x = self.page.center_x - width / 2

            # Position verticale
            if i == 0:
                y = center_y + spacing / 2
            else:
                y = center_y - spacing / 2 - height

            placements.append(PhotoPlacement(
                path=photo.path, x=x, y=y, width=width, height=height
            ))

        return placements


class InnerAlignmentEngine:
    """Applique l'alignement 'inner' (bords intérieurs vers le centre)."""

    def __init__(self, page: PageDimensions):
        self.page = page

    def apply(self, placements: List[PhotoPlacement], cols: int, rows: int) -> List[PhotoPlacement]:
        """
        Réaligne les photos pour que leurs bords intérieurs soient au centre.

        Args:
            placements: Placements originaux
            cols: Nombre de colonnes
            rows: Nombre de rangées

        Returns:
            Nouveaux placements alignés
        """
        if not placements or len(placements) < 2:
            return placements

        half_spacing = self.page.spacing / 2
        new_placements = []

        for i, p in enumerate(placements):
            row = i // cols
            col = i % cols

            # Calcul X - aligner bords intérieurs
            if cols == 1:
                x = self.page.center_x - p.width / 2
            elif cols == 2:
                if col == 0:
                    x = self.page.center_x - half_spacing - p.width
                else:
                    x = self.page.center_x + half_spacing
            else:
                # Pour 3+ colonnes
                if col < cols / 2:
                    x = self.page.center_x - half_spacing - p.width - (cols // 2 - 1 - col) * (p.width + self.page.spacing)
                else:
                    x = self.page.center_x + half_spacing + (col - cols // 2) * (p.width + self.page.spacing)

            # Calcul Y - aligner bords intérieurs
            if rows == 1:
                y = self.page.center_y - p.height / 2
            elif rows == 2:
                if row == 0:
                    y = self.page.center_y + half_spacing
                else:
                    y = self.page.center_y - half_spacing - p.height
            else:
                # Pour 3+ rangées
                if row < rows / 2:
                    y = self.page.center_y + half_spacing + (rows // 2 - 1 - row) * (p.height + self.page.spacing)
                else:
                    y = self.page.center_y - half_spacing - p.height - (row - rows // 2) * (p.height + self.page.spacing)

            new_placements.append(PhotoPlacement(
                path=p.path, x=x, y=y, width=p.width, height=p.height
            ))

        return new_placements


class GlobalAlignmentEngine:
    """Applique l'alignement global (gauche/centre/droite, haut/centre/bas)."""

    def __init__(self, page: PageDimensions):
        self.page = page

    def apply(self, placements: List[PhotoPlacement],
              h_align: str = "center", v_align: str = "center") -> List[PhotoPlacement]:
        """
        Applique un alignement global à toutes les photos.

        Args:
            placements: Placements originaux
            h_align: "left", "center", ou "right"
            v_align: "top", "center", ou "bottom"

        Returns:
            Nouveaux placements alignés
        """
        if not placements:
            return placements

        # Calculer le bounding box
        min_x = min(p.x for p in placements)
        max_x = max(p.x + p.width for p in placements)
        min_y = min(p.y for p in placements)
        max_y = max(p.y + p.height for p in placements)

        content_width = max_x - min_x
        content_height = max_y - min_y

        # Calculer les décalages
        if h_align == "left":
            offset_x = self.page.margin - min_x
        elif h_align == "right":
            offset_x = (self.page.width - self.page.margin - content_width) - min_x
        else:  # center
            offset_x = (self.page.width - content_width) / 2 - min_x

        if v_align == "top":
            offset_y = (self.page.height - self.page.margin - content_height) - min_y
        elif v_align == "bottom":
            offset_y = self.page.margin - min_y
        else:  # center
            offset_y = (self.page.height - content_height) / 2 - min_y

        # Appliquer les décalages
        return [
            PhotoPlacement(
                path=p.path,
                x=p.x + offset_x,
                y=p.y + offset_y,
                width=p.width,
                height=p.height
            )
            for p in placements
        ]
