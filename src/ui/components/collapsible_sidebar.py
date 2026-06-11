"""CollapsibleSidebar : sidebar gauche rétractable.

Wrapper qui héberge le ProjectLibraryPanel et permet de le réduire à une
barre étroite (48 px) avec uniquement le bouton de toggle visible.

La largeur est animée par paliers (pas de tween Tkinter natif simple, mais
on configure directement la width et le pack/forget du contenu).
"""

from __future__ import annotations

from typing import Optional

import customtkinter as ctk

from src.ui.components.design_system import COLORS, FONTS, RADIUS, SPACING
from src.ui.components.icons import IconLoader


class CollapsibleSidebar(ctk.CTkFrame):
    EXPANDED_WIDTH = 240   # avant 280, reduit pour gagner de la zone centrale
    COLLAPSED_WIDTH = 44

    def __init__(
        self,
        parent,
        content_widget: Optional[ctk.CTkFrame] = None,
        title: str = "Projets",
        **kwargs,
    ):
        super().__init__(
            parent,
            width=self.EXPANDED_WIDTH,
            fg_color=COLORS["bg_card"],
            corner_radius=0,
            border_color=COLORS["border"],
            border_width=0,
            **kwargs,
        )
        # Empeche tout enfant (label/button) de forcer un agrandissement.
        # IMPORTANT : il faut les deux car CTkFrame peut etre place via
        # pack() OU grid() par son parent.
        self.pack_propagate(False)
        self.grid_propagate(False)
        self._expanded = True
        self._content_widget = content_widget
        self._title = title
        self._build_header()

        if content_widget is not None:
            self._mount_content()

    def _build_header(self) -> None:
        self._header = ctk.CTkFrame(self, fg_color="transparent", height=40)
        self._header.pack(fill="x", padx=SPACING["sm"], pady=(SPACING["sm"], 0))
        self._header.pack_propagate(False)

        # Toggle button (toujours visible, même replié)
        self._toggle_btn = ctk.CTkButton(
            self._header,
            text="◀",
            width=32,
            height=32,
            corner_radius=RADIUS["sm"],
            fg_color="transparent",
            hover_color=COLORS["bg_hover"],
            text_color=COLORS["text_muted"],
            font=FONTS["label_sm"],
            command=self.toggle,
        )
        self._toggle_btn.pack(side="right")

        self._title_lbl = ctk.CTkLabel(
            self._header,
            text=self._title,
            font=FONTS["label"],
            text_color=COLORS["text"],
            anchor="w",
        )
        self._title_lbl.pack(side="left", padx=(SPACING["xs"], 0))

    def _mount_content(self) -> None:
        if self._content_widget is None:
            return
        try:
            self._content_widget.pack(
                fill="both",
                expand=True,
                padx=SPACING["xs"],
                pady=(SPACING["xs"], SPACING["sm"]),
            )
        except Exception:
            pass

    def set_content(self, widget: ctk.CTkFrame) -> None:
        """Permet d'attacher (ou ré-attacher) le contenu après création."""
        self._content_widget = widget
        if self._expanded:
            self._mount_content()

    def toggle(self) -> None:
        if self._expanded:
            self.collapse()
        else:
            self.expand()

    def expand(self) -> None:
        if self._expanded:
            return
        self._expanded = True
        self.configure(width=self.EXPANDED_WIDTH)
        try:
            self._title_lbl.pack(side="left", padx=(SPACING["xs"], 0))
        except Exception:
            pass
        self._toggle_btn.configure(text="◀")
        if self._content_widget is not None:
            self._mount_content()

    def collapse(self) -> None:
        if not self._expanded:
            return
        self._expanded = False
        self.configure(width=self.COLLAPSED_WIDTH)
        try:
            self._title_lbl.pack_forget()
        except Exception:
            pass
        self._toggle_btn.configure(text="▶")
        if self._content_widget is not None:
            try:
                self._content_widget.pack_forget()
            except Exception:
                pass

    def is_expanded(self) -> bool:
        return self._expanded
