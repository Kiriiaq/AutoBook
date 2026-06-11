"""CommandPalette : palette de commandes globale (Ctrl+K).

Popup centrée avec :
- Champ de recherche (focus auto)
- Liste filtrée des actions disponibles
- Échap pour fermer
- Entrée pour exécuter la première action visible

Chaque action est un tuple (label, callback). Le filtrage est case-insensitive
sur le label.
"""

from __future__ import annotations

from typing import Callable, List, Tuple

import customtkinter as ctk

from src.ui.components.design_system import COLORS, FONTS, RADIUS, SPACING


Action = Tuple[str, Callable[[], None]]


class CommandPalette(ctk.CTkToplevel):
    WIDTH = 560
    HEIGHT = 360
    MAX_RESULTS = 12

    def __init__(self, parent, actions: List[Action]):
        super().__init__(parent)
        self.overrideredirect(True)
        self.attributes("-topmost", True)
        self.configure(fg_color=COLORS["bg_card"])
        self.actions = actions
        self._buttons: List[ctk.CTkButton] = []
        self._filtered: List[Action] = list(actions)

        self._center_on_parent(parent)
        self._build()
        self._render(self._filtered)

        self._search.focus_set()
        self.bind("<Escape>", lambda _e: self.destroy())
        self.bind("<FocusOut>", self._on_focus_out)
        try:
            self.grab_set()
        except Exception:
            pass

    def _center_on_parent(self, parent) -> None:
        try:
            parent.update_idletasks()
            px = parent.winfo_rootx()
            py = parent.winfo_rooty()
            pw = parent.winfo_width()
            x = px + (pw - self.WIDTH) // 2
            y = py + 80
            self.geometry(f"{self.WIDTH}x{self.HEIGHT}+{x}+{y}")
        except Exception:
            self.geometry(f"{self.WIDTH}x{self.HEIGHT}+200+200")

    def _build(self) -> None:
        wrap = ctk.CTkFrame(
            self,
            fg_color=COLORS["bg_card"],
            corner_radius=RADIUS["lg"],
            border_color=COLORS["border_strong"],
            border_width=1,
        )
        wrap.pack(fill="both", expand=True, padx=2, pady=2)

        self._search = ctk.CTkEntry(
            wrap,
            font=FONTS["body_lg"],
            height=44,
            placeholder_text="Tapez pour rechercher une action...",
            fg_color=COLORS["bg_card"],
            border_color=COLORS["border"],
        )
        self._search.pack(fill="x", padx=SPACING["sm"], pady=(SPACING["sm"], SPACING["xs"]))
        self._search.bind("<KeyRelease>", self._on_search)
        self._search.bind("<Return>", self._on_enter)
        self._search.bind("<Down>", self._focus_first)

        sep = ctk.CTkFrame(wrap, height=1, fg_color=COLORS["border"])
        sep.pack(fill="x", padx=SPACING["sm"])

        self._listbox = ctk.CTkScrollableFrame(
            wrap,
            fg_color="transparent",
            scrollbar_button_color=COLORS["border"],
        )
        self._listbox.pack(fill="both", expand=True, padx=SPACING["xs"], pady=SPACING["xs"])

        # Hint bottom
        hint = ctk.CTkLabel(
            wrap,
            text="Entrée : exécuter  ·  Échap : fermer  ·  ↓ : naviguer",
            font=FONTS["caption"],
            text_color=COLORS["text_subtle"],
        )
        hint.pack(pady=(0, SPACING["xs"]))

    def _on_search(self, _event) -> None:
        q = self._search.get().strip().lower()
        if not q:
            self._filtered = list(self.actions)
        else:
            self._filtered = [
                (label, cb) for label, cb in self.actions
                if q in label.lower()
            ]
        self._render(self._filtered)

    def _on_enter(self, _event) -> None:
        if self._filtered:
            label, cb = self._filtered[0]
            self._execute(cb)

    def _focus_first(self, _event) -> None:
        if self._buttons:
            try:
                self._buttons[0].focus_set()
            except Exception:
                pass

    def _render(self, items: List[Action]) -> None:
        for w in self._listbox.winfo_children():
            w.destroy()
        self._buttons = []

        if not items:
            ctk.CTkLabel(
                self._listbox,
                text="Aucune action correspondante.",
                font=FONTS["body_sm"],
                text_color=COLORS["text_muted"],
            ).pack(pady=SPACING["lg"])
            return

        for label, cb in items[: self.MAX_RESULTS]:
            btn = ctk.CTkButton(
                self._listbox,
                text=label,
                anchor="w",
                height=34,
                corner_radius=RADIUS["sm"],
                fg_color="transparent",
                text_color=COLORS["text"],
                hover_color=COLORS["bg_hover"],
                font=FONTS["body"],
                command=lambda c=cb: self._execute(c),
            )
            btn.pack(fill="x", pady=1, padx=SPACING["xs"])
            self._buttons.append(btn)

    def _execute(self, callback: Callable[[], None]) -> None:
        try:
            self.destroy()
        finally:
            try:
                callback()
            except Exception:
                import logging
                logging.exception("Command palette action failed")

    def _on_focus_out(self, _event) -> None:
        # Se ferme uniquement si on a cliqué hors de la palette.
        # FocusOut peut être émis lors du clic sur les enfants : on tolère.
        try:
            focused = self.focus_get()
            if focused is None or not str(focused).startswith(str(self)):
                self.destroy()
        except Exception:
            pass
