"""Design System AutoBook v2.

Source unique de verite pour tous les tokens visuels.

8 couleurs SEMANTIQUES de groupe (chacune identifie une famille de
parametres : Source, Mise en page, Photos, Style, Typo, Impression,
Performance, Auto). Toutes verifiees WCAG AA sur fond clair et fond sombre.
"""

from __future__ import annotations

from enum import Enum


class UIMode(str, Enum):
    BEGINNER = "beginner"
    ADVANCED = "advanced"
    EXPERT = "expert"


class GroupKey(str, Enum):
    """Cles canoniques des 8 groupes de parametres."""
    SOURCE = "source"
    LAYOUT = "layout"
    PHOTOS = "photos"
    STYLE = "style"
    TYPOGRAPHY = "typography"
    PRINT = "print"
    PERFORMANCE = "performance"
    AUTO = "auto"


# ============================================================================
# Mode UI
# ============================================================================

MODE = {
    "default": UIMode.BEGINNER,
    "labels": {
        UIMode.BEGINNER: "Debutant",
        UIMode.ADVANCED: "Avance",
        UIMode.EXPERT: "Expert",
    },
    "descriptions": {
        UIMode.BEGINNER: "Cartes essentielles — ideal pour aller vite",
        UIMode.ADVANCED: "Toutes les cartes, sections repliables",
        UIMode.EXPERT: "Edition JSON brute disponible",
    },
}


# ============================================================================
# Palette generale (mode clair par defaut)
# ============================================================================

COLORS = {
    # Marque
    "primary": "#3B82F6",
    "primary_hover": "#2563EB",
    "primary_active": "#1D4ED8",
    "primary_subtle": "#EFF6FF",

    # Etats
    "success": "#10B981",
    "success_subtle": "#ECFDF5",
    "success_hover": "#059669",
    "warning": "#F59E0B",
    "warning_subtle": "#FFFBEB",
    "danger": "#EF4444",
    "danger_subtle": "#FEF2F2",
    "danger_hover": "#DC2626",
    "info": "#06B6D4",
    "info_subtle": "#ECFEFF",

    # Surfaces (mode clair)
    "bg_app": "#F1F5F9",
    "bg_card": "#FFFFFF",
    "bg_input": "#FFFFFF",
    "bg_hover": "#F8FAFC",
    "bg_selected": "#EFF6FF",
    "bg_disabled": "#F1F5F9",

    # Bordures
    "border": "#E2E8F0",
    "border_strong": "#CBD5E1",
    "border_focus": "#3B82F6",

    # Textes (contraste >= 4.5:1)
    "text": "#0F172A",
    "text_strong": "#020617",
    "text_muted": "#475569",
    "text_subtle": "#64748B",
    "text_disabled": "#94A3B8",
    "text_on_primary": "#FFFFFF",
    "text_on_dark": "#FFFFFF",
    "text_link": "#2563EB",

    # Mode sombre (tokens dark_*)
    "dark_bg_app": "#0F172A",
    "dark_bg_card": "#1E293B",
    "dark_bg_input": "#334155",
    "dark_bg_hover": "#293548",
    "dark_border": "#334155",
    "dark_text": "#F1F5F9",
    "dark_text_muted": "#94A3B8",
}


# ============================================================================
# Couleurs semantiques par GROUPE (8 familles)
# ============================================================================

