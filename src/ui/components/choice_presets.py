"""Listes pre-construites de OptionChoice avec apercus visuels.

Chaque preset = liste a passer a OptionCardGroup pour remplacer les
CTkOptionMenu textuels.
"""

from __future__ import annotations

from src.ui.components.design_system import COLORS, GROUPS, GroupKey
from src.ui.components.option_card import OptionChoice


# ============================================================================
# Drawers (canvas, w, h)
# ============================================================================

def _draw_a4(c, w, h):
    c.create_rectangle(w * 0.30, h * 0.10, w * 0.70, h * 0.90,
                        fill=COLORS["primary_subtle"],
                        outline=COLORS["primary"], width=1)
    c.create_text(w * 0.50, h * 0.50, text="A4",
                   font=("Segoe UI", 10, "bold"), fill=COLORS["primary"])


def _draw_a3(c, w, h):
    c.create_rectangle(w * 0.20, h * 0.05, w * 0.80, h * 0.95,
                        fill=COLORS["primary_subtle"],
                        outline=COLORS["primary"], width=1)
    c.create_text(w * 0.50, h * 0.50, text="A3",
                   font=("Segoe UI", 10, "bold"), fill=COLORS["primary"])


def _draw_20x30(c, w, h):
    c.create_rectangle(w * 0.25, h * 0.20, w * 0.75, h * 0.80,
                        fill=COLORS["primary_subtle"],
                        outline=COLORS["primary"], width=1)
    c.create_text(w * 0.50, h * 0.50, text="20x30",
                   font=("Segoe UI", 9, "bold"), fill=COLORS["primary"])


def _draw_a5(c, w, h):
    c.create_rectangle(w * 0.35, h * 0.20, w * 0.65, h * 0.80,
                        fill=COLORS["primary_subtle"],
                        outline=COLORS["primary"], width=1)
    c.create_text(w * 0.50, h * 0.50, text="A5",
                   font=("Segoe UI", 10, "bold"), fill=COLORS["primary"])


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


def _draw_sort_date(c, w, h):
    for i in range(4):
        y = h * (0.20 + i * 0.18)
        c.create_rectangle(w * 0.15, y, w * 0.85, y + h * 0.10,
                            fill=COLORS["primary_subtle"],
                            outline=COLORS["primary"], width=1)
        c.create_text(w * 0.25, y + h * 0.05, text=f"J{i+1}",
                       font=("Segoe UI", 7, "bold"), fill=COLORS["primary"])


def _draw_sort_name(c, w, h):
    letters = ["A", "B", "C", "D"]
    for i in range(4):
        y = h * (0.20 + i * 0.18)
        c.create_rectangle(w * 0.15, y, w * 0.85, y + h * 0.10,
                            fill=COLORS["primary_subtle"],
                            outline=COLORS["primary"], width=1)
        c.create_text(w * 0.25, y + h * 0.05, text=letters[i],
                       font=("Segoe UI", 7, "bold"), fill=COLORS["primary"])


def _draw_sort_size(c, w, h):
    sizes = [0.9, 0.6, 0.4, 0.25]
    for i, s in enumerate(sizes):
        y = h * (0.20 + i * 0.18)
        c.create_rectangle(w * 0.15, y, w * (0.15 + 0.70 * s),
                            y + h * 0.10,
                            fill=COLORS["primary_subtle"],
                            outline=COLORS["primary"], width=1)


def _draw_sort_none(c, w, h):
    perm = [3, 1, 4, 2]
    for i, val in enumerate(perm):
        y = h * (0.20 + i * 0.18)
        c.create_rectangle(w * 0.15, y, w * 0.85, y + h * 0.10,
                            fill=COLORS["primary_subtle"],
                            outline=COLORS["primary"], width=1)
        c.create_text(w * 0.25, y + h * 0.05, text=str(val),
                       font=("Segoe UI", 7, "bold"), fill=COLORS["primary"])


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


def _draw_voyage(c, w, h):
    c.create_rectangle(0, 0, w, h, fill="#FFF7ED", outline="")
    c.create_oval(w * 0.6, h * 0.1, w * 0.9, h * 0.4, fill="#FBBF24", outline="")
    c.create_polygon(w * 0.05, h * 0.85, w * 0.4, h * 0.45,
                      w * 0.6, h * 0.7, w * 0.95, h * 0.85,
                      fill="#0EA5E9", outline="")


