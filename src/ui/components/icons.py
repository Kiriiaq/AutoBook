"""IconLoader Lucide-style pour AutoBook.

Dessine des icones vectorielles avec PIL (stroke 1.5, viewBox 24).
Une seule famille, coherente, monochrome, en couleur configurable.
Fallback Unicode si Pillow indisponible.
"""

from __future__ import annotations

import logging
from functools import lru_cache
from typing import Optional

try:
    from PIL import Image, ImageDraw, ImageTk
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

logger = logging.getLogger(__name__)


# Glyphes Unicode de fallback
ICON_FALLBACK = {
    "folder-open": "📁", "folder-output": "📁", "folder-input": "📂",
    "folder": "📁",
    "file-output": "📄", "file": "📄", "save": "💾",
    "layout-grid": "▦", "layout": "▦",
    "image": "🖼", "image-plus": "🖼", "images": "🖼",
    "palette": "🎨", "type": "Aa",
    "printer": "🖨", "cpu": "⚙",
    "align-center": "≡", "align-left": "⊏", "align-right": "⊐",
    "frame": "▣", "droplets": "◐", "droplet": "◐",
    "list-tree": "≣", "list": "≣",
    "sliders": "⋮⋮", "wand-2": "✨", "wand": "✨", "sparkles": "✨",
    "check": "✓", "check-circle": "✓",
    "x": "×", "x-circle": "✕",
    "info": "ⓘ", "play": "▶",
    "chevron-left": "‹", "chevron-right": "›",
    "chevron-down": "▾", "chevron-up": "▴",
    "rotate-ccw": "↺", "user": "👤", "users": "👥",
    "tools": "🛠", "wrench": "🔧",
    "eye": "👁", "rocket": "🚀",
    "alert-triangle": "⚠", "alert-circle": "⚠",
    "preview": "👁", "edit": "✎",
    "plus": "+", "minus": "−", "trash": "🗑",
    "copy": "⎘", "settings": "⚙",
    "zap": "⚡", "clock": "⏱",
    "pin": "📌", "drag": "⋮⋮",
    "library": "📚", "book": "📖",
    "moon": "☾", "sun": "☼",
    "search": "⌕", "magnifier": "⌕", "find": "⌕",
}


# ----------------------------------------------------------------------------
# Drawers (canvas, color, size) -> None
# ----------------------------------------------------------------------------

def _w(size):
    return max(1, int(1.5 * size / 24))


def _draw_folder(d, c, s):
    u = s / 24
    d.rounded_rectangle([(2 * u, 6 * u), (22 * u, 20 * u)],
                         radius=int(2 * u), outline=c, width=_w(s))
    d.line([(2 * u, 6 * u), (10 * u, 6 * u), (12 * u, 4 * u), (2 * u, 4 * u)],
            fill=c, width=_w(s))


def _draw_image(d, c, s):
    u = s / 24
    d.rounded_rectangle([(3 * u, 3 * u), (21 * u, 21 * u)],
                         radius=int(2 * u), outline=c, width=_w(s))
    d.ellipse([(8 * u, 7 * u), (12 * u, 11 * u)], outline=c, width=_w(s))
    d.line([(5 * u, 19 * u), (10 * u, 13 * u), (14 * u, 17 * u),
             (19 * u, 11 * u), (21 * u, 13 * u)], fill=c, width=_w(s))


def _draw_layout(d, c, s):
    u = s / 24
    d.rounded_rectangle([(3 * u, 3 * u), (21 * u, 21 * u)],
                         radius=int(2 * u), outline=c, width=_w(s))
    d.line([(3 * u, 9 * u), (21 * u, 9 * u)], fill=c, width=_w(s))
    d.line([(9 * u, 9 * u), (9 * u, 21 * u)], fill=c, width=_w(s))


def _draw_palette(d, c, s):
    u = s / 24
    d.ellipse([(2 * u, 2 * u), (22 * u, 22 * u)], outline=c, width=_w(s))
    for cx, cy in [(7, 8), (12, 6), (17, 8), (17, 14)]:
        d.ellipse([((cx - 1.2) * u, (cy - 1.2) * u),
                    ((cx + 1.2) * u, (cy + 1.2) * u)],
                   outline=c, width=_w(s))


