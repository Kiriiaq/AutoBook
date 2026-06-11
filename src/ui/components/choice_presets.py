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

# Reference : un A3 est le plus grand de la famille — on l'utilise comme
# 100 % et tous les autres formats sont mis a l'echelle relativement a lui.
# On garde ainsi un repere visuel intuitif (un A4 ≈ moitie d'A3, A5 ≈ 1/4...).
_REF_DIAGONAL_CM = (29.7 ** 2 + 42 ** 2) ** 0.5  # diagonale A3 ≈ 51.4 cm


def _draw_format_proportional(c, w, h, w_cm: float, h_cm: float, label: str):
    """Dessine un rectangle a l'echelle pour visualiser le format papier.

    Le rectangle est centre dans le canvas, dimensionne proportionnellement
    a un A3 (le plus grand format de la liste). Le label imprime au centre
    rappelle quel format on regarde, en s'assurant qu'il NE DEPASSE PAS
    les bords du rectangle (sinon les libelles "Letter"/"Legal" mordent).
    """
    # Echelle : on remplit a 92 % du canvas pour A3 et on garde la ratio.
    max_fill = 0.92
    diag = (w_cm ** 2 + h_cm ** 2) ** 0.5
    scale = max_fill * diag / _REF_DIAGONAL_CM
    target_max = min(w, h) * scale
    if w_cm >= h_cm:
        rw = target_max
        rh = target_max * (h_cm / w_cm)
    else:
        rh = target_max
        rw = target_max * (w_cm / h_cm)
    rw = min(rw, w * 0.92)
    rh = min(rh, h * 0.78)
    cx, cy = w / 2, h / 2
    x0, y0 = cx - rw / 2, cy - rh / 2
    c.create_rectangle(x0, y0, x0 + rw, y0 + rh,
                        fill=COLORS["primary_subtle"],
                        outline=COLORS["primary"], width=1)
    # Largeur utile interieure (-4 px de respiration de chaque cote)
    usable_w = max(10, rw - 8)
    usable_h = max(8, rh - 6)
    # On part d'une taille proportionnelle a la hauteur du rectangle, puis
    # on diminue tant que le bbox du texte ne tient pas dans usable_w.
    font_size = max(6, min(11, int(rh * 0.22)))
    chosen = font_size
    for size in range(font_size, 5, -1):
        tmp = c.create_text(-9999, -9999, text=label,
                              font=("Segoe UI", size, "bold"),
                              anchor="center")
        bbox = c.bbox(tmp)
        c.delete(tmp)
        if bbox is None:
            chosen = size
            break
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        if tw <= usable_w and th <= usable_h:
            chosen = size
            break
        chosen = size  # gardera la derniere taille testee
    c.create_text(cx, cy, text=label,
                   font=("Segoe UI", chosen, "bold"),
                   fill=COLORS["primary"])


def _make_format_drawer(w_cm: float, h_cm: float, label: str):
    """Fabrique un drawer pour un format papier donne."""
    def _drawer(c, w, h):
        _draw_format_proportional(c, w, h, w_cm, h_cm, label)
    return _drawer


_draw_a4 = _make_format_drawer(21.0, 29.7, "A4")
_draw_a3 = _make_format_drawer(29.7, 42.0, "A3")
_draw_a5 = _make_format_drawer(14.8, 21.0, "A5")
_draw_letter = _make_format_drawer(21.59, 27.94, "Letter")
_draw_legal = _make_format_drawer(21.59, 35.56, "Legal")
_draw_20x30 = _make_format_drawer(20.0, 30.0, "20x30")
_draw_15x21 = _make_format_drawer(15.0, 21.0, "15x21")
_draw_13x18 = _make_format_drawer(13.0, 18.0, "13x18")
_draw_10x15 = _make_format_drawer(10.0, 15.0, "10x15")
_draw_20x20 = _make_format_drawer(20.0, 20.0, "20x20")
_draw_30x30 = _make_format_drawer(30.0, 30.0, "30x30")
_draw_21x10 = _make_format_drawer(21.0, 10.0, "21x10")
_draw_30x15 = _make_format_drawer(30.0, 15.0, "30x15")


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


# ============================================================================
# Drawers TEMPLATE — mockups d'une vraie page d'album pour donner une idee
# fidele du rendu. Chaque drawer dessine :
#   - le fond papier du template,
#   - un ou plusieurs "polaroids" / cadres photos simules,
#   - un titre stylise (typo + couleur du theme),
#   - eventuellement une decoration symbolique (etoile, bord poli...).
# Le but : que la vignette soit reconnaissable au premier coup d'oeil.
# ============================================================================