def _draw_familial(c, w, h):
    c.create_rectangle(0, 0, w, h, fill="#FEF3C7", outline="")
    for i, x in enumerate([0.15, 0.45, 0.75]):
        c.create_oval(w * (x - 0.05), h * 0.4, w * (x + 0.05), h * 0.5,
                       fill=["#EF4444", "#22C55E", "#3B82F6"][i], outline="")


def _draw_event(c, w, h):
    c.create_rectangle(0, 0, w, h, fill="#1E1B4B", outline="")
    for x in [0.2, 0.4, 0.6, 0.8]:
        c.create_text(w * x, h * 0.5, text="*",
                       fill="#FCD34D", font=("Segoe UI", 14, "bold"))


def _draw_portfolio(c, w, h):
    c.create_rectangle(0, 0, w, h, fill="#F3F4F6", outline="")
    c.create_rectangle(w * 0.1, h * 0.2, w * 0.45, h * 0.8,
                        fill="#1F2937", outline="")
    c.create_rectangle(w * 0.55, h * 0.2, w * 0.9, h * 0.8,
                        fill="#6B7280", outline="")


# ============================================================================
# Listes de OptionChoice
# ============================================================================

PAGE_FORMAT_CHOICES = [
    OptionChoice(
        value="A4", label="A4", icon="layout-grid",
        description="21 x 29.7 cm — standard universel",
        example="Album familial, impression maison",
        impact="Compatible toutes imprimantes",
        preview_drawer=_draw_a4,
    ),
    OptionChoice(
        value="A3", label="A3", icon="layout-grid",
        description="29.7 x 42 cm — grand format",
        example="Portfolio, expo, livre d'art",
        impact="Necessite un imprimeur pro",
        preview_drawer=_draw_a3,
    ),
    OptionChoice(
        value="20x30cm", label="20x30 cm", icon="frame",
        description="Format souvenir compact",
        example="Cewe, Photoweb, cadeau",
        impact="Photos plus genereuses, livre fin",
        preview_drawer=_draw_20x30,
    ),
    OptionChoice(
        value="A5", label="A5", icon="layout-grid",
        description="14.8 x 21 cm — format livre de poche",
        example="Mini-album, journal de voyage",
        impact="Portable, peu de photos par page",
        preview_drawer=_draw_a5,
    ),
]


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


SORT_CHOICES = [
    OptionChoice(
        value="date", label="Par date", icon="sliders",
        description="Ordre chronologique de prise de vue",
        example="Voyage, evenement chronologique",
        impact="L'histoire dans l'ordre",
        preview_drawer=_draw_sort_date,
    ),
    OptionChoice(
        value="name", label="Par nom", icon="type",
        description="Ordre alphabetique du nom de fichier",
        example="Noms normalises (IMG_0001, ...)",
        impact="Tri previsible",
        preview_drawer=_draw_sort_name,
    ),
    OptionChoice(
        value="size", label="Par taille", icon="image",
        description="De la plus grosse a la plus petite",
        example="Mettre les HD en avant",
        impact="Privilegie la qualite visuelle",
        preview_drawer=_draw_sort_size,
    ),
    OptionChoice(
        value="none", label="Original", icon="list-tree",
        description="Ordre du dossier sans modification",
        example="Si vous avez deja organise",
        impact="Aucun tri applique",
        preview_drawer=_draw_sort_none,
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


TEMPLATE_CHOICES = [
    OptionChoice(
        value="Voyage", label="Voyage", icon="rocket",
        description="Photos pleine page, disposition aeree",
        example="Vacances, road-trip (50-150 photos)",
        impact="Ocean, A4 paysage, 2 photos/page",
        preview_drawer=_draw_voyage,
    ),
    OptionChoice(
        value="Familial", label="Familial", icon="image",
        description="Album familial, 4 photos/page",
        example="Anniversaires, fetes, portraits",
        impact="Vintage, A4 portrait, mode livre",
        preview_drawer=_draw_familial,
    ),
    OptionChoice(
        value="Evenement", label="Evenement", icon="sparkles",
        description="Mariage, fete : moderne & elegant",
        example="Mariage, anniversaire 50 ans",
        impact="Elegant, 20x30cm, reperes pro",
        preview_drawer=_draw_event,
    ),
    OptionChoice(
        value="Portfolio", label="Portfolio", icon="frame",
        description="Portfolio professionnel minimaliste",
        example="Photographe, designer",
        impact="Minimaliste, A3, qualite max",
        preview_drawer=_draw_portfolio,
    ),
]
