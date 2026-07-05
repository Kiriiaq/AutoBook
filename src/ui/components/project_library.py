"""ProjectLibraryPanel : carte montrant la liste des projets multi-sources.

Permet a l'utilisateur de :
- Voir tous les projets configures
- Charger un projet (ses settings remontent dans l'IHM)
- Ajouter, dupliquer, supprimer un projet
- Lancer la generation de tous les projets prets
"""

from __future__ import annotations

from tkinter import messagebox
from typing import Callable, List, Optional

import customtkinter as ctk

from src.core.project import BookProject, ProjectLibrary

# Tokens de design inline (autonome - duplique depuis main_window.COLORS)
COLORS = {
    "primary": "#3B82F6",
    "primary_hover": "#2563EB",
    "primary_subtle": "#EFF6FF",
    "success": "#10B981",
    "warning": "#F59E0B",
    "danger": "#EF4444",
    "danger_subtle": "#FEF2F2",
    "bg_card": "#FFFFFF",
    "bg_hover": "#F8FAFC",
    "bg_selected": "#EFF6FF",
    "border": "#E2E8F0",
    "text": "#1E293B",
    "text_muted": "#64748B",
}

FONTS = {
    "h2": ("Segoe UI", 20, "bold"),
    "h3": ("Segoe UI", 16, "bold"),
    "label": ("Segoe UI", 13, "bold"),
    "label_sm": ("Segoe UI", 12, "bold"),
    "body": ("Segoe UI", 14, "normal"),
    "body_sm": ("Segoe UI", 13, "normal"),
    "caption": ("Segoe UI", 12, "normal"),
}

SPACING = {"xxs": 2, "xs": 4, "sm": 8, "md": 12, "base": 16, "lg": 20, "xl": 24}
RADIUS = {"sm": 4, "base": 8, "lg": 12, "xl": 16}


_STATUS_COLORS = {
    "pending": COLORS["text_muted"],
    "running": COLORS["warning"],
    "done": COLORS["success"],
    "error": COLORS["danger"],
}

_STATUS_LABELS = {
    "pending": "A faire",
    "running": "En cours...",
    "done": "Genere",
    "error": "Echec",
}


