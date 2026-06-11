"""GroupCard : conteneur d'un groupe de parametres.

Implemente la delimitation qualitative entre groupes :
- Bandeau colore 4 px a gauche (couleur du groupe)
- Icone d'en-tete dans la couleur du groupe
- Titre + sous-titre narratif
- Chip d'etat synthetique (resume en 1 ligne)
- Badge "modifie" optionnel
- Section content interne pour les options
"""

from __future__ import annotations

from typing import Callable, Optional

import customtkinter as ctk

from src.ui.components.design_system import (
    COLORS, FONTS, RADIUS, SPACING, DIMENSIONS, GROUPS, GroupKey,
)
from src.ui.components.icons import IconLoader


class GroupCard(ctk.CTkFrame):
    """Carte avec bandeau accent + en-tete narratif + zone content."""

    def __init__(
        self,
        parent,
        group: GroupKey,
        title: Optional[str] = None,
        subtitle: Optional[str] = None,
        chip_text: str = "",
        collapsible: bool = False,
        collapsed: bool = False,
        on_reset: Optional[Callable] = None,
    ):
        super().__init__(
            parent,
            fg_color=COLORS["bg_card"],
            corner_radius=RADIUS["lg"],
            border_color=COLORS["border"],
            border_width=1,
        )
        self.group = group
        meta = GROUPS.get(group, {})
        self._accent = meta.get("accent", COLORS["primary"])
        self._accent_subtle = meta.get("accent_subtle", COLORS["primary_subtle"])
        self._accent_text = meta.get("accent_text", COLORS["primary"])
        self._title_text = title or meta.get("label", str(group.value).title())
        self._subtitle_text = subtitle or meta.get("subtitle", "")
        self._icon_name = meta.get("icon", "settings")
        self._chip_text = chip_text
        self._collapsible = collapsible
        self._collapsed = collapsed
        self._modified = False
        self._on_reset = on_reset
        self._build()

    def _build(self) -> None:
        # Container racine en grid : colonne 0 = bandeau accent, colonne 1 = contenu
        self.grid_columnconfigure(1, weight=1)

        # Bandeau accent vertical
        accent_bar = ctk.CTkFrame(
            self,
            fg_color=self._accent,
            corner_radius=0,
            width=DIMENSIONS["group_accent_bar_width"],
        )
        accent_bar.grid(row=0, column=0, sticky="nsw", rowspan=2)

        # Inner container
        inner = ctk.CTkFrame(self, fg_color="transparent")
        inner.grid(row=0, column=1, sticky="nsew", padx=(0, 0))
        inner.grid_columnconfigure(0, weight=1)

        # Header
        header = ctk.CTkFrame(inner, fg_color="transparent")
        header.pack(fill="x", padx=SPACING["base"],
                     pady=(SPACING["base"], SPACING["xs"]))

        # Icone du groupe
        icon_img = IconLoader.get(self._icon_name, size=DIMENSIONS["icon_size_lg"],
                                    color=self._accent)
        if icon_img is not None:
            ctk.CTkLabel(header, image=icon_img, text="").pack(
                side="left", padx=(0, SPACING["sm"]))
        else:
            ctk.CTkLabel(
                header, text=IconLoader.fallback_text(self._icon_name),
                font=FONTS["h2"], text_color=self._accent,
            ).pack(side="left", padx=(0, SPACING["sm"]))

        # Bloc titre / sous-titre
        text_block = ctk.CTkFrame(header, fg_color="transparent")
        text_block.pack(side="left", fill="x", expand=True)

        title_row = ctk.CTkFrame(text_block, fg_color="transparent")
        title_row.pack(fill="x", anchor="w")

        ctk.CTkLabel(
            title_row, text=self._title_text,
            font=FONTS["h3"], text_color=COLORS["text"],
            anchor="w",
        ).pack(side="left")

        # Badge "modifie"
        self._modified_dot = ctk.CTkLabel(
            title_row, text="", font=FONTS["caption"],
            text_color=self._accent, width=14,
        )
        self._modified_dot.pack(side="left", padx=(SPACING["xs"], 0))

        if self._subtitle_text:
            ctk.CTkLabel(
                text_block, text=self._subtitle_text,
                font=FONTS["caption"], text_color=COLORS["text_muted"],
                anchor="w", justify="left",
                wraplength=400,
            ).pack(fill="x", anchor="w")

        # Actions a droite (chip etat + collapse + reset)
        actions = ctk.CTkFrame(header, fg_color="transparent")
        actions.pack(side="right")

        if self._chip_text:
            self._chip = ctk.CTkLabel(
                actions, text=self._chip_text,
                font=FONTS["caption"],
                text_color=self._accent_text,
                fg_color=self._accent_subtle,
                corner_radius=RADIUS["pill"],
                padx=10, pady=2,
            )
            self._chip.pack(side="left", padx=SPACING["xs"])
        else:
            self._chip = None

        if self._on_reset is not None:
            self._reset_btn = ctk.CTkButton(
                actions, text=IconLoader.fallback_text("rotate-ccw"),
                font=FONTS["body"], width=28, height=28,
                fg_color="transparent",
                text_color=COLORS["text_muted"],
                hover_color=COLORS["bg_hover"],
                command=self._on_reset,
            )
            self._reset_btn.pack(side="left", padx=2)

        if self._collapsible:
            self._collapse_btn = ctk.CTkButton(
                actions,
                text=IconLoader.fallback_text(
                    "chevron-up" if not self._collapsed else "chevron-down"),
                font=FONTS["body"], width=28, height=28,
                fg_color="transparent",
                text_color=COLORS["text_muted"],
                hover_color=COLORS["bg_hover"],
                command=self._toggle_collapse,
            )
            self._collapse_btn.pack(side="left", padx=2)

        # Content
        self.content = ctk.CTkFrame(inner, fg_color="transparent")
        self.content.pack(fill="x", padx=SPACING["base"],
                           pady=(SPACING["xs"], SPACING["base"]))
        if self._collapsed:
            self.content.pack_forget()

    # ----- API ----------------------------------------------------------

    def set_chip(self, text: str) -> None:
        self._chip_text = text
        if self._chip is None and text:
            return  # Pas de slot chip cree ; refus silencieux
        if self._chip is not None:
            self._chip.configure(text=text)

    def set_modified(self, modified: bool) -> None:
        self._modified = modified
        try:
            self._modified_dot.configure(text="•" if modified else "")
        except Exception:
            pass

    def _toggle_collapse(self) -> None:
        self._collapsed = not self._collapsed
        if self._collapsed:
            self.content.pack_forget()
            self._collapse_btn.configure(
                text=IconLoader.fallback_text("chevron-down"))
        else:
            self.content.pack(fill="x", padx=SPACING["base"],
                              pady=(SPACING["xs"], SPACING["base"]))
            self._collapse_btn.configure(
                text=IconLoader.fallback_text("chevron-up"))

    @property
    def accent(self) -> str:
        return self._accent