def _page_bg(c, w, h, fill, outline="#CBD5E1"):
    """Page papier avec marge interieure pour faire 'mockup'."""
    c.create_rectangle(0, 0, w, h, fill=fill, outline="")
    # Petit liseré pour materialiser la marge de page
    c.create_rectangle(w * 0.04, h * 0.04, w * 0.96, h * 0.96,
                        outline=outline, width=1)


def _polaroid(c, x0, y0, x1, y1, fill_photo="#93C5FD"):
    """Mini polaroid : cadre blanc + zone photo coloree + ombre."""
    # Ombre tres legere
    c.create_rectangle(x0 + 2, y0 + 2, x1 + 2, y1 + 2,
                        fill="#E2E8F0", outline="")
    # Cadre blanc
    c.create_rectangle(x0, y0, x1, y1, fill="#FFFFFF",
                        outline="#94A3B8", width=1)
    # Photo interieure
    pad_x = (x1 - x0) * 0.10
    pad_y = (y1 - y0) * 0.10
    c.create_rectangle(x0 + pad_x, y0 + pad_y,
                        x1 - pad_x, y1 - pad_y * 2.5,
                        fill=fill_photo, outline="")


def _draw_voyage(c, w, h):
    """Template Voyage : ciel + montagne + soleil + avion + titre voyage.

    Reperes visuels : c'est un paysage avec un avion en haut a gauche pour
    signaler "voyage" sans ambiguite, soleil chaud a droite, montagnes
    bleues en bas, titre VOYAGE bien gras.
    """
    _page_bg(c, w, h, fill="#FFF7ED")
    # Bandeau "ciel" en haut
    c.create_rectangle(w * 0.06, h * 0.06, w * 0.94, h * 0.52,
                        fill="#BAE6FD", outline="")
    # Soleil chaud a droite
    c.create_oval(w * 0.72, h * 0.10, w * 0.90, h * 0.28,
                   fill="#FBBF24", outline="")
    # Petit avion stylise en haut a gauche (corps + ailes)
    c.create_polygon(
        w * 0.12, h * 0.18, w * 0.32, h * 0.16, w * 0.34, h * 0.20,
        w * 0.28, h * 0.21, w * 0.22, h * 0.24, w * 0.14, h * 0.21,
        fill="#FFFFFF", outline="#0F172A",
    )
    c.create_polygon(
        w * 0.24, h * 0.20, w * 0.30, h * 0.13, w * 0.34, h * 0.20,
        fill="#FFFFFF", outline="#0F172A",
    )
    # Sillage (trait pointille -> trait simple)
    c.create_line(w * 0.06, h * 0.22, w * 0.12, h * 0.20,
                   fill="#94A3B8", width=1, dash=(2, 2))
    # Montagnes
    c.create_polygon(
        w * 0.06, h * 0.52, w * 0.28, h * 0.30, w * 0.42, h * 0.42,
        w * 0.62, h * 0.27, w * 0.94, h * 0.52,
        fill="#0EA5E9", outline="",
    )
    # Titre
    c.create_text(w * 0.50, h * 0.67, text="VOYAGE",
                   font=("Segoe UI", 12, "bold"),
                   fill="#0F172A")
    c.create_text(w * 0.50, h * 0.80, text="ete 2025",
                   font=("Segoe UI", 8, "italic"),
                   fill="#475569")


def _draw_familial(c, w, h):
    """Template Familial : 4 polaroids + 2 silhouettes pour signaler "famille".
    """
    _page_bg(c, w, h, fill="#FEF3C7")
    # 2x2 polaroids
    photo_colors = ["#FCA5A5", "#86EFAC", "#93C5FD", "#FDBA74"]
    gx0, gy0 = w * 0.08, h * 0.10
    cell_w = (w * 0.84 - w * 0.04) / 2
    cell_h = (h * 0.55 - h * 0.04) / 2
    for i in range(4):
        r, col = divmod(i, 2)
        x0 = gx0 + col * (cell_w + w * 0.04)
        y0 = gy0 + r * (cell_h + h * 0.04)
        _polaroid(c, x0, y0, x0 + cell_w, y0 + cell_h,
                   fill_photo=photo_colors[i])
    # 2 silhouettes (cercle = tete, trapeze = corps)
    cy = h * 0.78
    for cx in (w * 0.42, w * 0.58):
        c.create_oval(cx - 4, cy - 10, cx + 4, cy - 2,
                       fill="#92400E", outline="")
        c.create_oval(cx - 6, cy - 2, cx + 6, cy + 8,
                       fill="#92400E", outline="")
    c.create_text(w * 0.50, h * 0.92, text="Famille",
                   font=("Segoe UI", 11, "bold"),
                   fill="#92400E")


