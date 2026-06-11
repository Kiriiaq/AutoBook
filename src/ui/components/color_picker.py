"""ColorPicker : selecteur de couleur visuel avec palette large.

Conçu pour remplacer le CTkEntry hexadecimal qu'on imposait jusqu'ici
aux utilisateurs : on ouvre un popup avec une palette de 64 couleurs
preconçues + un bouton "Plus de couleurs..." qui delegue au
tk.colorchooser systeme. L'utilisateur n'a plus jamais besoin de taper
un code hex.

Usage :
    cp = ColorPicker(parent, variable=my_string_var)
    cp.pack(...)
    # my_string_var contiendra toujours "#RRGGBB"
"""

from __future__ import annotations

import tkinter as tk
from tkinter import colorchooser
from typing import Optional

import customtkinter as ctk

from src.ui.components.design_system import COLORS, FONTS, RADIUS, SPACING


# ============================================================================
# Palette : 8 colonnes x 8 lignes = 64 couleurs couvrant l'essentiel
# ============================================================================

PRESET_PALETTE = [
    # Ligne 1 : neutres (du blanc au noir)
    ["#FFFFFF", "#F5F5F5", "#E5E7EB", "#D1D5DB",
     "#9CA3AF", "#6B7280", "#374151", "#000000"],
    # Ligne 2 : rouges / corail
    ["#FEE2E2", "#FCA5A5", "#F87171", "#EF4444",
     "#DC2626", "#B91C1C", "#991B1B", "#7F1D1D"],
    # Ligne 3 : oranges
    ["#FFEDD5", "#FDBA74", "#FB923C", "#F97316",
     "#EA580C", "#C2410C", "#9A3412", "#7C2D12"],
    # Ligne 4 : jaunes / ambres
    ["#FEF3C7", "#FDE68A", "#FCD34D", "#F59E0B",
     "#D97706", "#B45309", "#92400E", "#78350F"],
    # Ligne 5 : verts
    ["#D1FAE5", "#86EFAC", "#4ADE80", "#22C55E",
     "#16A34A", "#15803D", "#166534", "#14532D"],
    # Ligne 6 : cyans / sarcelles
    ["#CFFAFE", "#67E8F9", "#22D3EE", "#06B6D4",
     "#0891B2", "#0E7490", "#155E75", "#164E63"],
    # Ligne 7 : bleus / indigos
    ["#DBEAFE", "#93C5FD", "#60A5FA", "#3B82F6",
     "#2563EB", "#1D4ED8", "#1E40AF", "#1E3A8A"],
    # Ligne 8 : violets / roses
    ["#F3E8FF", "#D8B4FE", "#A855F7", "#7C3AED",
     "#EC4899", "#DB2777", "#9F1239", "#831843"],
]