def _draw_type(d, c, s):
    u = s / 24
    d.line([(4 * u, 7 * u), (4 * u, 5 * u), (20 * u, 5 * u), (20 * u, 7 * u)],
            fill=c, width=_w(s))
    d.line([(12 * u, 5 * u), (12 * u, 19 * u)], fill=c, width=_w(s))
    d.line([(8 * u, 19 * u), (16 * u, 19 * u)], fill=c, width=_w(s))


def _draw_printer(d, c, s):
    u = s / 24
    d.line([(6 * u, 9 * u), (6 * u, 2 * u), (18 * u, 2 * u), (18 * u, 9 * u)],
            fill=c, width=_w(s))
    d.rounded_rectangle([(4 * u, 9 * u), (20 * u, 18 * u)],
                         radius=int(2 * u), outline=c, width=_w(s))
    d.rounded_rectangle([(6 * u, 14 * u), (18 * u, 22 * u)],
                         radius=int(1 * u), outline=c, width=_w(s))


def _draw_cpu(d, c, s):
    u = s / 24
    d.rounded_rectangle([(4 * u, 4 * u), (20 * u, 20 * u)],
                         radius=int(2 * u), outline=c, width=_w(s))
    d.rounded_rectangle([(9 * u, 9 * u), (15 * u, 15 * u)],
                         radius=int(1 * u), outline=c, width=_w(s))
    for i in range(4):
        off = (7 + i * 4) * u
        d.line([(off, 1 * u), (off, 4 * u)], fill=c, width=_w(s))
        d.line([(off, 20 * u), (off, 23 * u)], fill=c, width=_w(s))
        d.line([(1 * u, off), (4 * u, off)], fill=c, width=_w(s))
        d.line([(20 * u, off), (23 * u, off)], fill=c, width=_w(s))


def _draw_align(d, c, s):
    u = s / 24
    d.line([(7 * u, 6 * u), (17 * u, 6 * u)], fill=c, width=_w(s))
    d.line([(3 * u, 12 * u), (21 * u, 12 * u)], fill=c, width=_w(s))
    d.line([(7 * u, 18 * u), (17 * u, 18 * u)], fill=c, width=_w(s))


def _draw_frame(d, c, s):
    u = s / 24
    d.rectangle([(3 * u, 3 * u), (21 * u, 21 * u)], outline=c, width=_w(s))
    d.rectangle([(7 * u, 7 * u), (17 * u, 17 * u)], outline=c, width=_w(s))


def _draw_droplet(d, c, s):
    u = s / 24
    d.polygon([(12 * u, 2 * u), (5 * u, 13 * u), (12 * u, 22 * u),
                (19 * u, 13 * u)], outline=c, width=_w(s))


def _draw_list(d, c, s):
    u = s / 24
    for y in (6, 12, 18):
        d.ellipse([(3.5 * u, (y - 1) * u), (5.5 * u, (y + 1) * u)], fill=c)
        d.line([(8 * u, y * u), (20 * u, y * u)], fill=c, width=_w(s))


def _draw_sliders(d, c, s):
    u = s / 24
    for y, knob in [(6, 14), (12, 8), (18, 16)]:
        d.line([(3 * u, y * u), (21 * u, y * u)], fill=c, width=_w(s))
        d.ellipse([((knob - 1.5) * u, (y - 1.5) * u),
                    ((knob + 1.5) * u, (y + 1.5) * u)],
                   outline=c, fill="white", width=_w(s))


def _draw_wand(d, c, s):
    u = s / 24
    d.line([(4 * u, 20 * u), (20 * u, 4 * u)], fill=c, width=_w(s))
    for x, y in [(8, 4), (4, 8), (20, 16), (16, 20)]:
        d.line([((x - 1) * u, y * u), ((x + 1) * u, y * u)], fill=c, width=_w(s))
        d.line([(x * u, (y - 1) * u), (x * u, (y + 1) * u)], fill=c, width=_w(s))


def _draw_check(d, c, s):
    u = s / 24
    d.line([(5 * u, 12 * u), (10 * u, 17 * u), (19 * u, 7 * u)],
            fill=c, width=max(2, int(2 * u)))


def _draw_save(d, c, s):
    u = s / 24
    d.rounded_rectangle([(3 * u, 3 * u), (21 * u, 21 * u)],
                         radius=int(2 * u), outline=c, width=_w(s))
    d.rectangle([(7 * u, 3 * u), (17 * u, 9 * u)], outline=c, width=_w(s))
    d.rectangle([(7 * u, 13 * u), (17 * u, 21 * u)], outline=c, width=_w(s))


