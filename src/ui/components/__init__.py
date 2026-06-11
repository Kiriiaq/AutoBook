"""Composants UI reutilisables d'AutoBook."""

from src.ui.components.design_system import (
    COLORS, FONTS, RADIUS, SPACING, DIMENSIONS, TRANSITIONS,
    GROUPS, GroupKey, UIMode, MODE,
    BEGINNER_GROUPS, ADVANCED_GROUPS, GROUP_GAP, OPTION_GAP,
    get_group_color,
)
from src.ui.components.icons import IconLoader
from src.ui.components.option_card import OptionCard, OptionCardGroup, OptionChoice
from src.ui.components.group_card import GroupCard
from src.ui.components.preview_pane import PreviewPane
from src.ui.components.toast import Toast, ToastManager
from src.ui.components.smart_slider import SmartSlider
from src.ui.components.mode_toggle import ModeToggle
from src.ui.components.wizard import WizardWindow
from src.ui.components.quick_drop_zone import QuickDropZone
from src.ui.components.choice_presets import (
    PAGE_FORMAT_CHOICES, ORIENTATION_CHOICES, COVER_STYLE_CHOICES,
    SORT_CHOICES, PHOTO_FILTER_CHOICES, PHOTO_STYLE_CHOICES,
    LAYOUT_MODE_CHOICES, TEMPLATE_CHOICES,
)
from src.ui.components.project_library import ProjectLibraryPanel, ProjectRow
from src.ui.components.stepper import Stepper
from src.ui.components.collapsible_sidebar import CollapsibleSidebar
from src.ui.components.command_palette import CommandPalette
from src.ui.components.color_picker import ColorPicker, PRESET_PALETTE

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
    "GroupCard", "PreviewPane",
    "Toast", "ToastManager",
    "SmartSlider", "ModeToggle",
    "WizardWindow", "QuickDropZone",
    "ProjectLibraryPanel", "ProjectRow",
    "Stepper", "CollapsibleSidebar", "CommandPalette",
    "ColorPicker", "PRESET_PALETTE",
    # Choice presets
    "PAGE_FORMAT_CHOICES", "ORIENTATION_CHOICES", "COVER_STYLE_CHOICES",
    "SORT_CHOICES", "PHOTO_FILTER_CHOICES", "PHOTO_STYLE_CHOICES",
    "LAYOUT_MODE_CHOICES", "TEMPLATE_CHOICES",
]