class ColorPicker(ctk.CTkFrame):
    """Bouton-pastille qui ouvre un popup palette quand on clique dessus.

    Le widget affiche un carre coloré (la couleur actuelle) + un libelle
    optionnel ; au clic, un popup s'ouvre avec :
      - une grille de 64 swatches preconçus,
      - un bouton "Plus de couleurs..." qui lance le selecteur systeme.
    """

    def __init__(
        self,
        parent,
        variable: tk.StringVar,
        label: Optional[str] = None,
        on_change=None,
        swatch_size: int = 28,
    ):
        super().__init__(parent, fg_color="transparent")
        self.variable = variable
        self.on_change = on_change
        self._popup: Optional[tk.Toplevel] = None

        # Carre de couleur (pastille) cliquable
        self._swatch = ctk.CTkFrame(
            self,
            fg_color=self._sanitize(variable.get()),
            corner_radius=6,
            border_color=COLORS["border_strong"],
            border_width=1,
            width=swatch_size, height=swatch_size,
        )
        self._swatch.pack(side="left", padx=(0, SPACING["sm"]))
        self._swatch.pack_propagate(False)

        # Libelle hex pour ceux qui veulent lire la valeur
        self._hex_lbl = ctk.CTkLabel(
            self, textvariable=variable,
            font=FONTS["caption"], text_color=COLORS["text_muted"],
        )
        self._hex_lbl.pack(side="left", padx=(0, SPACING["sm"]))

        # Bouton "Changer"
        self._btn = ctk.CTkButton(
            self, text=label or "Changer",
            command=self._open_popup,
            width=80, height=swatch_size,
            corner_radius=6, font=FONTS["label_sm"],
            fg_color="transparent", text_color=COLORS["text"],
            hover_color=COLORS["bg_hover"],
            border_width=1, border_color=COLORS["border"],
        )
        self._btn.pack(side="left")

        # Clique aussi sur le swatch pour ouvrir le popup
        for child in self._swatch.winfo_children() + [self._swatch]:
            try:
                child.bind("<Button-1>", lambda _e: self._open_popup())
            except Exception:
                pass
        self._swatch.bind("<Button-1>", lambda _e: self._open_popup())

        # MAJ visuelle quand la var change ailleurs
        try:
            variable.trace_add("write", self._on_var_change)
        except Exception:
            pass

    # ---------- Helpers ---------------------------------------------------

    @staticmethod
    def _sanitize(color: str) -> str:
        """Retourne une couleur hex valide ou un fallback."""
        if not color:
            return "#FFFFFF"
        color = color.strip()
        if not color.startswith("#"):
            color = "#" + color
        if len(color) not in (4, 7):
            return "#FFFFFF"
        try:
            int(color[1:], 16)
        except ValueError:
            return "#FFFFFF"
        return color.upper()

    def _on_var_change(self, *_):
        try:
            self._swatch.configure(fg_color=self._sanitize(self.variable.get()))
        except Exception:
            pass

    def set_enabled(self, enabled: bool) -> None:
        """Active / desactive le picker (utilise pour les options non cablees)."""
        try:
            self._btn.configure(state="normal" if enabled else "disabled")
            if enabled:
                self._swatch.bind("<Button-1>", lambda _e: self._open_popup())
            else:
                self._swatch.unbind("<Button-1>")
        except Exception:
            pass

    def _set_color(self, color: str) -> None:
        c = self._sanitize(color)
        self.variable.set(c)
        if self.on_change:
            try:
                self.on_change(c)
            except Exception:
                pass
        self._close_popup()

    def _close_popup(self):
        if self._popup is not None:
            try:
                self._popup.destroy()
            except Exception:
                pass
            self._popup = None

    # ---------- Popup palette --------------------------------------------

    def _open_popup(self):
        if self._popup is not None:
            self._close_popup()
            return
        try:
            x = self.winfo_rootx()
            y = self.winfo_rooty() + self.winfo_height() + 4
        except Exception:
            x, y = 100, 100

        # tk.Toplevel pur pour eviter le flash CTk
        popup = tk.Toplevel(self)
        popup.withdraw()
        popup.wm_overrideredirect(True)
        popup.configure(bg="#FFFFFF", highlightthickness=1,
                          highlightbackground=COLORS["border_strong"])
        self._popup = popup

        outer = tk.Frame(popup, bg="#FFFFFF", padx=10, pady=10)
        outer.pack()

        title = tk.Label(
            outer, text="Choisir une couleur",
            bg="#FFFFFF", fg=COLORS["text"],
            font=("Segoe UI", 11, "bold"),
        )
        title.pack(anchor="w", pady=(0, 8))

        grid = tk.Frame(outer, bg="#FFFFFF")
        grid.pack()
        cell = 24
        for r, row in enumerate(PRESET_PALETTE):
            for c, hex_color in enumerate(row):
                sw = tk.Frame(
                    grid, bg=hex_color, width=cell, height=cell,
                    highlightthickness=1,
                    highlightbackground="#CBD5E1",
                    cursor="hand2",
                )
                sw.grid(row=r, column=c, padx=2, pady=2)
                sw.pack_propagate(False)
                sw.bind("<Button-1>",
                          lambda _e, col=hex_color: self._set_color(col))
                # Hover visuel
                sw.bind("<Enter>",
                          lambda _e, w=sw: w.configure(highlightbackground="#0F172A"))
                sw.bind("<Leave>",
                          lambda _e, w=sw: w.configure(highlightbackground="#CBD5E1"))

        # Bouton "Plus de couleurs..." -> selecteur systeme
        more_btn = tk.Button(
            outer, text="Plus de couleurs (palette systeme)...",
            command=self._open_system_chooser,
            bg=COLORS["primary"], fg="white",
            font=("Segoe UI", 10, "bold"),
            relief="flat", bd=0, padx=12, pady=6,
            activebackground=COLORS["primary_hover"],
            activeforeground="white",
            cursor="hand2",
        )
        more_btn.pack(fill="x", pady=(10, 4))

        # Bouton "Annuler"
        cancel_btn = tk.Button(
            outer, text="Annuler",
            command=self._close_popup,
            bg="#FFFFFF", fg=COLORS["text_muted"],
            font=("Segoe UI", 10),
            relief="flat", bd=0, padx=12, pady=4,
            cursor="hand2",
        )
        cancel_btn.pack(fill="x")

        popup.update_idletasks()
        popup.wm_geometry(f"+{x}+{y}")
        popup.deiconify()
        # Fermeture quand on clique ailleurs
        popup.bind("<FocusOut>", lambda _e: self._close_popup())
        popup.focus_set()

    def _open_system_chooser(self):
        """Delegue au tk.colorchooser systeme (palette complete + spectre)."""
        try:
            initial = self._sanitize(self.variable.get())
            result = colorchooser.askcolor(
                initialcolor=initial,
                title="Choisir une couleur",
                parent=self._popup or self,
            )
            if result and result[1]:
                self._set_color(result[1])
        except Exception:
            pass
        finally:
            self._close_popup()