class ProjectRow(ctk.CTkFrame):
    """Une ligne de projet dans la liste."""

    def __init__(
        self,
        parent,
        project: BookProject,
        is_current: bool,
        on_select: Callable[[str], None],
        on_duplicate: Callable[[str], None],
        on_delete: Callable[[str], None],
        on_rename: Callable[[str, str], None],
        compact: bool = False,
    ):
        bg = COLORS["bg_selected"] if is_current else COLORS["bg_card"]
        border = COLORS["primary"] if is_current else COLORS["border"]
        super().__init__(
            parent,
            fg_color=bg,
            border_color=border,
            border_width=2 if is_current else 1,
            corner_radius=RADIUS["base"],
            height=70,
        )
        self.project = project
        self.on_select = on_select
        self.on_duplicate = on_duplicate
        self.on_delete = on_delete
        self.on_rename = on_rename
        # ANO-05/CORR-07 (qualification visuelle 2026-07-03) : en sidebar
        # etroite, les 3 boutons texte (70 px chacun) debordaient de la
        # rangee — « Dupliquer » tronque, « Supprimer » invisible. En mode
        # compact, boutons icones (26 px) toujours visibles.
        self.compact = compact
        self._build()

    def _build(self) -> None:
        # Indicateur statut a gauche
        status = self.project.last_status or "pending"
        status_color = _STATUS_COLORS.get(status, COLORS["text_muted"])
        bar = ctk.CTkFrame(self, fg_color=status_color, width=4, corner_radius=0)
        bar.pack(side="left", fill="y")

        # Bloc texte (nom + sous-titre + statut)
        content = ctk.CTkFrame(self, fg_color="transparent")
        content.pack(side="left", fill="both", expand=True,
                      padx=SPACING["md"], pady=SPACING["sm"])

        # Nom + statut sur la meme ligne
        top = ctk.CTkFrame(content, fg_color="transparent")
        top.pack(fill="x")

        self.name_lbl = ctk.CTkLabel(
            top, text=self.project.name,
            font=FONTS["label"], text_color=COLORS["text"],
            anchor="w", cursor="hand2",
        )
        self.name_lbl.pack(side="left")

        ctk.CTkLabel(
            top,
            text=_STATUS_LABELS.get(status, status),
            font=FONTS["caption"],
            text_color=status_color,
        ).pack(side="right")

        # Sous-titre (source -> sortie)
        ctk.CTkLabel(
            content,
            text=self.project.display_subtitle(),
            font=FONTS["caption"],
            text_color=COLORS["text_muted"],
            anchor="w",
        ).pack(fill="x")

        # Indicateur "pret a generer"
        ready = self.project.is_ready()
        ready_text = "Pret a generer" if ready else "Configuration incomplete"
        ready_color = COLORS["success"] if ready else COLORS["warning"]
        ctk.CTkLabel(
            content, text=ready_text,
            font=FONTS["caption"], text_color=ready_color, anchor="w",
        ).pack(fill="x")

        # Boutons d'action a droite. CORR-07 : en compact (sidebar), icones
        # 26 px pour tenir dans la largeur ; en large, libelles complets.
        actions = ctk.CTkFrame(self, fg_color="transparent")
        actions.pack(side="right", padx=SPACING["sm"], pady=SPACING["xs"])

        if self.compact:
            specs = [
                ("✎", "Renommer", COLORS["text_muted"], COLORS["bg_hover"],
                 self._prompt_rename),
                ("⧉", "Dupliquer", COLORS["text_muted"], COLORS["bg_hover"],
                 lambda: self.on_duplicate(self.project.id)),
                ("×", "Supprimer", COLORS["danger"], COLORS["danger_subtle"],
                 lambda: self.on_delete(self.project.id)),
            ]
            for glyph, _label, color, hover, cmd in specs:
                ctk.CTkButton(
                    actions, text=glyph,
                    font=("Segoe UI", 13, "bold"), width=26, height=24,
                    fg_color="transparent", text_color=color,
                    hover_color=hover, command=cmd,
                ).pack(side="left", padx=1)
        else:
            ctk.CTkButton(
                actions, text="Renommer",
                font=FONTS["caption"], width=70, height=24,
                fg_color="transparent", text_color=COLORS["text_muted"],
                hover_color=COLORS["bg_hover"],
                command=self._prompt_rename,
            ).pack(side="left", padx=2)

            ctk.CTkButton(
                actions, text="Dupliquer",
                font=FONTS["caption"], width=70, height=24,
                fg_color="transparent", text_color=COLORS["text_muted"],
                hover_color=COLORS["bg_hover"],
                command=lambda: self.on_duplicate(self.project.id),
            ).pack(side="left", padx=2)

            ctk.CTkButton(
                actions, text="Supprimer",
                font=FONTS["caption"], width=70, height=24,
                fg_color="transparent", text_color=COLORS["danger"],
                hover_color=COLORS["danger_subtle"],
                command=lambda: self.on_delete(self.project.id),
            ).pack(side="left", padx=2)

        # Clic sur la ligne -> selection
        for w in (self, content, self.name_lbl, top):
            w.bind("<Button-1>",
                    lambda e: self.on_select(self.project.id))

    def _prompt_rename(self) -> None:
        """Mini-popup pour renommer."""
        popup = ctk.CTkToplevel(self)
        popup.title("Renommer le projet")
        popup.geometry("400x140")
        popup.transient(self.winfo_toplevel())

        ctk.CTkLabel(popup, text="Nouveau nom :",
                     font=FONTS["label"]).pack(pady=(SPACING["base"], SPACING["xs"]))

        entry = ctk.CTkEntry(popup, font=FONTS["body"], width=300)
        entry.insert(0, self.project.name)
        entry.pack(pady=SPACING["xs"])
        entry.focus_set()
        entry.select_range(0, "end")

        def confirm():
            new_name = entry.get().strip()
            if new_name:
                self.on_rename(self.project.id, new_name)
            popup.destroy()

        btn_row = ctk.CTkFrame(popup, fg_color="transparent")
        btn_row.pack(pady=SPACING["sm"])
        ctk.CTkButton(btn_row, text="Annuler",
                      fg_color="transparent",
                      text_color=COLORS["text_muted"],
                      hover_color=COLORS["bg_hover"],
                      command=popup.destroy).pack(side="left", padx=4)
        ctk.CTkButton(btn_row, text="Renommer",
                      fg_color=COLORS["primary"],
                      hover_color=COLORS["primary_hover"],
                      command=confirm).pack(side="left", padx=4)
        entry.bind("<Return>", lambda _: confirm())
        entry.bind("<Escape>", lambda _: popup.destroy())


