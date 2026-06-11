"""Listes de choix retirées de src/ui/components/choice_presets.py (M-04, audit 2026-06-11).

Ces OptionChoice (et leurs drawers dédiés) n'étaient référencées par aucune
carte de l'IHM : elles étaient seulement importées puis ré-exportées. Le
fichier n'est pas importable tel quel (il dépend de `src.ui.components`) ;
il sert de référence si l'une de ces familles de choix doit être réintroduite.
"""

from src.ui.components.design_system import COLORS
from src.ui.components.option_card import OptionChoice


def _draw_landscape(c, w, h):
    c.create_rectangle(w * 0.10, h * 0.30, w * 0.90, h * 0.70,
                        fill=COLORS["primary_subtle"],
                        outline=COLORS["primary"], width=1)
    c.create_text(w * 0.50, h * 0.50, text="Paysage",
                   font=("Segoe UI", 9, "bold"), fill=COLORS["primary"])


def _draw_portrait(c, w, h):
    c.create_rectangle(w * 0.30, h * 0.10, w * 0.70, h * 0.90,
                        fill=COLORS["primary_subtle"],
                        outline=COLORS["primary"], width=1)
    c.create_text(w * 0.50, h * 0.50, text="Portrait",
                   font=("Segoe UI", 9, "bold"), fill=COLORS["primary"])


def _draw_cover_single(c, w, h):
    c.create_rectangle(w * 0.10, h * 0.10, w * 0.90, h * 0.65,
                        fill=COLORS["primary_subtle"],
                        outline=COLORS["primary"], width=1)
    c.create_text(w * 0.50, h * 0.82, text="TITRE",
                   font=("Segoe UI", 9, "bold"), fill=COLORS["text"])


def _draw_cover_mosaic(c, w, h):
    cols, rows, pad = 3, 3, 2
    cw = (w * 0.80 - pad * (cols - 1)) / cols
    ch = (h * 0.55 - pad * (rows - 1)) / rows
    x0, y0 = w * 0.10, h * 0.10
    for r in range(rows):
        for col in range(cols):
            c.create_rectangle(
                x0 + col * (cw + pad), y0 + r * (ch + pad),
                x0 + col * (cw + pad) + cw, y0 + r * (ch + pad) + ch,
                fill=COLORS["primary_subtle"],
                outline=COLORS["primary"], width=1,
            )
    c.create_text(w * 0.50, h * 0.82, text="TITRE",
                   font=("Segoe UI", 9, "bold"), fill=COLORS["text"])


def _draw_filter_none(c, w, h):
    for i, col in enumerate(["#EF4444", "#F59E0B", "#10B981", "#3B82F6"]):
        c.create_rectangle(w * (0.10 + i * 0.20), h * 0.30,
                            w * (0.28 + i * 0.20), h * 0.70,
                            fill=col, outline="")


def _draw_filter_bw(c, w, h):
    for i, col in enumerate(["#1F2937", "#6B7280", "#D1D5DB", "#F3F4F6"]):
        c.create_rectangle(w * (0.10 + i * 0.20), h * 0.30,
                            w * (0.28 + i * 0.20), h * 0.70,
                            fill=col, outline="")


def _draw_filter_sepia(c, w, h):
    for i, col in enumerate(["#78350F", "#A16207", "#D97706", "#FCD34D"]):
        c.create_rectangle(w * (0.10 + i * 0.20), h * 0.30,
                            w * (0.28 + i * 0.20), h * 0.70,
                            fill=col, outline="")


def _draw_filter_vintage(c, w, h):
    for i, col in enumerate(["#7C2D12", "#C2410C", "#FB923C", "#FED7AA"]):
        c.create_rectangle(w * (0.10 + i * 0.20), h * 0.30,
                            w * (0.28 + i * 0.20), h * 0.70,
                            fill=col, outline="")
    c.create_oval(w * 0.05, h * 0.20, w * 0.95, h * 0.80,
                   outline="#3F1A0A", width=2)


def _draw_layout_grid(c, w, h):
    cols, rows, pad = 2, 2, 4
    cw = (w * 0.70 - pad) / cols
    ch = (h * 0.60 - pad) / rows
    x0, y0 = w * 0.15, h * 0.20
    for r in range(rows):
        for col in range(cols):
            c.create_rectangle(
                x0 + col * (cw + pad), y0 + r * (ch + pad),
                x0 + col * (cw + pad) + cw, y0 + r * (ch + pad) + ch,
                fill=COLORS["primary_subtle"],
                outline=COLORS["primary"], width=1,
            )


def _draw_layout_hero(c, w, h):
    c.create_rectangle(w * 0.15, h * 0.15, w * 0.85, h * 0.55,
                        fill=COLORS["primary_subtle"],
                        outline=COLORS["primary"], width=1)
    c.create_rectangle(w * 0.15, h * 0.60, w * 0.48, h * 0.85,
                        fill=COLORS["primary_subtle"],
                        outline=COLORS["primary"], width=1)
    c.create_rectangle(w * 0.52, h * 0.60, w * 0.85, h * 0.85,
                        fill=COLORS["primary_subtle"],
                        outline=COLORS["primary"], width=1)


