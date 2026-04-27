"""PreviewPane : panneau d'apercu PDF temps reel.

- Apercu PDF rendu via PyMuPDF (fitz) si dispo, sinon schema SVG-like
- Debounce 300 ms a chaque changement de variable
- 3 onglets : Couverture / Page interieure / Separateur
- Navigation page par page
- Estimateur statique en bas (pages, taille, cout impression)
"""

from __future__ import annotations

import logging
import tempfile
import threading
from pathlib import Path
from typing import Callable, Optional

import customtkinter as ctk

from src.ui.components.design_system import (
    COLORS, FONTS, RADIUS, SPACING, DIMENSIONS, TRANSITIONS,
)
from src.ui.components.icons import IconLoader

logger = logging.getLogger(__name__)

try:
    import fitz  # PyMuPDF
    HAS_FITZ = True
except ImportError:
    HAS_FITZ = False

try:
    from PIL import Image, ImageTk
    HAS_PIL = True
except ImportError:
    HAS_PIL = False


class PreviewPane(ctk.CTkFrame):
    TABS = ["Couverture", "Page interieure", "Separateur"]

    def __init__(
        self,
        parent,
        render_callback: Optional[Callable[[Path], Optional[Path]]] = None,
        estimator_callback: Optional[Callable[[], dict]] = None,
        width: int = DIMENSIONS["preview_pane_width"],
    ):
        super().__init__(
            parent, fg_color=COLORS["bg_card"],
            corner_radius=RADIUS["lg"],
            border_color=COLORS["border"], border_width=1,
            width=width,
        )
        self.render_callback = render_callback
        self.estimator_callback = estimator_callback
        self._debounce_job = None
        self._render_thread: Optional[threading.Thread] = None
        self._current_pdf: Optional[Path] = None
        self._current_page_idx = 0
        self._current_tab = 0
        self._photo_ref = None
        self._build()

    def _build(self) -> None:
        # Header : icone + titre + statut
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=SPACING["base"],
                     pady=(SPACING["base"], SPACING["sm"]))

        eye = IconLoader.get("eye", size=20, color=COLORS["primary"])
        if eye is not None:
            ctk.CTkLabel(header, image=eye, text="").pack(
                side="left", padx=(0, SPACING["sm"]))
        else:
            ctk.CTkLabel(header, text=IconLoader.fallback_text("eye"),
                          font=FONTS["h3"]).pack(side="left",
                                                  padx=(0, SPACING["sm"]))

        ctk.CTkLabel(
            header, text="Apercu temps reel",
            font=FONTS["h3"], text_color=COLORS["text"],
        ).pack(side="left")

        self.status_lbl = ctk.CTkLabel(
            header, text="A jour", font=FONTS["caption"],
            text_color=COLORS["success"],
        )
        self.status_lbl.pack(side="right")

        # Onglets
        self.tabs_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.tabs_frame.pack(fill="x", padx=SPACING["base"])
        self._tab_buttons = []
        for i, tab in enumerate(self.TABS):
            btn = ctk.CTkButton(
                self.tabs_frame, text=tab, font=FONTS["label_sm"],
                fg_color=COLORS["primary_subtle"] if i == 0 else "transparent",
                text_color=COLORS["primary"] if i == 0 else COLORS["text_muted"],
                hover_color=COLORS["bg_hover"],
                corner_radius=RADIUS["base"], height=28,
                command=lambda idx=i: self._select_tab(idx),
            )
            btn.pack(side="left", padx=(0, SPACING["xs"]))
            self._tab_buttons.append(btn)

        # Zone d'apercu
        self.canvas_frame = ctk.CTkFrame(
            self, fg_color=COLORS["bg_app"],
            corner_radius=RADIUS["base"],
        )
        self.canvas_frame.pack(fill="both", expand=True,
                                padx=SPACING["base"], pady=SPACING["sm"])
        self.canvas = ctk.CTkCanvas(
            self.canvas_frame, bg=COLORS["bg_app"],
            highlightthickness=0,
        )
        self.canvas.pack(fill="both", expand=True,
                          padx=SPACING["sm"], pady=SPACING["sm"])

        # Navigation
        nav = ctk.CTkFrame(self, fg_color="transparent")
        nav.pack(fill="x", padx=SPACING["base"], pady=(0, SPACING["sm"]))
        ctk.CTkButton(
            nav, text="‹", width=32, height=28, font=FONTS["h3"],
            fg_color=COLORS["bg_hover"], text_color=COLORS["text"],
            hover_color=COLORS["border"], command=self._prev_page,
        ).pack(side="left")
        self.page_lbl = ctk.CTkLabel(
            nav, text="", font=FONTS["caption"],
            text_color=COLORS["text_muted"],
        )
        self.page_lbl.pack(side="left", expand=True)
        ctk.CTkButton(
            nav, text="›", width=32, height=28, font=FONTS["h3"],
            fg_color=COLORS["bg_hover"], text_color=COLORS["text"],
            hover_color=COLORS["border"], command=self._next_page,
        ).pack(side="right")

        # Estimateur
        self.estimator_frame = ctk.CTkFrame(
            self, fg_color=COLORS["bg_hover"],
            corner_radius=RADIUS["base"],
        )
        self.estimator_frame.pack(fill="x", padx=SPACING["base"],
                                    pady=(0, SPACING["base"]))
        self.estimator_lbl = ctk.CTkLabel(
            self.estimator_frame,
            text="Configurez votre album pour voir une estimation.",
            font=FONTS["caption"], text_color=COLORS["text_muted"],
            justify="left", anchor="w",
        )
        self.estimator_lbl.pack(fill="x", padx=SPACING["sm"], pady=SPACING["sm"])

        self.after(50, self._render_schematic)

    # ----- API publique --------------------------------------------------

    def schedule_refresh(self) -> None:
        if self._debounce_job:
            try:
                self.after_cancel(self._debounce_job)
            except Exception:
                pass
        self._debounce_job = self.after(
            TRANSITIONS["preview_debounce"], self._refresh_now)

    def set_render_callback(self, cb: Callable[[Path], Optional[Path]]) -> None:
        self.render_callback = cb

    def set_estimator_callback(self, cb: Callable[[], dict]) -> None:
        self.estimator_callback = cb

    def update_estimator(self) -> None:
        if self.estimator_callback is None:
            return
        try:
            data = self.estimator_callback() or {}
            pages = data.get("pages", "?")
            size_mb = data.get("size_mb", "?")
            cost = data.get("cost_eur", None)
            text = f"Album estime : {pages} pages • ~{size_mb} Mo"
            if cost:
                text += f" • impression ~{cost:.2f} €"
            self.estimator_lbl.configure(text=text)
        except Exception:
            pass

    # ----- Rendu ---------------------------------------------------------

    def _refresh_now(self) -> None:
        self._set_status("Mise a jour...", COLORS["warning"])
        self.update_estimator()

        if self.render_callback is None or not HAS_FITZ:
            self._render_schematic()
            self._set_status("Mode schematique", COLORS["text_muted"])
            return

        if self._render_thread and self._render_thread.is_alive():
            return

        def _job():
            try:
                tmp_dir = Path(tempfile.gettempdir()) / "autobook_preview"
                tmp_dir.mkdir(exist_ok=True)
                target = tmp_dir / "preview.pdf"
                pdf_path = self.render_callback(target)
                if pdf_path and pdf_path.exists():
                    self._current_pdf = pdf_path
                    self.after(0, self._show_pdf_page)
                else:
                    self.after(0, self._render_schematic)
            except Exception as exc:
                logger.warning("Preview render failed: %s", exc)
                self.after(0, self._render_schematic)
            finally:
                self.after(0, lambda: self._set_status("A jour",
                                                         COLORS["success"]))

        self._render_thread = threading.Thread(target=_job, daemon=True)
        self._render_thread.start()

    def _show_pdf_page(self) -> None:
        if not self._current_pdf or not HAS_FITZ or not HAS_PIL:
            self._render_schematic()
            return
        try:
            doc = fitz.open(self._current_pdf)
            n = doc.page_count
            self._current_page_idx = min(self._current_page_idx, n - 1)
            page = doc[self._current_page_idx]
            self.update_idletasks()
            cw = max(self.canvas.winfo_width(), 100)
            ch = max(self.canvas.winfo_height(), 100)
            zoom = min(cw / page.rect.width, ch / page.rect.height) * 0.95
            mat = fitz.Matrix(zoom, zoom)
            pix = page.get_pixmap(matrix=mat, alpha=False)
            mode = "RGB" if pix.alpha == 0 else "RGBA"
            img = Image.frombytes(mode, [pix.width, pix.height], pix.samples)
            self._photo_ref = ImageTk.PhotoImage(img)
            self.canvas.delete("all")
            self.canvas.create_image(cw // 2, ch // 2, anchor="center",
                                       image=self._photo_ref)
            self.page_lbl.configure(text=f"Page {self._current_page_idx + 1} / {n}")
            doc.close()
        except Exception as exc:
            logger.warning("Failed PDF page: %s", exc)
            self._render_schematic()

    def _render_schematic(self) -> None:
        self.canvas.delete("all")
        self.update_idletasks()
        w = max(self.canvas.winfo_width(), 200)
        h = max(self.canvas.winfo_height(), 280)
        page_w, page_h = w * 0.85, h * 0.85
        x0, y0 = (w - page_w) / 2, (h - page_h) / 2
        self.canvas.create_rectangle(
            x0, y0, x0 + page_w, y0 + page_h,
            fill=COLORS["bg_card"], outline=COLORS["border_strong"], width=1,
        )
        margin = min(page_w, page_h) * 0.06

        if self._current_tab == 0:  # Couverture
            self.canvas.create_rectangle(
                x0 + margin, y0 + margin,
                x0 + page_w - margin, y0 + page_h * 0.55,
                fill=COLORS["primary_subtle"],
                outline=COLORS["primary"], width=1,
            )
            self.canvas.create_text(
                x0 + page_w / 2, y0 + page_h * 0.7,
                text="TITRE DU VOYAGE",
                font=("Segoe UI", int(page_h * 0.04), "bold"),
                fill=COLORS["text"],
            )
        elif self._current_tab == 1:  # Page interieure
            cell_w = (page_w - margin * 3) / 2
            cell_h = (page_h - margin * 4) / 2
            for r in range(2):
                for c in range(2):
                    px = x0 + margin + c * (cell_w + margin)
                    py = y0 + margin + r * (cell_h + margin) + 18
                    self.canvas.create_rectangle(
                        px, py, px + cell_w, py + cell_h,
                        fill=COLORS["primary_subtle"],
                        outline=COLORS["primary"], width=1,
                    )
        else:  # Separateur
            self.canvas.create_text(
                x0 + page_w / 2, y0 + page_h / 2 - 14,
                text="•", font=("Segoe UI", int(page_h * 0.12)),
                fill=COLORS["primary"],
            )
            self.canvas.create_text(
                x0 + page_w / 2, y0 + page_h / 2 + 14,
                text="ETAPE 02",
                font=("Segoe UI", int(page_h * 0.05), "bold"),
                fill=COLORS["text"],
            )

        self.page_lbl.configure(text=f"{self.TABS[self._current_tab]}")

    # ----- Navigation ----------------------------------------------------

    def _select_tab(self, idx: int) -> None:
        self._current_tab = idx
        self._current_page_idx = 0
        for i, btn in enumerate(self._tab_buttons):
            if i == idx:
                btn.configure(fg_color=COLORS["primary_subtle"],
                              text_color=COLORS["primary"])
            else:
                btn.configure(fg_color="transparent",
                              text_color=COLORS["text_muted"])
        if self._current_pdf:
            self._show_pdf_page()
        else:
            self._render_schematic()

    def _prev_page(self) -> None:
        if self._current_page_idx > 0:
            self._current_page_idx -= 1
            self._show_pdf_page() if self._current_pdf else self._render_schematic()

    def _next_page(self) -> None:
        self._current_page_idx += 1
        self._show_pdf_page() if self._current_pdf else self._render_schematic()

    def _set_status(self, text: str, color: str) -> None:
        try:
            self.status_lbl.configure(text=text, text_color=color)
        except Exception:
            pass
