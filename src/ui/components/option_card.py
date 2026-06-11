"""OptionCard / OptionCardGroup : choix visuels avec apercu integre.

Chaque OptionCard montre :
- Icone + Titre
- Apercu visuel miniature (canvas dessine via callback)
- Description courte
- Exemple d'usage
- Impact sur le rendu
- Indicateur de selection (bordure + check)
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, List, Optional

import customtkinter as ctk

from src.ui.components.design_system import COLORS, DIMENSIONS, FONTS, RADIUS, SPACING
from src.ui.components.icons import IconLoader


@dataclass
class OptionChoice:
    value: str
    label: str
    description: str = ""
    example: str = ""
    impact: str = ""
    icon: str = ""
    preview_drawer: Optional[Callable] = None  # (canvas, w, h) -> None
    accent_color: Optional[str] = None  # Couleur accent (groupe parent)
    # Hauteur de la zone d'apercu (default 64 px). On peut la pousser jusqu'a
    # 200 px pour les templates pour qu'on voie vraiment le mockup.
    preview_height: int = 64


class OptionCard(ctk.CTkFrame):
    """Vignette cliquable pour un choix."""

    def __init__(
        self,
        parent,
        choice: OptionChoice,
        selected: bool = False,
        on_select: Optional[Callable[[OptionChoice], None]] = None,
        width: int = DIMENSIONS["option_card_width"],
        height: int = DIMENSIONS["option_card_height"],
        accent_color: Optional[str] = None,
    ):
        super().__init__(
            parent,
            fg_color=COLORS["bg_card"],
            border_color=COLORS["border"],
            border_width=1,
            corner_radius=RADIUS["lg"],
            width=width,
            height=height,
        )
        self.pack_propagate(False)
        self.grid_propagate(False)
        self.choice = choice
        self.on_select = on_select
        self._selected = False
        self._accent = accent_color or choice.accent_color or COLORS["primary"]
        # Wraplength base sur la VRAIE largeur de la carte (et plus la valeur
        # par defaut de DIMENSIONS). Sans ca les cartes plus larges que la
        # taille standard tronquaient le texte (180 px ≠ 170 px par defaut).
        self._wrap = max(80, width - 2 * SPACING["md"] - 4)
        self._build()
        self.set_selected(selected)
        self._bind_clicks()

    def _build(self) -> None:
        # Header : icone + titre + check
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=SPACING["md"],
                    pady=(SPACING["md"], SPACING["xs"]))

        if self.choice.icon:
            icon_img = IconLoader.get(self.choice.icon, size=20, color=self._accent)
            if icon_img is not None:
                ctk.CTkLabel(header, image=icon_img, text="").pack(
                    side="left", padx=(0, SPACING["sm"]))
            else:
                ctk.CTkLabel(
                    header, text=IconLoader.fallback_text(self.choice.icon),
                    font=FONTS["h3"], text_color=self._accent,
                ).pack(side="left", padx=(0, SPACING["sm"]))

        self.title_lbl = ctk.CTkLabel(
            header, text=self.choice.label, font=FONTS["label"],
            text_color=COLORS["text"], anchor="w",
        )
        self.title_lbl.pack(side="left", fill="x", expand=True)

        self.check_lbl = ctk.CTkLabel(
            header, text="", font=FONTS["label"],
            text_color=self._accent, width=16,
        )
        self.check_lbl.pack(side="right")

        # Apercu visuel — hauteur configurable via OptionChoice.preview_height
        if self.choice.preview_drawer is not None:
            preview = ctk.CTkFrame(
                self, fg_color=COLORS["bg_hover"],
                corner_radius=RADIUS["base"],
                height=max(64, int(self.choice.preview_height)),
            )
            preview.pack(fill="x", padx=SPACING["md"],
                          pady=(SPACING["xs"], SPACING["xs"]))
            preview.pack_propagate(False)
            self._preview_frame = preview
            self.after(20, self._draw_preview)

        # Description
        if self.choice.description:
            ctk.CTkLabel(
                self, text=self.choice.description,
                font=FONTS["body_sm"], text_color=COLORS["text_muted"],
                wraplength=self._wrap,
                justify="left", anchor="w",
            ).pack(fill="x", padx=SPACING["md"], pady=(SPACING["xs"], 0))

        # Exemple
        if self.choice.example:
            ctk.CTkLabel(
                self, text=f"Ex : {self.choice.example}",
                font=FONTS["caption"], text_color=COLORS["text_subtle"],
                wraplength=self._wrap,
                justify="left", anchor="w",
            ).pack(fill="x", padx=SPACING["md"], pady=(SPACING["xxs"], 0))

        # Impact
        if self.choice.impact:
            ctk.CTkLabel(
                self, text=f"Impact : {self.choice.impact}",
                font=FONTS["caption"], text_color=self._accent,
                wraplength=self._wrap,
                justify="left", anchor="w",
            ).pack(fill="x", padx=SPACING["md"],
                   pady=(SPACING["xxs"], SPACING["md"]))

    def _draw_preview(self) -> None:
        if not hasattr(self, "_preview_frame"):
            return
        canvas = ctk.CTkCanvas(
            self._preview_frame, bg=COLORS["bg_hover"],
            highlightthickness=0,
        )
        canvas.pack(fill="both", expand=True)
        self.update_idletasks()
        w = self._preview_frame.winfo_width() or 140
        h = self._preview_frame.winfo_height() or 64
        try:
            self.choice.preview_drawer(canvas, w, h)
        except Exception:
            pass

    def _bind_clicks(self) -> None:
        for w in self._iter_widgets(self):
            try:
                w.bind("<Button-1>", self._on_click)
                w.bind("<Enter>", self._on_hover_enter)
                w.bind("<Leave>", self._on_hover_leave)
            except Exception:
                continue

    def _iter_widgets(self, w):
        yield w
        for child in w.winfo_children():
            yield from self._iter_widgets(child)

    def _on_click(self, event=None) -> None:
        if self.on_select:
            self.on_select(self.choice)

    def _on_hover_enter(self, event=None) -> None:
        if not self._selected:
            self.configure(border_color=self._accent, border_width=2)

    def _on_hover_leave(self, event=None) -> None:
        if not self._selected:
            self.configure(border_color=COLORS["border"], border_width=1)

    def set_selected(self, selected: bool) -> None:
        self._selected = selected
        if selected:
            self.configure(
                border_color=self._accent, border_width=2,
                fg_color=COLORS["bg_selected"],
            )
            self.check_lbl.configure(text=IconLoader.fallback_text("check"))
        else:
            self.configure(
                border_color=COLORS["border"], border_width=1,
                fg_color=COLORS["bg_card"],
            )
            self.check_lbl.configure(text="")


class OptionCardGroup(ctk.CTkFrame):
    """Groupe de OptionCard avec selection unique."""

    def __init__(
        self,
        parent,
        choices: List[OptionChoice],
        selected_value: str = "",
        on_change: Optional[Callable[[str], None]] = None,
        columns: int = 2,
        card_width: int = DIMENSIONS["option_card_width"],
        card_height: int = DIMENSIONS["option_card_height"],
        accent_color: Optional[str] = None,
    ):
        super().__init__(parent, fg_color="transparent")
        self.choices = choices
        self.on_change = on_change
        self._selected_value = selected_value
        self._cards: List[OptionCard] = []
        self._accent = accent_color
        self._build(columns, card_width, card_height)

    def _build(self, columns, card_w, card_h) -> None:
        for i, choice in enumerate(self.choices):
            card = OptionCard(
                self, choice,
                selected=(choice.value == self._selected_value),
                on_select=self._handle_select,
                width=card_w, height=card_h,
                accent_color=self._accent,
            )
            r, c = divmod(i, columns)
            card.grid(row=r, column=c, padx=SPACING["sm"],
                       pady=SPACING["sm"], sticky="nsew")
            self._cards.append(card)
        for c in range(columns):
            self.grid_columnconfigure(c, weight=1)

    def _handle_select(self, choice: OptionChoice) -> None:
        self._selected_value = choice.value
        for card in self._cards:
            card.set_selected(card.choice.value == choice.value)
        if self.on_change:
            self.on_change(choice.value)

    def get(self) -> str:
        return self._selected_value

    def set(self, value: str) -> None:
        self._selected_value = value
        for card in self._cards:
            card.set_selected(card.choice.value == value)
