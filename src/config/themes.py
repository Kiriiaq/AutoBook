"""
Thèmes de couleurs et templates prédéfinis pour Album Maker.
"""

# Templates prédéfinis avec tous les paramètres de mise en page
ALBUM_TEMPLATES = {
    "Voyage": {
        "description": "Album de voyage avec photos en pleine page et disposition aérée",
        "theme_name": "Océan",
        "landscape_mode": True,
        "page_format": "A4",
        "photos_per_page": 2,
        "page_margin": 15,
        "photo_spacing": 10,
        "line_spacing": 1.3,
        "text_alignment": "left",
        "title_font_size": 24,       # 32px - Grand titre pour les destinations
        "subtitle_font_size": 16,    # 21px - Lieux et dates
        "body_font_size": 11,        # 15px - Descriptions
        "caption_font_size": 9,      # 12px - Légendes photos
        "print_margins": False,
        "crop_marks": False,
        "book_mode": False,
        "auto_sort": "date",
        "center_images": True,
        "horizontal_alignment": "center",
        "vertical_alignment": "center",
        "edge_alignment": "none"
    },
    "Familial": {
        "description": "Album familial chaleureux avec disposition classique",
        "theme_name": "Vintage",
        "landscape_mode": False,
        "page_format": "A4",
        "photos_per_page": 4,
        "page_margin": 20,
        "photo_spacing": 8,
        "line_spacing": 1.4,
        "text_alignment": "justify",
        "title_font_size": 22,       # 29px - Titres de sections
        "subtitle_font_size": 14,    # 19px - Sous-titres
        "body_font_size": 11,        # 15px - Texte courant
        "caption_font_size": 9,      # 12px - Légendes
        "print_margins": False,
        "crop_marks": False,
        "book_mode": True,
        "auto_sort": "date",
        "center_images": True,
        "horizontal_alignment": "center",
        "vertical_alignment": "center",
        "edge_alignment": "none"
    },
    "Événement": {
        "description": "Album événementiel moderne (mariage, anniversaire, fête)",
        "theme_name": "Élégant",
        "landscape_mode": True,
        "page_format": "20x30cm",
        "photos_per_page": 2,
        "page_margin": 25,
        "photo_spacing": 12,
        "line_spacing": 1.5,
        "text_alignment": "center",
        "title_font_size": 28,       # 37px - Grand titre élégant
        "subtitle_font_size": 18,    # 24px - Date et lieu
        "body_font_size": 12,        # 16px - Descriptions
        "caption_font_size": 10,     # 13px - Légendes
        "print_margins": True,
        "crop_marks": False,
        "book_mode": True,
        "auto_sort": "date",
        "center_images": True,
        "horizontal_alignment": "center",
        "vertical_alignment": "center",
        "edge_alignment": "none"
    },
    "Portfolio": {
        "description": "Portfolio professionnel minimaliste pour photographes",
        "theme_name": "Minimaliste",
        "landscape_mode": True,
        "page_format": "A3",
        "photos_per_page": 1,
        "page_margin": 30,
        "photo_spacing": 0,
        "line_spacing": 1.2,
        "text_alignment": "center",
        "title_font_size": 32,       # 43px - Titre imposant
        "subtitle_font_size": 14,    # 19px - Sous-titre discret
        "body_font_size": 10,        # 13px - Texte minimal
        "caption_font_size": 8,      # 11px - Petites légendes
        "print_margins": True,
        "crop_marks": True,
        "book_mode": False,
        "auto_sort": "none",
        "center_images": True,
        "horizontal_alignment": "center",
        "vertical_alignment": "center",
        "edge_alignment": "none"
    },
    "Carré Instagram": {
        "description": "Format carré style réseaux sociaux",
        "theme_name": "Moderne",
        "landscape_mode": False,
        "page_format": "20x20cm",
        "photos_per_page": 1,
        "page_margin": 15,
        "photo_spacing": 8,
        "line_spacing": 1.2,
        "text_alignment": "center",
        "title_font_size": 20,       # 27px - Titre compact
        "subtitle_font_size": 14,    # 19px - Sous-titre
        "body_font_size": 10,        # 13px - Description courte
        "caption_font_size": 8,      # 11px - Hashtags style
        "print_margins": False,
        "crop_marks": False,
        "book_mode": False,
        "auto_sort": "date",
        "center_images": True,
        "horizontal_alignment": "center",
        "vertical_alignment": "center",
        "edge_alignment": "none"
    }
}


def get_template(template_name: str) -> dict:
    """Retourne un template prédéfini."""
    return ALBUM_TEMPLATES.get(template_name, ALBUM_TEMPLATES["Voyage"])


def get_template_names() -> list:
    """Retourne la liste des noms de templates disponibles."""
    return list(ALBUM_TEMPLATES.keys())


COLOR_THEMES = {
    "Neutre": {
        "primary_color": "#333333",
        "secondary_color": "#F0F0F0",
        "accent_color": "#666666",
        "text_color": "#000000",
        "background_color": "#FFFFFF"
    },
    "Classique": {
        "primary_color": "#1A3A5F",
        "secondary_color": "#E8E8E8",
        "accent_color": "#C9A961",
        "text_color": "#2C2C2C",
        "background_color": "#FFFFFF"
    },
    "Moderne": {
        "primary_color": "#2C3E50",
        "secondary_color": "#ECF0F1",
        "accent_color": "#3498DB",
        "text_color": "#34495E",
        "background_color": "#FFFFFF"
    },
    "Nature": {
        "primary_color": "#2D5016",
        "secondary_color": "#E8F5E9",
        "accent_color": "#8BC34A",
        "text_color": "#1B5E20",
        "background_color": "#FFFFFF"
    },
    "Élégant": {
        "primary_color": "#4A148C",
        "secondary_color": "#F3E5F5",
        "accent_color": "#9C27B0",
        "text_color": "#4A148C",
        "background_color": "#FFFFFF"
    },
    "Minimaliste": {
        "primary_color": "#424242",
        "secondary_color": "#F5F5F5",
        "accent_color": "#757575",
        "text_color": "#212121",
        "background_color": "#FFFFFF"
    },
    "Vintage": {
        "primary_color": "#5D4037",
        "secondary_color": "#EFEBE9",
        "accent_color": "#D7CCC8",
        "text_color": "#3E2723",
        "background_color": "#FFF8E1"
    },
    "Océan": {
        "primary_color": "#006064",
        "secondary_color": "#E0F7FA",
        "accent_color": "#00BCD4",
        "text_color": "#004D40",
        "background_color": "#FFFFFF"
    },
    "Nuit": {
        "primary_color": "#1A237E",
        "secondary_color": "#E8EAF6",
        "accent_color": "#5C6BC0",
        "text_color": "#283593",
        "background_color": "#FAFAFA"
    }
}


def get_theme(theme_name):
    """Retourne un thème de couleurs."""
    return COLOR_THEMES.get(theme_name, COLOR_THEMES["Classique"])


def get_theme_names():
    """Retourne la liste des noms de thèmes disponibles."""
    return list(COLOR_THEMES.keys())