def _draw_eye(d, c, s):
    u = s / 24
    d.ellipse([(2 * u, 6 * u), (22 * u, 18 * u)], outline=c, width=_w(s))
    d.ellipse([(9 * u, 9 * u), (15 * u, 15 * u)], outline=c, width=_w(s))


def _draw_rocket(d, c, s):
    u = s / 24
    d.polygon([(12 * u, 2 * u), (16 * u, 10 * u), (16 * u, 18 * u),
                (8 * u, 18 * u), (8 * u, 10 * u)], outline=c, width=_w(s))
    d.ellipse([(10 * u, 9 * u), (14 * u, 13 * u)], outline=c, width=_w(s))
    d.line([(8 * u, 18 * u), (5 * u, 22 * u)], fill=c, width=_w(s))
    d.line([(16 * u, 18 * u), (19 * u, 22 * u)], fill=c, width=_w(s))


def _draw_plus(d, c, s):
    u = s / 24
    d.line([(12 * u, 5 * u), (12 * u, 19 * u)], fill=c, width=max(2, int(2 * u)))
    d.line([(5 * u, 12 * u), (19 * u, 12 * u)], fill=c, width=max(2, int(2 * u)))


def _draw_x(d, c, s):
    u = s / 24
    d.line([(5 * u, 5 * u), (19 * u, 19 * u)], fill=c, width=max(2, int(2 * u)))
    d.line([(19 * u, 5 * u), (5 * u, 19 * u)], fill=c, width=max(2, int(2 * u)))


def _draw_trash(d, c, s):
    u = s / 24
    d.line([(3 * u, 6 * u), (21 * u, 6 * u)], fill=c, width=_w(s))
    d.line([(8 * u, 6 * u), (8 * u, 4 * u), (16 * u, 4 * u), (16 * u, 6 * u)],
            fill=c, width=_w(s))
    d.rounded_rectangle([(6 * u, 7 * u), (18 * u, 21 * u)],
                         radius=int(1 * u), outline=c, width=_w(s))
    d.line([(10 * u, 11 * u), (10 * u, 17 * u)], fill=c, width=_w(s))
    d.line([(14 * u, 11 * u), (14 * u, 17 * u)], fill=c, width=_w(s))


def _draw_copy(d, c, s):
    u = s / 24
    d.rounded_rectangle([(8 * u, 8 * u), (20 * u, 20 * u)],
                         radius=int(2 * u), outline=c, width=_w(s))
    d.line([(4 * u, 4 * u), (4 * u, 16 * u), (16 * u, 16 * u), (16 * u, 4 * u),
             (4 * u, 4 * u)], fill=c, width=_w(s))


def _draw_library(d, c, s):
    u = s / 24
    for i, x in enumerate([4, 9, 14]):
        d.rectangle([(x * u, 4 * u), ((x + 3) * u, 20 * u)],
                     outline=c, width=_w(s))


def _draw_zap(d, c, s):
    u = s / 24
    d.polygon([(13 * u, 2 * u), (3 * u, 14 * u), (12 * u, 14 * u),
                (11 * u, 22 * u), (21 * u, 10 * u), (12 * u, 10 * u)],
               outline=c, width=_w(s))


def _draw_alert(d, c, s):
    u = s / 24
    d.polygon([(12 * u, 2 * u), (22 * u, 20 * u), (2 * u, 20 * u)],
               outline=c, width=_w(s))
    d.line([(12 * u, 9 * u), (12 * u, 14 * u)],
            fill=c, width=max(2, int(2 * u)))
    d.ellipse([(11 * u, 16 * u), (13 * u, 18 * u)], fill=c)


def _draw_user(d, c, s):
    u = s / 24
    d.ellipse([(8 * u, 4 * u), (16 * u, 12 * u)], outline=c, width=_w(s))
    d.line([(4 * u, 20 * u), (4 * u, 18 * u), (20 * u, 18 * u), (20 * u, 20 * u)],
            fill=c, width=_w(s))
    d.line([(4 * u, 20 * u), (20 * u, 20 * u)], fill=c, width=_w(s))


