"""
Utilitaires de style pour le générateur PDF.
"""

from reportlab.lib.colors import HexColor, Color
from reportlab.pdfgen.canvas import Canvas
from typing import Tuple


def hex_to_color(hex_color: str) -> Color:
    """
    Convertit une couleur hexadécimale en objet Color ReportLab.

    Args:
        hex_color: Couleur au format #RRGGBB

    Returns:
        Objet Color ReportLab
    """
    return HexColor(hex_color)


def draw_rounded_rect(canvas: Canvas, x: float, y: float, width: float, height: float,
                      radius: float, fill: bool = False, stroke: bool = True):
    """
    Dessine un rectangle avec des coins arrondis.

    Args:
        canvas: Canvas ReportLab
        x, y: Position du coin inférieur gauche
        width, height: Dimensions du rectangle
        radius: Rayon des coins arrondis
        fill: Remplir le rectangle
        stroke: Tracer le contour
    """
    path = canvas.beginPath()

    # Coins arrondis
    path.moveTo(x + radius, y)
    path.lineTo(x + width - radius, y)
    path.arcTo(x + width - radius, y, x + width, y + radius, startAng=270, extent=90)
    path.lineTo(x + width, y + height - radius)
    path.arcTo(x + width - radius, y + height - radius, x + width, y + height, startAng=0, extent=90)
    path.lineTo(x + radius, y + height)
    path.arcTo(x, y + height - radius, x + radius, y + height, startAng=90, extent=90)
    path.lineTo(x, y + radius)
    path.arcTo(x, y, x + radius, y + radius, startAng=180, extent=90)
    path.close()

    canvas.drawPath(path, fill=fill, stroke=stroke)


def draw_photo_with_border(canvas: Canvas, image_path: str, x: float, y: float,
                           width: float, height: float,
                           border_width: float = 0, border_color: str = "#000000",
                           border_radius: float = 0):
    """
    Dessine une photo avec bordure optionnelle.

    Args:
        canvas: Canvas ReportLab
        image_path: Chemin de l'image
        x, y: Position
        width, height: Dimensions
        border_width: Largeur de la bordure (0 = pas de bordure)
        border_color: Couleur de la bordure (hex)
        border_radius: Rayon des coins arrondis (0 = coins carrés)
    """
    if border_width > 0:
        # Dessiner la bordure
        canvas.setStrokeColor(hex_to_color(border_color))
        canvas.setLineWidth(border_width)

        if border_radius > 0:
            draw_rounded_rect(canvas, x - border_width/2, y - border_width/2,
                            width + border_width, height + border_width,
                            border_radius, fill=False, stroke=True)
        else:
            canvas.rect(x - border_width/2, y - border_width/2,
                       width + border_width, height + border_width)

    # Dessiner l'image (pour les coins arrondis, il faudrait utiliser un masque)
    canvas.drawImage(image_path, x, y, width=width, height=height,
                    preserveAspectRatio=True, mask='auto')


def draw_shadow(canvas: Canvas, x: float, y: float, width: float, height: float,
               offset: Tuple[float, float] = (2, 2), blur: float = 4,
               opacity: float = 0.3):
    """
    Dessine une ombre portée simple.

    Args:
        canvas: Canvas ReportLab
        x, y: Position de l'élément
        width, height: Dimensions de l'élément
        offset: Décalage de l'ombre (x, y)
        blur: Rayon de flou (approximé)
        opacity: Opacité de l'ombre (0-1)
    """
    # Ombre simple sans flou (ReportLab ne supporte pas le flou natif)
    canvas.saveState()
    canvas.setFillColorRGB(0, 0, 0, alpha=opacity)
    canvas.rect(x + offset[0], y - offset[1], width, height, fill=True, stroke=False)
    canvas.restoreState()


def draw_watermark(canvas: Canvas, text: str, x: float, y: float,
                   font_name: str = "Helvetica", font_size: int = 36,
                   opacity: float = 0.3, angle: float = 45,
                   color: str = "#888888"):
    """
    Dessine un filigrane sur la page.

    Args:
        canvas: Canvas ReportLab
        text: Texte du filigrane
        x, y: Position centrale du filigrane
        font_name: Nom de la police
        font_size: Taille de la police
        opacity: Opacité (0-1)
        angle: Angle de rotation (degrés)
        color: Couleur (hex)
    """
    canvas.saveState()
    canvas.setFillColor(hex_to_color(color), alpha=opacity)
    canvas.setFont(font_name, font_size)
    canvas.translate(x, y)
    canvas.rotate(angle)

    # Centrer le texte
    text_width = canvas.stringWidth(text, font_name, font_size)
    canvas.drawString(-text_width/2, -font_size/3, text)

    canvas.restoreState()


def apply_theme_colors(canvas: Canvas, theme: dict, element: str = "primary"):
    """
    Applique les couleurs d'un thème.

    Args:
        canvas: Canvas ReportLab
        theme: Dictionnaire de thème avec clés de couleur
        element: Type d'élément ("primary", "secondary", "accent", "text", "background")
    """
    color_key = f"{element}_color"
    if color_key in theme:
        color = hex_to_color(theme[color_key])
        canvas.setFillColor(color)
        canvas.setStrokeColor(color)
