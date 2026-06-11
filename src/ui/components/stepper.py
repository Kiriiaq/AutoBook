"""Stepper : indicateur visuel de progression dans un parcours multi-étapes.

Affiche N cercles numérotés reliés par des traits horizontaux. Chaque cercle
peut être :
- done   : étape franchie (rond vert avec un check)
- active : étape courante (rond bleu avec son numéro)
- pending: étape future (rond gris vide)

Le composant est cliquable : cliquer sur un cercle peut déclencher un callback.
Utilisé sous les onglets principaux pour matérialiser le pipeline
Source → Mise en page → Style → Texte → Export.
"""

from __future__ import annotations

from typing import Callable, List, Optional

import customtkinter as ctk

from src.ui.components.design_system import COLORS, FONTS, RADIUS, SPACING


class Stepper(ctk.CTkFrame):
    """Stepper horizontal compact (hauteur 32 px).

    Largeur totale approximative pour N etapes : N * (DOT + LABEL + LINE)
    Avec dot=18, label~50, line=20 -> ~90 px par etape soit 450 pour 5
    etapes. Tient confortablement dans 600 px.
    """

    DOT_SIZE = 18
    LINE_HEIGHT = 2
    LINE_WIDTH = 20

    def __init__(
        self,
        parent,
        steps: List[str],
        current: int = 0,
        on_step_click: Optional[Callable[[int], None]] = None,
        **kwargs,
    ):
        super().__init__(
            parent,
            fg_color="transparent",
            height=32,
            **kwargs,
        )
        self.pack_propagate(False)
        self.steps = steps
        self._current = current
        self._on_step_click = on_step_click
        self._dots: List[ctk.CTkLabel] = []
        self._labels: List[ctk.CTkLabel] = []
        self._build()

    def _build(self) -> None:
        for i, label in enumerate(self.steps):
            dot = ctk.CTkLabel(
                self,
                text=str(i + 1),
                width=self.DOT_SIZE,
                height=self.DOT_SIZE,
                corner_radius=self.DOT_SIZE // 2,
                fg_color=COLORS["border"],
                text_color=COLORS["text_muted"],
                font=FONTS["caption"],
                cursor="hand2" if self._on_step_click else "",
            )
            dot.pack(side="left", padx=(0, SPACING["xxs"]))
            self._dots.append(dot)

            text = ctk.CTkLabel(
                self,
                text=label,
                font=FONTS["caption"],
                text_color=COLORS["text_muted"],
                cursor="hand2" if self._on_step_click else "",
            )
            text.pack(side="left", padx=(0, SPACING["xs"]))
            self._labels.append(text)

            if self._on_step_click:
                dot.bind("<Button-1>", lambda _e, idx=i: self._on_step_click(idx))
                text.bind("<Button-1>", lambda _e, idx=i: self._on_step_click(idx))

            if i < len(self.steps) - 1:
                line = ctk.CTkFrame(
                    self,
                    height=self.LINE_HEIGHT,
                    width=self.LINE_WIDTH,
                    fg_color=COLORS["border"],
                )
                line.pack(
                    side="left",
                    padx=(0, SPACING["xs"]),
                    pady=(self.DOT_SIZE // 2) - (self.LINE_HEIGHT // 2),
                )

        self._refresh_styles()

    def _refresh_styles(self) -> None:
        for i, (dot, label) in enumerate(zip(self._dots, self._labels)):
            if i < self._current:
                dot.configure(
                    text="✓",
                    fg_color=COLORS["success"],
                    text_color=COLORS["text_on_primary"],
                )
                label.configure(text_color=COLORS["text_muted"])
            elif i == self._current:
                dot.configure(
                    text=str(i + 1),
                    fg_color=COLORS["primary"],
                    text_color=COLORS["text_on_primary"],
                )
                label.configure(text_color=COLORS["text"])
            else:
                dot.configure(
                    text=str(i + 1),
                    fg_color=COLORS["border"],
                    text_color=COLORS["text_muted"],
                )
                label.configure(text_color=COLORS["text_muted"])

    def set_current(self, idx: int) -> None:
        """Met à jour l'étape active. Indices invalides sont silencieusement clampés."""
        idx = max(0, min(idx, len(self.steps) - 1))
        if idx == self._current:
            return
        self._current = idx
        self._refresh_styles()

    def get_current(self) -> int:
        return self._current
