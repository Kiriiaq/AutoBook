"""QuickDropZone : zone de drop pour creer un projet rapide.

Affichee en mode 'reutilisation' (apres au moins 1 album genere) :
permet de glisser/deposer un dossier (ou cliquer pour parcourir) afin
de creer instantanement un nouveau projet a partir de la config courante.
"""

from __future__ import annotations

from pathlib import Path
from tkinter import filedialog
from typing import Callable, Optional

import customtkinter as ctk

from src.ui.components.design_system import COLORS, FONTS, RADIUS, SPACING
from src.ui.components.icons import IconLoader


class QuickDropZone(ctk.CTkFrame):
    """Bandeau cliquable + (theoriquement) drop-target."""

    def __init__(
        self,
        parent,
        on_folder_picked: Optional[Callable[[str], None]] = None,
    ):
        super().__init__(
            parent, fg_color=COLORS["primary_subtle"],
            corner_radius=RADIUS["lg"],
            border_color=COLORS["primary"], border_width=2,
            height=80,
        )
        self.on_folder_picked = on_folder_picked
        self._build()

    def _build(self) -> None:
        inner = ctk.CTkFrame(self, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=SPACING["base"],
                    pady=SPACING["sm"])

        # Icone a gauche
        icon_block = ctk.CTkFrame(inner, fg_color="transparent")
        icon_block.pack(side="left", padx=(0, SPACING["base"]))
        icon_img = IconLoader.get("folder-input", size=32, color=COLORS["primary"])
        if icon_img is not None:
            ctk.CTkLabel(icon_block, image=icon_img, text="").pack()
        else:
            ctk.CTkLabel(
                icon_block, text=IconLoader.fallback_text("folder-input"),
                font=FONTS["display"], text_color=COLORS["primary"],
            ).pack()

        # Texte
        text_block = ctk.CTkFrame(inner, fg_color="transparent")
        text_block.pack(side="left", fill="both", expand=True)

        ctk.CTkLabel(
            text_block,
            text="Ajout rapide d'un nouveau projet",
            font=FONTS["label"], text_color=COLORS["text"], anchor="w",
        ).pack(anchor="w")
        ctk.CTkLabel(
            text_block,
            text="Cliquez pour selectionner un dossier — la configuration "
                 "courante sera reutilisee.",
            font=FONTS["caption"], text_color=COLORS["text_muted"],
            anchor="w", justify="left",
        ).pack(anchor="w")

        # Bouton a droite
        ctk.CTkButton(
            inner, text="Parcourir un dossier",
            font=FONTS["button"], height=40,
            fg_color=COLORS["primary"], hover_color=COLORS["primary_hover"],
            text_color="white", command=self._pick_folder,
        ).pack(side="right")

        # Clic sur tout le bandeau = parcourir
        for w in self._iter(inner):
            try:
                w.bind("<Button-1>", lambda e: self._pick_folder())
            except Exception:
                continue

    def _iter(self, w):
        yield w
        for child in w.winfo_children():
            yield from self._iter(child)

    def _pick_folder(self) -> None:
        folder = filedialog.askdirectory(
            title="Selectionnez un dossier pour le nouveau projet"
        )
        if folder and self.on_folder_picked:
            self.on_folder_picked(folder)
