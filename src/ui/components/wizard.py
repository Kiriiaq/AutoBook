"""WizardWindow : assistant 5 etapes au premier lancement."""

from __future__ import annotations

from pathlib import Path
from tkinter import filedialog
from typing import Callable, Optional

import customtkinter as ctk

from src.ui.components.choice_presets import PAGE_FORMAT_CHOICES, TEMPLATE_CHOICES
from src.ui.components.design_system import COLORS, DIMENSIONS, FONTS, RADIUS, SPACING
from src.ui.components.option_card import OptionCardGroup


class WizardWindow(ctk.CTkToplevel):
    STEPS = ["Bienvenue", "Type d'album", "Format papier", "Sortie", "Recap"]

    def __init__(
        self, parent,
        on_finish: Optional[Callable[[dict], None]] = None,
        on_cancel: Optional[Callable[[], None]] = None,
    ):
        super().__init__(parent)
        self.title("Assistant de creation d'album")
        self.geometry(f"{DIMENSIONS['wizard_width']}x{DIMENSIONS['wizard_height']}")
        self.minsize(640, 520)
        self.configure(fg_color=COLORS["bg_app"])
        # Icone d'application sur la barre de titre + taskbar
        try:
            import sys as _sys
            from pathlib import Path as _Path
            if getattr(_sys, "frozen", False):
                base = _Path(_sys._MEIPASS)
            else:
                base = _Path(__file__).parent.parent.parent.parent
            icon_path = base / "assets" / "icons" / "icon.ico"
            if icon_path.exists():
                try:
                    self.iconbitmap(str(icon_path))
                except Exception:
                    pass
                self.after(150, lambda p=str(icon_path): self.iconbitmap(p))
        except Exception:
            pass
        self.on_finish = on_finish
        self.on_cancel = on_cancel

        self.wizard_data = {
            "source_dir": "", "template": "Voyage",
            "format": "A4", "output_path": "",
        }
        self.current_step = 0
        self._build_skeleton()
        self._render_step()
        self.transient(parent)
        self.after(100, self.lift)
        self.after(100, self.focus_force)

    def _build_skeleton(self) -> None:
        # Header
        self.header = ctk.CTkFrame(self, fg_color=COLORS["bg_card"],
                                     corner_radius=0, height=72)
        self.header.pack(fill="x")
        self.header.pack_propagate(False)
        ctk.CTkLabel(
            self.header, text="AutoBook",
            font=FONTS["h2"], text_color=COLORS["primary"],
        ).pack(side="left", padx=SPACING["xl"])
        self.step_lbl = ctk.CTkLabel(
            self.header, text="", font=FONTS["body_sm"],
            text_color=COLORS["text_muted"],
        )
        self.step_lbl.pack(side="right", padx=SPACING["xl"])

        self.progress = ctk.CTkProgressBar(
            self, progress_color=COLORS["primary"],
            fg_color=COLORS["border"], height=4,
        )
        self.progress.pack(fill="x")
        self.progress.set(0)

        self.body = ctk.CTkFrame(self, fg_color="transparent")
        self.body.pack(fill="both", expand=True,
                        padx=SPACING["xl"], pady=SPACING["lg"])

        # Footer
        footer = ctk.CTkFrame(self, fg_color=COLORS["bg_card"],
                              corner_radius=0, height=72)
        footer.pack(fill="x", side="bottom")
        footer.pack_propagate(False)

        self.btn_back = ctk.CTkButton(
            footer, text="Retour", font=FONTS["button"],
            height=DIMENSIONS["button_height"],
            fg_color="transparent", text_color=COLORS["text_muted"],
            hover_color=COLORS["bg_hover"], command=self._prev_step,
        )
        self.btn_back.pack(side="left", padx=SPACING["xl"], pady=SPACING["base"])

        self.btn_next = ctk.CTkButton(
            footer, text="Suivant", font=FONTS["button"],
            height=DIMENSIONS["button_height"],
            fg_color=COLORS["primary"], hover_color=COLORS["primary_hover"],
            text_color="white", command=self._next_step,
        )
        self.btn_next.pack(side="right", padx=SPACING["xl"], pady=SPACING["base"])

        ctk.CTkButton(
            footer, text="Annuler", font=FONTS["body_sm"],
            height=DIMENSIONS["button_height"],
            fg_color="transparent", text_color=COLORS["text_subtle"],
            hover_color=COLORS["bg_hover"], command=self._cancel,
        ).pack(side="right", padx=SPACING["sm"], pady=SPACING["base"])

    def _render_step(self) -> None:
        for w in self.body.winfo_children():
            w.destroy()
        self.progress.set((self.current_step) / (len(self.STEPS) - 1))
        self.step_lbl.configure(
            text=f"Etape {self.current_step + 1} / {len(self.STEPS)} — "
                 f"{self.STEPS[self.current_step]}"
        )
        self.btn_back.configure(state="disabled" if self.current_step == 0
                                  else "normal")
        if self.current_step == len(self.STEPS) - 1:
            # B-24 audit : le bouton applique les choix dans l'IHM mais ne
            # lance PAS la generation — le libelle ne doit pas le promettre.
            self.btn_next.configure(text="Appliquer ces choix",
                                      fg_color=COLORS["success"],
                                      hover_color=COLORS["success_hover"])
        else:
            self.btn_next.configure(text="Suivant",
                                      fg_color=COLORS["primary"],
                                      hover_color=COLORS["primary_hover"])
        renderer = [
            self._render_welcome, self._render_template,
            self._render_format, self._render_output, self._render_summary,
        ][self.current_step]
        renderer()

    def _next_step(self) -> None:
        if not self._validate():
            return
        if self.current_step == len(self.STEPS) - 1:
            self._finish()
            return
        self.current_step += 1
        self._render_step()

    def _prev_step(self) -> None:
        if self.current_step > 0:
            self.current_step -= 1
            self._render_step()

    def _cancel(self) -> None:
        if self.on_cancel:
            self.on_cancel()
        self.destroy()

    def _finish(self) -> None:
        if self.on_finish:
            self.on_finish(dict(self.wizard_data))
        self.destroy()

    def _validate(self) -> bool:
        if self.current_step == 0 and not self.wizard_data.get("source_dir"):
            self._error("Selectionnez un dossier source pour continuer.")
            return False
        if self.current_step == 3 and not self.wizard_data.get("output_path"):
            self._error("Indiquez un chemin pour le fichier PDF.")
            return False
        return True

    def _error(self, msg: str) -> None:
        try:
            err = ctk.CTkLabel(self.body, text=msg, font=FONTS["body_sm"],
                                text_color=COLORS["danger"])
            err.pack(pady=SPACING["sm"])
            self.after(3500, err.destroy)
        except Exception:
            pass

    # ----- Etapes --------------------------------------------------------

    def _render_welcome(self) -> None:
        ctk.CTkLabel(
            self.body, text="Bienvenue dans AutoBook",
            font=FONTS["display"], text_color=COLORS["text"],
        ).pack(pady=(SPACING["xl"], SPACING["sm"]))
        ctk.CTkLabel(
            self.body,
            text="Creons votre album photo en quelques etapes.\n"
                 "Commencez par selectionner le dossier de vos photos.",
            font=FONTS["body_lg"], text_color=COLORS["text_muted"],
            justify="center",
        ).pack(pady=(0, SPACING["xl"]))

        picker = ctk.CTkFrame(self.body, fg_color=COLORS["bg_card"],
                                corner_radius=RADIUS["lg"],
                                border_color=COLORS["border"], border_width=1)
        picker.pack(fill="x", padx=SPACING["2xl"])

        ctk.CTkLabel(picker,
                      text="Dossier source (Polarsteps ou trip.json) :",
                      font=FONTS["label"], text_color=COLORS["text"],
                      anchor="w").pack(fill="x", padx=SPACING["base"],
                                         pady=(SPACING["base"], SPACING["xs"]))

        row = ctk.CTkFrame(picker, fg_color="transparent")
        row.pack(fill="x", padx=SPACING["base"], pady=(0, SPACING["base"]))

        self.source_entry = ctk.CTkEntry(
            row, placeholder_text="Cliquez sur Parcourir...",
            font=FONTS["body"], height=DIMENSIONS["input_height"],
        )
        self.source_entry.pack(side="left", fill="x", expand=True,
                                 padx=(0, SPACING["sm"]))
        if self.wizard_data["source_dir"]:
            self.source_entry.insert(0, self.wizard_data["source_dir"])

        ctk.CTkButton(
            row, text="Parcourir", font=FONTS["button"],
            height=DIMENSIONS["input_height"],
            fg_color=COLORS["primary"], hover_color=COLORS["primary_hover"],
            command=self._pick_source,
        ).pack(side="right")

    def _pick_source(self) -> None:
        path = filedialog.askdirectory(title="Dossier des photos")
        if path:
            self.wizard_data["source_dir"] = path
            self.source_entry.delete(0, "end")
            self.source_entry.insert(0, path)

    def _render_template(self) -> None:
        ctk.CTkLabel(self.body, text="Quel type d'album ?",
                      font=FONTS["h1"], text_color=COLORS["text"]
                      ).pack(pady=(SPACING["sm"], SPACING["xs"]))
        ctk.CTkLabel(
            self.body,
            text="Choisissez le style proche de votre projet. "
                 "Vous pourrez tout modifier ensuite.",
            font=FONTS["body"], text_color=COLORS["text_muted"],
        ).pack(pady=(0, SPACING["base"]))

        grp = OptionCardGroup(
            self.body, TEMPLATE_CHOICES,
            selected_value=self.wizard_data["template"],
            on_change=lambda v: self.wizard_data.update(template=v),
            columns=2, card_height=200,
        )
        grp.pack(fill="both", expand=True)

    def _render_format(self) -> None:
        ctk.CTkLabel(self.body, text="Quel format papier ?",
                      font=FONTS["h1"], text_color=COLORS["text"]
                      ).pack(pady=(SPACING["sm"], SPACING["xs"]))
        ctk.CTkLabel(
            self.body, text="Le format determine la taille finale du livre.",
            font=FONTS["body"], text_color=COLORS["text_muted"],
        ).pack(pady=(0, SPACING["base"]))

        grp = OptionCardGroup(
            self.body, PAGE_FORMAT_CHOICES,
            selected_value=self.wizard_data["format"],
            on_change=lambda v: self.wizard_data.update(format=v),
            columns=2, card_height=180,
        )
        grp.pack(fill="both", expand=True)

    def _render_output(self) -> None:
        ctk.CTkLabel(self.body, text="Ou enregistrer votre album ?",
                      font=FONTS["h1"], text_color=COLORS["text"]
                      ).pack(pady=(SPACING["sm"], SPACING["xs"]))
        ctk.CTkLabel(
            self.body, text="Choisissez le nom et l'emplacement du PDF.",
            font=FONTS["body"], text_color=COLORS["text_muted"],
        ).pack(pady=(0, SPACING["lg"]))

        picker = ctk.CTkFrame(self.body, fg_color=COLORS["bg_card"],
                                corner_radius=RADIUS["lg"],
                                border_color=COLORS["border"], border_width=1)
        picker.pack(fill="x", padx=SPACING["2xl"])

        ctk.CTkLabel(picker, text="Fichier de sortie :",
                      font=FONTS["label"], text_color=COLORS["text"],
                      anchor="w").pack(fill="x", padx=SPACING["base"],
                                         pady=(SPACING["base"], SPACING["xs"]))

        row = ctk.CTkFrame(picker, fg_color="transparent")
        row.pack(fill="x", padx=SPACING["base"], pady=(0, SPACING["base"]))

        if not self.wizard_data["output_path"] and self.wizard_data.get("source_dir"):
            self.wizard_data["output_path"] = str(
                Path(self.wizard_data["source_dir"]) / "album.pdf"
            )

        self.output_entry = ctk.CTkEntry(
            row, placeholder_text="...album.pdf", font=FONTS["body"],
            height=DIMENSIONS["input_height"],
        )
        self.output_entry.pack(side="left", fill="x", expand=True,
                                 padx=(0, SPACING["sm"]))
        if self.wizard_data["output_path"]:
            self.output_entry.insert(0, self.wizard_data["output_path"])
        self.output_entry.bind(
            "<KeyRelease>",
            lambda e: self.wizard_data.update(output_path=self.output_entry.get()),
        )

        ctk.CTkButton(
            row, text="Parcourir", font=FONTS["button"],
            height=DIMENSIONS["input_height"],
            fg_color=COLORS["primary"], hover_color=COLORS["primary_hover"],
            command=self._pick_output,
        ).pack(side="right")

    def _pick_output(self) -> None:
        path = filedialog.asksaveasfilename(
            title="Enregistrer l'album", defaultextension=".pdf",
            filetypes=[("PDF", "*.pdf")],
        )
        if path:
            self.wizard_data["output_path"] = path
            self.output_entry.delete(0, "end")
            self.output_entry.insert(0, path)

    def _render_summary(self) -> None:
        ctk.CTkLabel(self.body, text="Pret a creer votre album",
                      font=FONTS["h1"], text_color=COLORS["text"]
                      ).pack(pady=(SPACING["sm"], SPACING["base"]))

        card = ctk.CTkFrame(self.body, fg_color=COLORS["bg_card"],
                              corner_radius=RADIUS["lg"],
                              border_color=COLORS["border"], border_width=1)
        card.pack(fill="x", padx=SPACING["xl"])

        rows = [
            ("Source", self.wizard_data.get("source_dir") or "(non defini)"),
            ("Type d'album", self.wizard_data.get("template")),
            ("Format papier", self.wizard_data.get("format")),
            ("Sortie", self.wizard_data.get("output_path") or "(non defini)"),
        ]
        for k, v in rows:
            row = ctk.CTkFrame(card, fg_color="transparent")
            row.pack(fill="x", padx=SPACING["base"], pady=SPACING["sm"])
            ctk.CTkLabel(row, text=k, font=FONTS["label_sm"],
                          text_color=COLORS["text_muted"], width=120,
                          anchor="w").pack(side="left")
            ctk.CTkLabel(row, text=str(v), font=FONTS["body"],
                          text_color=COLORS["text"], anchor="w",
                          wraplength=480, justify="left").pack(
                              side="left", fill="x", expand=True)