def _draw_settings(d, c, s):
    u = s / 24
    d.ellipse([(9 * u, 9 * u), (15 * u, 15 * u)], outline=c, width=_w(s))
    for ang in range(0, 360, 60):
        import math
        a = math.radians(ang)
        x1, y1 = 12 * u + 7 * u * math.cos(a), 12 * u + 7 * u * math.sin(a)
        x2, y2 = 12 * u + 10 * u * math.cos(a), 12 * u + 10 * u * math.sin(a)
        d.line([(x1, y1), (x2, y2)], fill=c, width=_w(s))


def _draw_tools(d, c, s):
    u = s / 24
    d.line([(6 * u, 18 * u), (18 * u, 6 * u)], fill=c, width=max(2, int(2 * u)))
    d.line([(15 * u, 3 * u), (21 * u, 9 * u)], fill=c, width=max(2, int(2 * u)))


def _draw_search(d, c, s):
    """Loupe Lucide-like : cercle marque + manche epais.

    Trait du cercle epaissi (stroke 2x) et manche plus visible (stroke 2.5x)
    pour rester lisible meme a 16 px. On dessine le manche en 2 segments
    (interieur + exterieur) pour effet d'epaisseur naturel.
    """
    u = s / 24
    stroke = max(2, int(2.2 * u))
    # Cercle de la loupe (centre 10,10 rayon 6) — un peu plus petit pour
    # laisser plus de place au manche, ce qui rend l'icone reconnaissable.
    d.ellipse([(3.5 * u, 3.5 * u), (16.5 * u, 16.5 * u)],
                outline=c, width=stroke)
    # Manche : partant du bord bas-droit du cercle, allant vers 21,21
    handle_stroke = max(3, int(2.8 * u))
    d.line([(15 * u, 15 * u), (21 * u, 21 * u)],
            fill=c, width=handle_stroke)


_DRAWERS = {
    "folder": _draw_folder, "folder-open": _draw_folder,
    "folder-output": _draw_folder, "folder-input": _draw_folder,
    "image": _draw_image, "image-plus": _draw_image, "images": _draw_image,
    "layout-grid": _draw_layout, "layout": _draw_layout,
    "palette": _draw_palette,
    "type": _draw_type,
    "printer": _draw_printer,
    "cpu": _draw_cpu,
    "align-center": _draw_align, "align-left": _draw_align, "align-right": _draw_align,
    "frame": _draw_frame,
    "droplets": _draw_droplet, "droplet": _draw_droplet,
    "list-tree": _draw_list, "list": _draw_list,
    "sliders": _draw_sliders,
    "wand-2": _draw_wand, "wand": _draw_wand, "sparkles": _draw_wand,
    "check": _draw_check, "check-circle": _draw_check,
    "save": _draw_save, "file-output": _draw_save, "file": _draw_save,
    "eye": _draw_eye, "preview": _draw_eye,
    "rocket": _draw_rocket,
    "plus": _draw_plus,
    "x": _draw_x, "x-circle": _draw_x,
    "trash": _draw_trash,
    "copy": _draw_copy,
    "library": _draw_library, "book": _draw_library,
    "zap": _draw_zap,
    "alert-triangle": _draw_alert, "alert-circle": _draw_alert,
    "user": _draw_user,
    "settings": _draw_settings,
    "tools": _draw_tools, "wrench": _draw_tools,
    "search": _draw_search, "magnifier": _draw_search, "find": _draw_search,
}


class IconLoader:
    """Genere des icones reutilisables pour CTk."""

    @staticmethod
    @lru_cache(maxsize=256)
    def get(name: str, size: int = 20, color: str = "#475569") -> Optional[object]:
        """Retourne CTkImage si Pillow dispo, sinon None (utiliser fallback_text)."""
        if not HAS_PIL:
            return None
        try:
            import customtkinter as ctk
        except ImportError:
            return None

        drawer = _DRAWERS.get(name)
        if drawer is None:
            return None

        img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        try:
            drawer(draw, color, size)
        except Exception as exc:
            logger.debug("Failed drawing %s: %s", name, exc)
            return None

        try:
            return ctk.CTkImage(light_image=img, dark_image=img, size=(size, size))
        except Exception:
            try:
                return ImageTk.PhotoImage(img)
            except Exception:
                return None

    @staticmethod
    def fallback_text(name: str) -> str:
        return ICON_FALLBACK.get(name, "•")