def _draw_style_classic(c, w, h):
    c.create_rectangle(w * 0.20, h * 0.20, w * 0.80, h * 0.80,
                        fill=COLORS["primary_subtle"],
                        outline=COLORS["text"], width=2)


def _draw_style_polaroid(c, w, h):
    c.create_rectangle(w * 0.15, h * 0.15, w * 0.85, h * 0.90,
                        fill="#FFFFFF",
                        outline=COLORS["border_strong"], width=1)
    c.create_rectangle(w * 0.20, h * 0.20, w * 0.80, h * 0.65,
                        fill=COLORS["primary_subtle"], outline="")


def _draw_style_rounded(c, w, h):
    c.create_rectangle(w * 0.20, h * 0.20, w * 0.80, h * 0.80,
                        fill=COLORS["primary_subtle"], outline="")
    # Cercles aux coins pour simuler arrondi
    for cx, cy in [(0.20, 0.20), (0.80, 0.20), (0.20, 0.80), (0.80, 0.80)]:
        c.create_oval(w * (cx - 0.04), h * (cy - 0.04),
                       w * (cx + 0.04), h * (cy + 0.04),
                       fill=COLORS["primary"], outline="")


ORIENTATION_CHOICES = [
    OptionChoice(
        value="landscape", label="Paysage", icon="layout-grid",
        description="Plus large que haut, idéal pour panoramas",
        example="Voyages, paysages, evenements",
        impact="Photos en pleine largeur",
        preview_drawer=_draw_landscape,
    ),
    OptionChoice(
        value="portrait", label="Portrait", icon="layout-grid",
        description="Plus haut que large, format livre",
        example="Album famille, portraits, journal",
        impact="Look classique, livre traditionnel",
        preview_drawer=_draw_portrait,
    ),
]


COVER_STYLE_CHOICES = [
    OptionChoice(
        value="single", label="Photo unique", icon="image",
        description="Une grande photo de couverture classique",
        example="Album traditionnel, portrait dominant",
        impact="Couverture epuree",
        preview_drawer=_draw_cover_single,
    ),
    OptionChoice(
        value="mosaic", label="Mosaique", icon="layout-grid",
        description="Mosaique de miniatures echantillonnees",
        example="Resume visuel d'un voyage de 200 photos",
        impact="Apercu de l'ensemble en une page",
        preview_drawer=_draw_cover_mosaic,
    ),
]


PHOTO_FILTER_CHOICES = [
    OptionChoice(
        value="none", label="Couleur", icon="image",
        description="Aucun filtre, couleurs originales",
        example="Album voyage, portraits",
        impact="Restitution fidele",
        preview_drawer=_draw_filter_none,
    ),
    OptionChoice(
        value="bw", label="Noir & blanc", icon="image",
        description="Conversion monochrome elegante",
        example="Portfolio artistique, mariage classique",
        impact="Coherence visuelle, intemporel",
        preview_drawer=_draw_filter_bw,
    ),
    OptionChoice(
        value="sepia", label="Sepia", icon="image",
        description="Teinte chaude vintage",
        example="Album souvenirs anciens",
        impact="Effet retro chaleureux",
        preview_drawer=_draw_filter_sepia,
    ),
    OptionChoice(
        value="vintage", label="Vintage", icon="image",
        description="Desaturation + vignettage analogique",
        example="Esthetique annee 70, polaroid",
        impact="Aspect retro complet",
        preview_drawer=_draw_filter_vintage,
    ),
]


PHOTO_STYLE_CHOICES = [
    OptionChoice(
        value="classic", label="Classique", icon="frame",
        description="Bordure simple, cadre minimaliste",
        example="Album moderne, portfolio",
        impact="Le focus reste sur la photo",
        preview_drawer=_draw_style_classic,
    ),
    OptionChoice(
        value="polaroid", label="Polaroid", icon="image",
        description="Cadre blanc avec bande inferieure",
        example="Album souvenirs, scrapbook",
        impact="Effet vintage chaleureux",
        preview_drawer=_draw_style_polaroid,
    ),
    OptionChoice(
        value="rounded", label="Coins arrondis", icon="frame",
        description="Photos avec coins arrondis modernes",
        example="Album familial doux, livre enfant",
        impact="Aspect doux, contemporain",
        preview_drawer=_draw_style_rounded,
    ),
]


LAYOUT_MODE_CHOICES = [
    OptionChoice(
        value="grid", label="Grille uniforme", icon="layout-grid",
        description="Toutes les photos a la meme taille",
        example="Album familial classique",
        impact="Uniformite visuelle",
        preview_drawer=_draw_layout_grid,
    ),
    OptionChoice(
        value="hero", label="Photo dominante", icon="image",
        description="Une grande photo + petites en complement",
        example="Voyages, evenements, signatures",
        impact="Dramatise les photos cles",
        preview_drawer=_draw_layout_hero,
    ),
]