class ProjectLibraryPanel(ctk.CTkFrame):
    """Panneau complet : liste des projets + actions globales.

    Deux layouts :
    - compact_layout=False (defaut) : header large avec 4 boutons en ligne
      (utilise quand le panneau prend toute la largeur).
    - compact_layout=True : titre puis 4 boutons empiles verticalement
      (utilise dans la sidebar etroite de la refonte 2026.2).
    """

    def __init__(
        self,
        parent,
        library: ProjectLibrary,
        on_load: Optional[Callable[[BookProject], None]] = None,
        on_save_current: Optional[Callable[[], BookProject]] = None,
        on_new: Optional[Callable[[], BookProject]] = None,
        on_generate_all: Optional[Callable[[List[BookProject]], None]] = None,
        compact_layout: bool = False,
    ):
        super().__init__(
            parent,
            fg_color=COLORS["bg_card"],
            corner_radius=RADIUS["lg"] if not compact_layout else 0,
            border_color=COLORS["border"],
            border_width=1 if not compact_layout else 0,
        )
        self.library = library
        self.on_load = on_load
        self.on_save_current = on_save_current
        self.on_new = on_new
        self.on_generate_all = on_generate_all
        self._compact = compact_layout
        self._rows: List[ProjectRow] = []
        self._build()
        self.refresh()

    def _build(self) -> None:
        if self._compact:
            self._build_compact()
        else:
            self._build_wide()

    def _build_wide(self) -> None:
        # Header
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=SPACING["base"], pady=(SPACING["base"], SPACING["sm"]))

        title_block = ctk.CTkFrame(header, fg_color="transparent")
        title_block.pack(side="left")

        ctk.CTkLabel(
            title_block, text="Bibliotheque de projets",
            font=FONTS["h2"], text_color=COLORS["text"],
            anchor="w",
        ).pack(anchor="w")

        self.subtitle_lbl = ctk.CTkLabel(
            title_block, text="",
            font=FONTS["caption"], text_color=COLORS["text_muted"],
            anchor="w",
        )
        self.subtitle_lbl.pack(anchor="w")

        # Boutons globaux a droite
        actions = ctk.CTkFrame(header, fg_color="transparent")
        actions.pack(side="right")

        ctk.CTkButton(
            actions, text="+ Nouveau projet",
            font=FONTS["label_sm"], height=32,
            fg_color=COLORS["primary"], hover_color=COLORS["primary_hover"],
            text_color="white",
            command=self._handle_new,
        ).pack(side="left", padx=SPACING["xs"])

        ctk.CTkButton(
            actions, text="Sauver projet courant",
            font=FONTS["label_sm"], height=32,
            fg_color="transparent", text_color=COLORS["primary"],
            hover_color=COLORS["primary_subtle"],
            border_width=1, border_color=COLORS["primary"],
            command=self._handle_save_current,
        ).pack(side="left", padx=SPACING["xs"])

        ctk.CTkButton(
            actions, text="Generer tous",
            font=FONTS["label_sm"], height=32,
            fg_color=COLORS["success"], hover_color="#059669",
            text_color="white",
            command=self._handle_generate_all,
        ).pack(side="left", padx=SPACING["xs"])

        ctk.CTkButton(
            actions, text="Vider la bibliotheque",
            font=FONTS["label_sm"], height=32,
            fg_color="transparent", text_color=COLORS["danger"],
            hover_color=COLORS["danger_subtle"],
            border_width=1, border_color=COLORS["danger"],
            command=self._handle_clear_all,
        ).pack(side="left", padx=SPACING["xs"])

        # Liste scrollable
        self.scroll = ctk.CTkScrollableFrame(
            self, fg_color="transparent", height=240,
        )
        self.scroll.pack(fill="both", expand=True,
                          padx=SPACING["base"], pady=(0, SPACING["base"]))

    def _build_compact(self) -> None:
        """Layout vertical optimise pour sidebar ~280px de large."""
        # Compteur
        self.subtitle_lbl = ctk.CTkLabel(
            self, text="",
            font=FONTS["caption"], text_color=COLORS["text_muted"],
            anchor="w",
        )
        self.subtitle_lbl.pack(fill="x",
                                padx=SPACING["sm"],
                                pady=(SPACING["xs"], SPACING["sm"]))

        # 4 boutons globaux en pile verticale
        btn_kwargs = dict(height=30, corner_radius=RADIUS["base"],
                          font=FONTS["label_sm"])

        ctk.CTkButton(
            self, text="+ Nouveau projet",
            fg_color=COLORS["primary"], hover_color=COLORS["primary_hover"],
            text_color="white", command=self._handle_new,
            **btn_kwargs,
        ).pack(fill="x", padx=SPACING["sm"], pady=SPACING["xxs"])

        ctk.CTkButton(
            self, text="Sauver le projet",
            fg_color="transparent", text_color=COLORS["primary"],
            hover_color=COLORS["primary_subtle"],
            border_width=1, border_color=COLORS["primary"],
            command=self._handle_save_current, **btn_kwargs,
        ).pack(fill="x", padx=SPACING["sm"], pady=SPACING["xxs"])

        ctk.CTkButton(
            self, text="▶ Generer tous",
            fg_color=COLORS["success"], hover_color="#059669",
            text_color="white", command=self._handle_generate_all,
            **btn_kwargs,
        ).pack(fill="x", padx=SPACING["sm"], pady=SPACING["xxs"])

        ctk.CTkButton(
            self, text="Vider la bibliotheque",
            fg_color="transparent", text_color=COLORS["danger"],
            hover_color=COLORS["danger_subtle"],
            border_width=1, border_color=COLORS["danger"],
            command=self._handle_clear_all, **btn_kwargs,
        ).pack(fill="x", padx=SPACING["sm"], pady=(SPACING["xxs"], SPACING["sm"]))

        # Separateur visuel
        ctk.CTkFrame(self, height=1, fg_color=COLORS["border"]).pack(
            fill="x", padx=SPACING["sm"], pady=(0, SPACING["xs"]),
        )

        # Liste scrollable (utilise tout l'espace restant)
        self.scroll = ctk.CTkScrollableFrame(
            self, fg_color="transparent",
        )
        self.scroll.pack(fill="both", expand=True,
                          padx=SPACING["xxs"],
                          pady=(0, SPACING["xs"]))

    # ----- Refresh ------------------------------------------------------

    def refresh(self) -> None:
        for row in self._rows:
            try:
                row.destroy()
            except Exception:
                pass
        self._rows = []

        n = len(self.library)
        ready = len(self.library.ready_projects())
        self.subtitle_lbl.configure(
            text=f"{n} projet{'s' if n > 1 else ''} - {ready} pret{'s' if ready > 1 else ''} a generer"
        )

        if n == 0:
            empty = ctk.CTkFrame(self.scroll, fg_color="transparent")
            empty.pack(fill="x", pady=SPACING["md"])
            # wraplength evite le tronquage dans la sidebar compacte (240 px)
            ctk.CTkLabel(
                empty,
                text="Aucun projet.\nCliquez sur + ci-dessus pour creer le premier.",
                font=FONTS["body_sm"],
                text_color=COLORS["text_muted"],
                justify="center",
                wraplength=200,
            ).pack(pady=SPACING["md"])
            self._rows.append(empty)
            return

        for project in self.library:
            row = ProjectRow(
                self.scroll,
                project=project,
                is_current=(project.id == self.library.current_id),
                on_select=self._handle_select,
                on_duplicate=self._handle_duplicate,
                on_delete=self._handle_delete,
                on_rename=self._handle_rename,
                compact=self._compact,
            )
            row.pack(fill="x", pady=4)
            self._rows.append(row)

    # ----- Actions ------------------------------------------------------

    def _handle_select(self, project_id: str) -> None:
        project = self.library.get(project_id)
        if project is None:
            return
        self.library.set_current(project_id)
        self.library.save()
        if self.on_load:
            self.on_load(project)
        self.refresh()

    def _handle_new(self) -> None:
        if self.on_new is None:
            return
        project = self.on_new()
        if project is not None:
            self.library.add(project)
            self.library.set_current(project.id)
            self.library.save()
            self.refresh()

    def _handle_save_current(self) -> None:
        if self.on_save_current is None:
            return
        project = self.on_save_current()
        if project is None:
            return
        # Si le projet existe deja (meme id), update, sinon add
        existing = self.library.get(project.id)
        if existing is not None:
            self.library.update(project)
        else:
            self.library.add(project)
        self.library.set_current(project.id)
        self.library.save()
        self.refresh()

    def _handle_duplicate(self, project_id: str) -> None:
        copy = self.library.duplicate(project_id)
        if copy:
            self.library.save()
            self.refresh()

    def _handle_delete(self, project_id: str) -> None:
        project = self.library.get(project_id)
        if project is None:
            return
        confirm = messagebox.askyesno(
            "Supprimer le projet",
            f"Supprimer le projet '{project.name}' ?\n\n"
            "Cette action est definitive. Le PDF deja genere "
            "ne sera pas supprime.",
            icon="warning",
        )
        if not confirm:
            return
        if self.library.remove(project_id):
            self.library.save()
            self.refresh()

    def _handle_clear_all(self) -> None:
        n = len(self.library)
        if n == 0:
            messagebox.showinfo(
                "Bibliotheque vide",
                "La bibliotheque ne contient deja aucun projet.",
            )
            return
        confirm = messagebox.askyesno(
            "Vider la bibliotheque",
            f"Supprimer tous les projets ({n}) ?\n\n"
            "Cette action est definitive. Les PDF deja generes "
            "ne seront pas supprimes.",
            icon="warning",
        )
        if not confirm:
            return
        for project in list(self.library):
            self.library.remove(project.id)
        self.library.save()
        self.refresh()

    def _handle_rename(self, project_id: str, new_name: str) -> None:
        project = self.library.get(project_id)
        if project is None:
            return
        project.name = new_name
        project.touch()
        self.library.update(project)
        self.library.save()
        self.refresh()

    def _handle_generate_all(self) -> None:
        if self.on_generate_all is None:
            return
        ready = self.library.ready_projects()
        self.on_generate_all(ready)