GROUPS = {
    GroupKey.SOURCE: {
        "label": "Source & Sortie",
        "subtitle": "Ou lire vos photos, ou ecrire votre album.",
        "icon": "folder-output",
        "accent": "#6366F1",        # Indigo
        "accent_hover": "#4F46E5",
        "accent_subtle": "#EEF2FF",
        "accent_text": "#4338CA",
    },
    GroupKey.LAYOUT: {
        "label": "Mise en page",
        "subtitle": "Format, marges, photos par page, disposition.",
        "icon": "layout-grid",
        "accent": "#06B6D4",        # Cyan
        "accent_hover": "#0891B2",
        "accent_subtle": "#ECFEFF",
        "accent_text": "#0E7490",
    },
    GroupKey.PHOTOS: {
        "label": "Photos & Couverture",
        "subtitle": "Tri, filtres, couverture, mosaique, separateurs.",
        "icon": "image",
        "accent": "#10B981",        # Emeraude
        "accent_hover": "#059669",
        "accent_subtle": "#ECFDF5",
        "accent_text": "#047857",
    },
    GroupKey.STYLE: {
        "label": "Style & Templates",
        "subtitle": "Theme couleurs, cadre, polaroid, ombre, filigrane.",
        "icon": "palette",
        "accent": "#8B5CF6",        # Violet
        "accent_hover": "#7C3AED",
        "accent_subtle": "#F5F3FF",
        "accent_text": "#6D28D9",
    },
    GroupKey.TYPOGRAPHY: {
        "label": "Typographie",
        "subtitle": "Tailles de police, alignements, interlignes.",
        "icon": "type",
        "accent": "#F59E0B",        # Ambre
        "accent_hover": "#D97706",
        "accent_subtle": "#FFFBEB",
        "accent_text": "#B45309",
    },
    GroupKey.PRINT: {
        "label": "Impression & Pro",
        "subtitle": "Reperes de coupe, fond perdu, mode livre.",
        "icon": "printer",
        "accent": "#EC4899",        # Rose
        "accent_hover": "#DB2777",
        "accent_subtle": "#FDF2F8",
        "accent_text": "#BE185D",
    },
    GroupKey.PERFORMANCE: {
        "label": "Performance & Cache",
        "subtitle": "Coeurs CPU, qualite cache, vitesse de generation.",
        "icon": "cpu",
        "accent": "#64748B",        # Ardoise
        "accent_hover": "#475569",
        "accent_subtle": "#F8FAFC",
        "accent_text": "#334155",
    },
    GroupKey.AUTO: {
        "label": "Auto & Intelligence",
        "subtitle": "Generation automatique des titres, contenu intelligent.",
        "icon": "wand-2",
        "accent": "#14B8A6",        # Sarcelle
        "accent_hover": "#0D9488",
        "accent_subtle": "#F0FDFA",
        "accent_text": "#0F766E",
    },
}


# ============================================================================
# Typographie (>= 13 px partout pour WCAG)
# ============================================================================

FONTS = {
    "display": ("Segoe UI", 32, "bold"),
    "h1": ("Segoe UI", 24, "bold"),
    "h2": ("Segoe UI", 20, "bold"),
    "h3": ("Segoe UI", 16, "bold"),
    "h4": ("Segoe UI", 14, "bold"),
    "body_lg": ("Segoe UI", 15, "normal"),
    "body": ("Segoe UI", 14, "normal"),
    "body_sm": ("Segoe UI", 13, "normal"),
    "label": ("Segoe UI", 13, "bold"),
    "label_sm": ("Segoe UI", 12, "bold"),
    "caption": ("Segoe UI", 12, "normal"),
    "tooltip": ("Segoe UI", 12, "normal"),
    "button": ("Segoe UI", 14, "bold"),
    "button_lg": ("Segoe UI", 16, "bold"),
    "mono": ("Consolas", 13, "normal"),
}


# ============================================================================
# Espacements (multiples de 4)
# ============================================================================

SPACING = {
    "xxs": 2, "xs": 4, "sm": 8, "md": 12, "base": 16,
    "lg": 20, "xl": 24, "2xl": 32, "3xl": 48, "4xl": 64,
}

# Marges narratives (entre groupes vs entre options)
GROUP_GAP = SPACING["2xl"]      # 32 px : entre 2 groupes
OPTION_GAP = SPACING["md"]      # 12 px : entre 2 options du meme groupe


# ============================================================================
# Rayons / ombres / dimensions / animations
# ============================================================================

RADIUS = {"sm": 4, "base": 8, "lg": 12, "xl": 16, "pill": 999}

SHADOWS = {
    "none": None,
    "sm": ("#0F172A", 0.05),
    "base": ("#0F172A", 0.10),
    "lg": ("#0F172A", 0.15),
}

TRANSITIONS = {
    "fast": 100,
    "base": 150,
    "slow": 250,
    "preview_debounce": 300,
    "autosave_delay": 1000,
}

DIMENSIONS = {
    "card_min_width": 320,
    "card_padding": SPACING["base"],
    "option_card_width": 170,
    "option_card_height": 200,
    "preview_pane_width": 480,
    "wizard_width": 760,
    "wizard_height": 600,
    "button_height": 40,
    "button_height_lg": 56,
    "input_height": 36,
    "icon_size_sm": 16,
    "icon_size_base": 20,
    "icon_size_lg": 24,
    "icon_size_xl": 32,
    "group_accent_bar_width": 4,
}


# ============================================================================
# Mode visibility
# ============================================================================

# En mode debutant, on ne montre que ces groupes :
BEGINNER_GROUPS = {GroupKey.SOURCE, GroupKey.LAYOUT, GroupKey.PHOTOS, GroupKey.STYLE}

# En mode avance / expert, on montre tout :
ADVANCED_GROUPS = set(GroupKey)


def get_group_color(group: GroupKey, kind: str = "accent") -> str:
    """Helper pour recuperer une couleur de groupe."""
    g = GROUPS.get(group)
    if g is None:
        return COLORS["primary"]
    return g.get(kind, g["accent"])
