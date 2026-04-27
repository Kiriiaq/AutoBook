"""SmartSlider : slider avec valeur, unite, echelle visuelle, impact."""

from __future__ import annotations

from typing import Callable, Optional

import customtkinter as ctk

from src.ui.components.design_system import COLORS, FONTS, SPACING


class SmartSlider(ctk.CTkFrame):
    def __init__(
        self,
        parent,
        label: str,
        from_: float,
        to: float,
        value: float,
        unit: str = "",
        steps: Optional[int] = None,
        scale_low_label: str = "Petit",
        scale_high_label: str = "Grand",
        impact_text: str = "",
        on_change: Optional[Callable[[float], None]] = None,
        formatter: Optional[Callable[[float], str]] = None,
        accent_color: str = "",
    ):
        super().__init__(parent, fg_color="transparent")
        self.unit = unit
        self.formatter = formatter or (
            lambda v: f"{int(v) if float(v).is_integer() else v}{unit}"
        )
        self.on_change = on_change
        self._value = ctk.DoubleVar(value=value)
        accent = accent_color or COLORS["primary"]

        # Header : label + valeur
        top = ctk.CTkFrame(self, fg_color="transparent")
        top.pack(fill="x")
        ctk.CTkLabel(top, text=label, font=FONTS["label_sm"],
                      text_color=COLORS["text"], anchor="w").pack(side="left")
        self.value_lbl = ctk.CTkLabel(
            top, text=self.formatter(value),
            font=FONTS["label_sm"], text_color=accent,
        )
        self.value_lbl.pack(side="right")

        # Slider
        kwargs = dict(
            from_=from_, to=to, variable=self._value,
            command=self._handle_change,
            progress_color=accent, button_color=accent,
            button_hover_color=accent,
        )
        if steps:
            kwargs["number_of_steps"] = steps
        self.slider = ctk.CTkSlider(self, **kwargs)
        self.slider.pack(fill="x", pady=(SPACING["xs"], 0))

        # Echelle
        scale = ctk.CTkFrame(self, fg_color="transparent")
        scale.pack(fill="x", pady=(SPACING["xxs"], 0))
        ctk.CTkLabel(scale, text=scale_low_label, font=FONTS["caption"],
                      text_color=COLORS["text_subtle"]).pack(side="left")
        ctk.CTkLabel(scale, text=scale_high_label, font=FONTS["caption"],
                      text_color=COLORS["text_subtle"]).pack(side="right")

        # Impact
        if impact_text:
            ctk.CTkLabel(
                self, text=impact_text, font=FONTS["caption"],
                text_color=COLORS["text_muted"],
                anchor="w", justify="left", wraplength=320,
            ).pack(fill="x", pady=(SPACING["xs"], 0))

    def _handle_change(self, val: float) -> None:
        self.value_lbl.configure(text=self.formatter(val))
        if self.on_change:
            self.on_change(val)

    def get(self) -> float:
        return float(self._value.get())

    def set(self, val: float) -> None:
        self._value.set(val)
        self.value_lbl.configure(text=self.formatter(val))
