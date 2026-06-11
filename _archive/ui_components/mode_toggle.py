"""ModeToggle : switch Debutant / Avance / Expert."""

from __future__ import annotations

from typing import Callable, Optional

import customtkinter as ctk

from src.ui.components.design_system import (
    COLORS, FONTS, RADIUS, MODE, UIMode,
)
from src.ui.components.icons import IconLoader


_MODE_ICONS = {
    UIMode.BEGINNER: "user",
    UIMode.ADVANCED: "wand",
    UIMode.EXPERT: "tools",
}


class ModeToggle(ctk.CTkFrame):
    def __init__(
        self,
        parent,
        current: UIMode = UIMode.BEGINNER,
        on_change: Optional[Callable[[UIMode], None]] = None,
    ):
        super().__init__(
            parent, fg_color=COLORS["bg_hover"],
            corner_radius=RADIUS["pill"], height=36,
        )
        self._current = current
        self.on_change = on_change
        self._buttons = {}
        # Memorise les images pour eviter le garbage-collect des CTkImage.
        self._icon_imgs = {}

        for mode in (UIMode.BEGINNER, UIMode.ADVANCED, UIMode.EXPERT):
            label = MODE["labels"][mode]
            is_active = mode == current
            # Icone vectorielle (vrai dessin Lucide-like), pas l'emoji fallback,
            # pour assurer un rendu net et coherent quel que soit le bouton.
            icon_color = (
                COLORS["text_on_primary"] if is_active else COLORS["text_muted"]
            )
            icon_img = IconLoader.get(_MODE_ICONS[mode], size=16,
                                       color=icon_color)
            if icon_img is None:
                # Fallback Unicode si Pillow indisponible.
                text = f"  {IconLoader.fallback_text(_MODE_ICONS[mode])}  {label}"
                btn = ctk.CTkButton(
                    self, text=text, font=FONTS["label_sm"],
                    fg_color=COLORS["primary"] if is_active else "transparent",
                    text_color=icon_color,
                    hover_color=COLORS["primary_hover"] if is_active
                                  else COLORS["border"],
                    corner_radius=RADIUS["pill"], height=28,
                    command=lambda m=mode: self._select(m),
                )
            else:
                self._icon_imgs[mode] = icon_img
                btn = ctk.CTkButton(
                    self, text=f"  {label}", image=icon_img, compound="left",
                    font=FONTS["label_sm"],
                    fg_color=COLORS["primary"] if is_active else "transparent",
                    text_color=icon_color,
                    hover_color=COLORS["primary_hover"] if is_active
                                  else COLORS["border"],
                    corner_radius=RADIUS["pill"], height=28,
                    command=lambda m=mode: self._select(m),
                )
            btn.pack(side="left", padx=2, pady=2)
            self._buttons[mode] = btn

    def _select(self, mode: UIMode) -> None:
        if mode == self._current:
            return
        self._current = mode
        for m, btn in self._buttons.items():
            is_active = m == mode
            icon_color = (
                COLORS["text_on_primary"] if is_active else COLORS["text_muted"]
            )
            # On regenere l'icone vectorielle avec la couleur correspondante
            # pour conserver la coherence visuelle (active = blanc / inactif = gris).
            new_img = IconLoader.get(_MODE_ICONS[m], size=16, color=icon_color)
            if new_img is not None:
                self._icon_imgs[m] = new_img
                btn.configure(
                    fg_color=COLORS["primary"] if is_active else "transparent",
                    text_color=icon_color,
                    image=new_img,
                    hover_color=COLORS["primary_hover"] if is_active
                                  else COLORS["border"],
                )
            else:
                btn.configure(
                    fg_color=COLORS["primary"] if is_active else "transparent",
                    text_color=icon_color,
                    hover_color=COLORS["primary_hover"] if is_active
                                  else COLORS["border"],
                )
        if self.on_change:
            self.on_change(mode)

    def get(self) -> UIMode:
        return self._current

    def set(self, mode: UIMode) -> None:
        self._select(mode)