def _draw_event(c, w, h):
    """Template Evenement : fond ceremoniel + anneaux + confettis dores."""
    _page_bg(c, w, h, fill="#1E1B4B", outline="#312E81")
    # Photo dominante au centre
    c.create_rectangle(w * 0.18, h * 0.16, w * 0.82, h * 0.55,
                        fill="#A78BFA", outline="#C4B5FD", width=1)
    # Deux anneaux entrelaces (mariage / ceremonie) en bas de la photo
    rcx1, rcx2, rcy = w * 0.44, w * 0.56, h * 0.62
    c.create_oval(rcx1 - 7, rcy - 7, rcx1 + 7, rcy + 7,
                   outline="#FCD34D", width=2)
    c.create_oval(rcx2 - 7, rcy - 7, rcx2 + 7, rcy + 7,
                   outline="#FCD34D", width=2)
    # Confettis dores autour
    for x, y in [(0.10, 0.10), (0.30, 0.07), (0.70, 0.08), (0.90, 0.10),
                 (0.12, 0.45), (0.88, 0.45)]:
        c.create_oval(w * x - 2, h * y - 2, w * x + 2, h * y + 2,
                       fill="#FCD34D", outline="")
    # Titre dore
    c.create_text(w * 0.50, h * 0.76, text="MARIAGE",
                   font=("Segoe UI", 11, "bold"),
                   fill="#FCD34D")
    c.create_text(w * 0.50, h * 0.88, text="— 14.06.2026 —",
                   font=("Segoe UI", 8, "italic"),
                   fill="#FDE68A")


def _draw_portfolio(c, w, h):
    """Template Portfolio : look magazine avec appareil photo symbolique.

    On dessine 2 colonnes verticales puis un mini boitier d'appareil photo
    centre + objectif pour clairement signaler "portfolio photo".
    """
    _page_bg(c, w, h, fill="#F8FAFC", outline="#1F2937")
    # 2 colonnes plein-cadre
    c.create_rectangle(w * 0.08, h * 0.08, w * 0.46, h * 0.62,
                        fill="#1F2937", outline="")
    c.create_rectangle(w * 0.54, h * 0.08, w * 0.92, h * 0.62,
                        fill="#6B7280", outline="")
    # Appareil photo (boitier + objectif + flash) entre les 2 photos
    cx, cy = w * 0.50, h * 0.72
    c.create_rectangle(cx - 14, cy - 8, cx + 14, cy + 8,
                        fill="#0F172A", outline="#334155", width=1)
    c.create_oval(cx - 5, cy - 4, cx + 5, cy + 4,
                   fill="#475569", outline="#94A3B8", width=1)
    c.create_rectangle(cx + 7, cy - 7, cx + 11, cy - 5,
                        fill="#FCD34D", outline="")
    # Texte portfolio
    c.create_text(w * 0.50, h * 0.86, text="P O R T F O L I O",
                   font=("Segoe UI", 9, "bold"),
                   fill="#0F172A")
    c.create_text(w * 0.50, h * 0.94, text="01 / 24",
                   font=("Segoe UI", 7),
                   fill="#64748B")


def _draw_instagram(c, w, h):
    """Template Instagram : grille 3x3 carree, look feed reseau social."""
    _page_bg(c, w, h, fill="#FAFAFA", outline="#DBDBDB")
    # Logo IG stylise en haut (carre avec coins arrondis approxime + point)
    cx, cy = w * 0.50, h * 0.13
    c.create_rectangle(cx - 8, cy - 8, cx + 8, cy + 8,
                        outline="#262626", width=2, fill="")
    c.create_oval(cx - 4, cy - 4, cx + 4, cy + 4,
                   outline="#262626", width=2, fill="")
    c.create_oval(cx + 4, cy - 7, cx + 7, cy - 4,
                   fill="#262626", outline="")
    # Grille 3x3 de photos carrees aux couleurs IG (degrade pastel)
    colors = ["#FF6B6B", "#FFD93D", "#6BCB77", "#4D96FF",
              "#B983FF", "#FF9F45", "#FFB6C1", "#87CEEB", "#98FB98"]
    gx0, gy0 = w * 0.10, h * 0.30
    cell_size = (w * 0.80 - 2 * 6) / 3
    for i in range(9):
        r, col = divmod(i, 3)
        cx = gx0 + col * (cell_size + 6)
        cy = gy0 + r * (cell_size + 6)
        c.create_rectangle(cx, cy, cx + cell_size, cy + cell_size,
                            fill=colors[i], outline="")
    c.create_text(w * 0.50, h * 0.93, text="@monalbum",
                   font=("Segoe UI", 10, "bold"),
                   fill="#262626")


# ============================================================================
# Listes de OptionChoice
# ============================================================================

