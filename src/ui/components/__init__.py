"""Composants UI reutilisables d'AutoBook.

Lot D audit 2026-06-11 : les composants jamais instancies (GroupCard,
QuickDropZone, SmartSlider, ModeToggle) et les listes de choix jamais
affichees (orientation, style couverture, filtres, styles photo, modes
layout) ont ete deplaces vers _archive/.
"""

from src.ui.components.choice_presets import (
    PAGE_FORMAT_CHOICES,
    SORT_CHOICES,
    TEMPLATE_CHOICES,
)
from src.ui.components.collapsible_sidebar import CollapsibleSidebar
from src.ui.components.color_picker import PRESET_PALETTE, ColorPicker
from src.ui.components.command_palette import CommandPalette
from src.ui.components.design_system import (
    ADVANCED_GROUPS,
    BEGINNER_GROUPS,
    COLORS,
    DIMENSIONS,
    FONTS,
    GROUP_GAP,
    GROUPS,
    MODE,
    OPTION_GAP,
    RADIUS,
    SPACING,
    TRANSITIONS,
    GroupKey,
    UIMode,
    get_group_color,
)
from src.ui.components.icons import IconLoader
from src.ui.components.option_card import OptionCard, OptionCardGroup, OptionChoice
from src.ui.components.preview_pane import PreviewPane
from src.ui.components.project_library import ProjectLibraryPanel, ProjectRow
from src.ui.components.stepper import Stepper
from src.ui.components.toast import Toast, ToastManager
from src.ui.components.wizard import WizardWindow

__all__ = [
    # Design system
    "COLORS", "FONTS", "RADIUS", "SPACING", "DIMENSIONS", "TRANSITIONS",
    "GROUPS", "GroupKey", "UIMode", "MODE",
    "BEGINNER_GROUPS", "ADVANCED_GROUPS",
    "GROUP_GAP", "OPTION_GAP", "get_group_color",
    # Icons
    "IconLoader",
    # Components
    "OptionCard", "OptionCardGroup", "OptionChoice",
    "PreviewPane",
    "Toast", "ToastManager",
    "WizardWindow",
    "ProjectLibraryPanel", "ProjectRow",
    "Stepper", "CollapsibleSidebar", "CommandPalette",
    "ColorPicker", "PRESET_PALETTE",
    # Choice presets
    "PAGE_FORMAT_CHOICES", "SORT_CHOICES", "TEMPLATE_CHOICES",
]
