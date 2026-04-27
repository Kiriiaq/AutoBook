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

        for mode in (UIMode.BEGINNER, UIMode.ADVANCED, UIMode.EXPERT):
            label = MODE["labels"][mode]
            glyph = IconLoader.fallback_text(_MODE_ICONS[mode])
            btn = ctk.CTkButton(
                self, text=f"  {glyph}  {label}",
                font=FONTS["label_sm"],
                fg_color=COLORS["primary"] if mode == current else "transparent",
                text_color=COLORS["text_on_primary"] if mode == current
                            else COLORS["text_muted"],
                hover_color=COLORS["primary_hover"] if mode == current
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
            if m == mode:
                btn.configure(fg_color=COLORS["primary"],
                              text_color=COLORS["text_on_primary"])
            else:
                btn.configure(fg_color="transparent",
                              text_color=COLORS["text_muted"])
        if self.on_change:
            self.on_change(mode)

    def get(self) -> UIMode:
        return self._current

    def set(self, mode: UIMode) -> None:
        self._select(mode)