PAGE_FORMAT_CHOICES = [
    # ── Formats standard ISO ────────────────────────────────────────────────
    OptionChoice(
        value="A4", label="A4", icon="layout-grid",
        description="21 x 29.7 cm — standard universel",
        example="Album familial, impression maison",
        impact="Compatible toutes imprimantes",
        preview_drawer=_draw_a4,
    ),
    OptionChoice(
        value="A3", label="A3", icon="layout-grid",
        description="29.7 x 42 cm — grand format ISO",
        example="Portfolio, expo, livre d'art",
        impact="Necessite un imprimeur pro",
        preview_drawer=_draw_a3,
    ),
    OptionChoice(
        value="A5", label="A5", icon="layout-grid",
        description="14.8 x 21 cm — livre de poche",
        example="Mini-album, journal de voyage",
        impact="Portable, peu de photos par page",
        preview_drawer=_draw_a5,
    ),
    OptionChoice(
        value="Letter", label="Letter", icon="layout-grid",
        description="21.6 x 27.9 cm — standard US",
        example="Envoi US, modeles americains",
        impact="Compatible imprimantes US",
        preview_drawer=_draw_letter,
    ),
    OptionChoice(
        value="Legal", label="Legal", icon="layout-grid",
        description="21.6 x 35.6 cm — long US",
        example="Brochure US, document long",
        impact="Format etire (US)",
        preview_drawer=_draw_legal,
    ),
    # ── Formats album photo (portrait) ─────────────────────────────────────
    OptionChoice(
        value="20x30cm", label="20x30 cm", icon="frame",
        description="20 x 30 cm — souvenir compact",
        example="Cewe, Photoweb, cadeau",
        impact="Photos genereuses, livre fin",
        preview_drawer=_draw_20x30,
    ),
    OptionChoice(
        value="15x21cm", label="15x21 cm", icon="frame",
        description="15 x 21 cm — album semi-poche",
        example="Voyage court, livre cadeau",
        impact="Format intermediaire",
        preview_drawer=_draw_15x21,
    ),
    OptionChoice(
        value="13x18cm", label="13x18 cm", icon="frame",
        description="13 x 18 cm — tirage photo classique",
        example="Mini-album, livret evenement",
        impact="Pages compactes, lecture rapprochee",
        preview_drawer=_draw_13x18,
    ),
    OptionChoice(
        value="10x15cm", label="10x15 cm", icon="frame",
        description="10 x 15 cm — format photo de poche",
        example="Carnet de voyage, petit cadeau",
        impact="Tres compact, peu de photos/page",
        preview_drawer=_draw_10x15,
    ),
    # ── Formats carres ─────────────────────────────────────────────────────
    OptionChoice(
        value="20x20cm", label="20x20 cm", icon="frame",
        description="20 x 20 cm — carre moyen",
        example="Album Instagram, livre familial",
        impact="Photos carrees mises en valeur",
        preview_drawer=_draw_20x20,
    ),
    OptionChoice(
        value="30x30cm", label="30x30 cm", icon="frame",
        description="30 x 30 cm — grand carre",
        example="Album mariage, livre photo premium",
        impact="Impact visuel maximal, plus cher",
        preview_drawer=_draw_30x30,
    ),
    # ── Formats panoramiques (paysage) ─────────────────────────────────────
    OptionChoice(
        value="21x10cm", label="21x10 cm", icon="frame",
        description="21 x 10 cm — panorama compact",
        example="Carte postale, paysage etire",
        impact="Tres etire, photos panoramiques",
        preview_drawer=_draw_21x10,
    ),
    OptionChoice(
        value="30x15cm", label="30x15 cm", icon="frame",
        description="30 x 15 cm — grand panorama",
        example="Paysages, photos de groupe larges",
        impact="Format cinema, ideal pour panoramas",
        preview_drawer=_draw_30x15,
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
        preview_height=200,  # mockup beaucoup plus lisible
    ),
    OptionChoice(
        value="Familial", label="Familial", icon="image",
        description="Album familial, 4 photos/page",
        example="Anniversaires, fetes, portraits",
        impact="Vintage, A4 portrait, mode livre",
        preview_drawer=_draw_familial,
        preview_height=200,
    ),
    OptionChoice(
        value="Evenement", label="Evenement", icon="sparkles",
        description="Mariage, fete : moderne & elegant",
        example="Mariage, anniversaire 50 ans",
        impact="Elegant, 20x30cm, reperes pro",
        preview_drawer=_draw_event,
        preview_height=200,
    ),
    OptionChoice(
        value="Portfolio", label="Portfolio", icon="frame",
        description="Portfolio professionnel minimaliste",
        example="Photographe, designer",
        impact="Minimaliste, A3, qualite max",
        preview_drawer=_draw_portfolio,
        preview_height=200,
    ),
    OptionChoice(
        value="Instagram", label="Instagram", icon="image",
        description="Feed social style — grille 3x3 carree",
        example="Best-of annee, story, compilation IG",
        impact="20x20cm carre, 9 photos/page",
        preview_drawer=_draw_instagram,
        preview_height=200,
    ),
]
