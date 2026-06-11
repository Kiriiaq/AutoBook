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
    # Labels courts : sur un preview pane de 380 px de large, on ne peut pas
    # afficher "Couverture / Page interieure / Separateur" sans tronquage.
    TABS = ["Couv.", "Page", "Separ."]

    def __init__(
        self,
        parent,
        render_callback: Optional[Callable[[Path], Optional[Path]]] = None,
        estimator_callback: Optional[Callable[[], dict]] = None,
        is_busy_callback: Optional[Callable[[], bool]] = None,
        config_callback: Optional[Callable[[], dict]] = None,
        width: int = DIMENSIONS["preview_pane_width"],
    ):
        super().__init__(
            parent, fg_color=COLORS["bg_card"],
            corner_radius=RADIUS["lg"],
            border_color=COLORS["border"], border_width=1,
            width=width,
        )
        # Refonte 2026.2 : empeche le widget de s'agrandir quand son contenu
        # interne demande plus de place. Sans cela, le preview pane montait
        # facilement a 700 px de large.
        self.pack_propagate(False)
        self.grid_propagate(False)
        self.render_callback = render_callback
        self.estimator_callback = estimator_callback
        # D-05 : callback optionnel pour savoir si l'app principale est en
        # cours de generation. Si True, on saute le render du preview pour
        # eviter la race condition sur le cache et le tempfile partage.
        self.is_busy_callback = is_busy_callback
        # Nouveau : callback qui retourne la config UI courante (format,
        # paysage, theme, photos/page...) pour que le rendu schematique
        # reflete VRAIMENT les choix utilisateur en temps reel.
        self.config_callback = config_callback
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

        # Zone d'apercu : fond blanc cassé pour matérialiser une "page" PDF
        # plutôt que la teinte grise qui donnait un aspect "zone vide".
        self.canvas_frame = ctk.CTkFrame(
            self, fg_color=COLORS["bg_card"],
            corner_radius=RADIUS["base"],
            border_color=COLORS["border"],
            border_width=1,
        )
        self.canvas_frame.pack(fill="both", expand=True,
                                padx=SPACING["base"], pady=SPACING["sm"])
        self.canvas = ctk.CTkCanvas(
            self.canvas_frame, bg=COLORS["bg_card"],
            highlightthickness=0,
        )
        self.canvas.pack(fill="both", expand=True,
                          padx=SPACING["sm"], pady=SPACING["sm"])
        # Redessine le schema quand le canvas change de taille (resize de la
        # fenetre, repli de la sidebar, etc). Sans ca le rectangle "page" reste
        # fige a sa premiere taille et l'apercu parait pixelise / petit.
        self._resize_redraw_job = None

        def _on_canvas_resize(_e=None):
            # On debounce a 60 ms pour ne pas redessiner a chaque pixel.
            if self._resize_redraw_job:
                try:
                    self.after_cancel(self._resize_redraw_job)
                except Exception:
                    pass
            self._resize_redraw_job = self.after(60, self._redraw_active_view)

        self.canvas.bind("<Configure>", _on_canvas_resize)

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

        # Estimateur supprime : le bloc gris (bg_hover, corner_radius) en bas
        # du preview pane etait visuellement polluant. Les infos pages/Mo/cout
        # ne sont pas critiques pour le rendu de l'apercu. On garde quand meme
        # les attributs en stubs pour que update_estimator() reste appelable
        # sans casser le code existant.
        self.estimator_frame = None
        self.estimator_lbl = None

        self.after(50, self._render_schematic)

    # ----- API publique --------------------------------------------------

    def _redraw_active_view(self) -> None:
        """Redessine l'apercu actuel (PDF si dispo, sinon schema).

        Utile sur Configure (resize) : evite que la page reste figee a sa
        taille initiale.
        """
        try:
            if self._current_pdf and HAS_FITZ and HAS_PIL:
                self._show_pdf_page()
            else:
                self._render_schematic()
        except Exception:
            pass

    def schedule_refresh(self) -> None:
        # Rafraichissement en 2 temps :
        #   1) immediat : redessine l'apercu schematique avec la nouvelle
        #      config (format, paysage, theme...). C'est rapide (canvas)
        #      et donne un feedback visuel a chaque mouvement de slider.
        #   2) debounce : declenche le rendu PDF en fond (plus couteux).
        try:
            self._render_schematic()
        except Exception:
            pass
        if self._debounce_job:
            try:
                self.after_cancel(self._debounce_job)
            except Exception:
                pass
        # Debounce reduit : on veut un PDF reactif (200 ms suffisent largement
        # apres le snapshot schematique qui sert d'apercu immediat).
        self._debounce_job = self.after(
            min(200, TRANSITIONS["preview_debounce"]),
            self._refresh_now,
        )

    def set_render_callback(self, cb: Callable[[Path], Optional[Path]]) -> None:
        self.render_callback = cb

    def set_estimator_callback(self, cb: Callable[[], dict]) -> None:
        self.estimator_callback = cb

    def update_estimator(self) -> None:
        # L'estimateur visuel a ete supprime. Cette methode reste appelable
        # mais ne met plus a jour de widget (no-op silencieux). On garde le
        # callback pour ne rien casser ailleurs si du code l'appelle encore.
        if self.estimator_callback is None or self.estimator_lbl is None:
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
        # D-05 : ne pas lancer le render preview si l'app principale est
        # en cours de generation (concurrence sur cache + tempfile partage).
        if self.is_busy_callback is not None:
            try:
                if self.is_busy_callback():
                    self._set_status("Suspendu (generation en cours)",
                                       COLORS["text_muted"])
                    return
            except Exception:
                pass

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

    # Dimensions reelles (cm) des formats supportes. On ne depend pas de
    # reportlab.lib.pagesizes pour ne pas l'importer dans le preview pane.
    _FORMAT_CM = {
        "A3": (29.7, 42.0), "A4": (21.0, 29.7), "A5": (14.8, 21.0),
        "Letter": (21.59, 27.94), "Legal": (21.59, 35.56),
        "10x15cm": (10.0, 15.0), "13x18cm": (13.0, 18.0),
        "15x21cm": (15.0, 21.0), "20x30cm": (20.0, 30.0),
        "20x20cm": (20.0, 20.0), "30x30cm": (30.0, 30.0),
        "21x10cm": (21.0, 10.0), "30x15cm": (30.0, 15.0),
    }

    def _get_live_config(self) -> dict:
        """Recupere la config UI courante via le callback, avec defaults surs."""
        cfg = {}
        if self.config_callback is not None:
            try:
                cfg = self.config_callback() or {}
            except Exception:
                cfg = {}
        cfg.setdefault("page_format", "A4")
        cfg.setdefault("landscape", False)
        cfg.setdefault("photos_per_page", 4)
        cfg.setdefault("page_margin_mm", 10)
        cfg.setdefault("photo_spacing_mm", 5)
        cfg.setdefault("text_alignment", "left")
        cfg.setdefault("title_pt", 24)
        cfg.setdefault("subtitle_pt", 16)
        cfg.setdefault("body_pt", 12)
        cfg.setdefault("caption_pt", 10)
        cfg.setdefault("theme_color", COLORS["primary"])
        cfg.setdefault("theme_subtle", COLORS["primary_subtle"])
        cfg.setdefault("theme_accent2", "#C9A961")
        cfg.setdefault("theme_text", COLORS["text"])
        cfg.setdefault("title", "TITRE DU VOYAGE")
        cfg.setdefault("step_label", "ETAPE 02")
        cfg.setdefault("photo_border_width", 0)
        cfg.setdefault("photo_border_color", "#000000")
        cfg.setdefault("photo_border_radius", 0)
        cfg.setdefault("photo_shadow", False)
        cfg.setdefault("watermark_text", "")
        cfg.setdefault("watermark_opacity", 0.3)
        cfg.setdefault("watermark_position", "center")
        cfg.setdefault("watermark_rotation", 0)
        cfg.setdefault("watermark_color", "#000000")
        cfg.setdefault("watermark_bold", False)
        cfg.setdefault("watermark_italic", True)
        cfg.setdefault("include_cover", True)
        cfg.setdefault("include_toc", False)
        cfg.setdefault("horizontal_alignment", "center")
        cfg.setdefault("vertical_alignment", "center")
        cfg.setdefault("edge_alignment", "none")
        cfg.setdefault("cover_h_align", "center")
        cfg.setdefault("cover_v_align", "center")
        cfg.setdefault("crop_marks", False)
        cfg.setdefault("bleed_marks", False)
        cfg.setdefault("print_margins", False)
        cfg.setdefault("book_mode", False)
        cfg.setdefault("page_number", 1)
        # Refonte 2026.8 : options enrichies
        cfg.setdefault("title_color", "#0F172A")
        cfg.setdefault("body_color", "#0F172A")
        cfg.setdefault("title_italic", False)
        cfg.setdefault("title_underline", False)
        cfg.setdefault("photo_opacity", 1.0)
        cfg.setdefault("photo_rotation", 0)
        cfg.setdefault("photo_filter", "none")
        cfg.setdefault("show_page_numbers", False)
        cfg.setdefault("header_text", "")
        cfg.setdefault("footer_text", "")
        cfg.setdefault("decorative_border", False)
        return cfg

    def _render_schematic(self) -> None:
        self.canvas.delete("all")
        self.update_idletasks()
        cw = max(self.canvas.winfo_width(), 200)
        ch = max(self.canvas.winfo_height(), 280)

        cfg = self._get_live_config()
        # Dimensions reelles du format choisi (cm), en respectant l'orientation
        w_cm, h_cm = self._FORMAT_CM.get(cfg["page_format"], (21.0, 29.7))
        if cfg["landscape"]:
            w_cm, h_cm = max(w_cm, h_cm), min(w_cm, h_cm)
        else:
            w_cm, h_cm = min(w_cm, h_cm), max(w_cm, h_cm)

        # On rentre la page dans le canvas en gardant la VRAIE proportion.
        pad = 18  # marge autour de la page dans le canvas
        avail_w = cw - 2 * pad
        avail_h = ch - 2 * pad
        scale = min(avail_w / w_cm, avail_h / h_cm)
        page_w = w_cm * scale
        page_h = h_cm * scale
        x0 = (cw - page_w) / 2
        y0 = (ch - page_h) / 2

        # Fond "table" autour de la page
        self.canvas.create_rectangle(
            0, 0, cw, ch, fill=COLORS["bg_app"], outline="",
        )
        # Page + ombre subtile
        self.canvas.create_rectangle(
            x0 + 3, y0 + 3, x0 + page_w + 3, y0 + page_h + 3,
            fill=COLORS["border"], outline="",
        )
        self.canvas.create_rectangle(
            x0, y0, x0 + page_w, y0 + page_h,
            fill=COLORS["bg_card"], outline=COLORS["border_strong"], width=1,
        )
        # Marges et espacement convertis CM → pixels via le scale courant.
        margin_px = max(2.0, (cfg["page_margin_mm"] / 10.0) * scale)
        gap_px    = max(0.0, (cfg["photo_spacing_mm"] / 10.0) * scale)
        accent = cfg["theme_color"]
        accent_subtle = cfg["theme_subtle"]
        accent2 = cfg["theme_accent2"]
        text_color = cfg["theme_text"]

        # Mode livre : marge interieure (cote reliure) plus large que l'exterieure.
        # Sur la couverture (page 1) la reliure est a gauche.
        # Sur les pages interieures, on choisit page impaire = recto = marge G > D.
        margin_left = margin_px
        margin_right = margin_px
        if cfg.get("book_mode"):
            extra = margin_px * 0.6
            if cfg.get("page_number", 1) % 2 == 1:
                margin_left += extra  # page impaire : reliure a gauche
            else:
                margin_right += extra

        # Mention discrete du format + marge/espacement (haut-gauche)
        info_bits = [
            cfg['page_format'],
            'paysage' if cfg['landscape'] else 'portrait',
            f"M {cfg['page_margin_mm']}mm",
            f"E {cfg['photo_spacing_mm']}mm",
        ]
        if cfg.get("book_mode"):
            info_bits.append("livre")
        if cfg.get("crop_marks"):
            info_bits.append("repères coupe")
        if cfg.get("bleed_marks"):
            info_bits.append("fond perdu")
        self.canvas.create_text(
            x0 + 6, y0 + 6,
            text=" · ".join(info_bits),
            anchor="nw", font=("Segoe UI", 8),
            fill=COLORS["text_subtle"],
        )

        # ─── Reperes de coupe et fond perdu (avant le contenu de page) ───
        if cfg.get("bleed_marks"):
            # Rectangle pointille rouge a 3 mm vers l'exterieur de la page
            bleed_px = max(4, (3 / 10.0) * scale)
            self.canvas.create_rectangle(
                x0 - bleed_px, y0 - bleed_px,
                x0 + page_w + bleed_px, y0 + page_h + bleed_px,
                outline="#EF4444", width=1, dash=(3, 3),
            )
        if cfg.get("crop_marks"):
            arm = 10
            for (cx_m, cy_m) in [
                (x0, y0), (x0 + page_w, y0),
                (x0, y0 + page_h), (x0 + page_w, y0 + page_h),
            ]:
                self.canvas.create_line(
                    cx_m, cy_m - arm, cx_m, cy_m + arm,
                    fill="#0F172A", width=1,
                )
                self.canvas.create_line(
                    cx_m - arm, cy_m, cx_m + arm, cy_m,
                    fill="#0F172A", width=1,
                )

        # ─── Print margins (zone de securite) ─────────────────────────
        if cfg.get("print_margins"):
            safe = margin_px * 0.5
            self.canvas.create_rectangle(
                x0 + safe, y0 + safe,
                x0 + page_w - safe, y0 + page_h - safe,
                outline="#10B981", width=1, dash=(2, 4),
            )

        # ─── Cadre decoratif autour de la page ────────────────────────
        if cfg.get("decorative_border"):
            deco = max(4, int(min(page_w, page_h) * 0.03))
            self.canvas.create_rectangle(
                x0 + deco, y0 + deco,
                x0 + page_w - deco, y0 + page_h - deco,
                outline=accent2, width=2,
            )
            # Double trait pour effet "elegant"
            self.canvas.create_rectangle(
                x0 + deco + 3, y0 + deco + 3,
                x0 + page_w - deco - 3, y0 + page_h - deco - 3,
                outline=accent2, width=1,
            )

        # ─── En-tete (texte tout en haut) ─────────────────────────────
        if cfg.get("header_text"):
            self.canvas.create_text(
                x0 + page_w / 2, y0 + 12,
                text=cfg["header_text"],
                font=("Segoe UI", 9, "italic"),
                fill=COLORS["text_muted"],
            )

        # ─── Pied de page (texte + numero de page) ────────────────────
        footer_text = cfg.get("footer_text", "")
        if cfg.get("show_page_numbers"):
            page_no = int(cfg.get("page_number", 1))
            footer_text = (f"{footer_text}   ·   {page_no}".strip(" ·")
                            if footer_text else f"{page_no}")
        if footer_text:
            self.canvas.create_text(
                x0 + page_w / 2, y0 + page_h - 12,
                text=footer_text,
                font=("Segoe UI", 9),
                fill=COLORS["text_muted"],
            )

        # ─── Onglet actif ─────────────────────────────────────────────
        if self._current_tab == 0:
            # Couverture : afficher placeholder si include_cover == False
            if not cfg.get("include_cover", True):
                self.canvas.create_text(
                    x0 + page_w / 2, y0 + page_h / 2,
                    text="(pas de page de couverture)",
                    font=("Segoe UI", 12, "italic"),
                    fill=COLORS["text_muted"],
                )
            else:
                self._draw_cover(
                    x0, y0, page_w, page_h, margin_px,
                    accent, accent_subtle,
                    cfg.get("title_color", text_color),
                    cfg["title"], cfg["title_pt"], cfg["subtitle_pt"],
                    cfg["text_alignment"],
                    italic=cfg.get("title_italic", False),
                    underline=cfg.get("title_underline", False),
                    # Cover utilise SES PROPRES reglages d'alignement
                    # (independants des photos interieures).
                    h_align=cfg.get("cover_h_align", "center"),
                    v_align=cfg.get("cover_v_align", "center"),
                )
        elif self._current_tab == 1:
            # Le filtre photo (none/bw/sepia/vintage) override la couleur
            # accent_subtle utilisee pour remplir les photos.
            photo_filter = cfg.get("photo_filter", "none")
            filter_fill = {
                "bw":      "#D4D4D8",  # gris monochrome
                "sepia":   "#E7C9A1",  # sepia chaud
                "vintage": "#C7A48A",  # rouille pale
            }.get(photo_filter, accent_subtle)
            self._draw_inner_page(
                x0, y0, page_w, page_h, margin_left, gap_px,
                accent, filter_fill, text_color,
                int(cfg["photos_per_page"]),
                cfg["body_pt"], cfg["caption_pt"],
                cfg["text_alignment"],
                border_w=cfg.get("photo_border_width", 0),
                border_color=cfg.get("photo_border_color", "#000000"),
                border_radius=cfg.get("photo_border_radius", 0),
                shadow=cfg.get("photo_shadow", False),
                margin_right=margin_right,
                h_align=cfg.get("horizontal_alignment", "center"),
                v_align=cfg.get("vertical_alignment", "center"),
                edge_align=cfg.get("edge_alignment", "none"),
            )
            # Si TOC inclus : bandeau en bas indiquant le repere
            if cfg.get("include_toc"):
                self.canvas.create_text(
                    x0 + page_w / 2, y0 + page_h - margin_px * 0.3,
                    text="↳ Table des matières au début du PDF",
                    font=("Segoe UI", 7, "italic"),
                    fill=accent,
                )
        else:
            self._draw_separator(
                x0, y0, page_w, page_h,
                accent, accent2, cfg["step_label"], cfg["title_pt"],
            )

        # ─── Filigrane (sur toutes les vues sauf separateur) ──────────
        if self._current_tab != 2:
            self._draw_watermark_on_canvas(x0, y0, page_w, page_h, cfg)

        self.page_lbl.configure(text=f"{self.TABS[self._current_tab]}")

    def _draw_watermark_on_canvas(self, x0, y0, page_w, page_h, cfg):
        """Dessine le filigrane sur la page schematique avec :
        position, couleur, gras, italique, opacite simulee.

        La rotation n'est pas appliquee visuellement (Tk Canvas ne tourne
        pas les Label), mais elle est indiquee en texte si != 0.
        """
        text = cfg.get("watermark_text", "")
        if not text:
            return
        opacity = max(0.05, min(1.0, float(cfg.get("watermark_opacity", 0.3))))
        # Blending RGB pour simuler l'alpha (Tk ne supporte pas l'alpha sur create_text)
        bg = (255, 255, 255)  # page bg_card
        user_hex = cfg.get("watermark_color", "#000000").lstrip("#")
        if len(user_hex) == 3:
            user_hex = "".join(ch * 2 for ch in user_hex)
        try:
            r0, g0, b0 = (int(user_hex[i:i+2], 16) for i in (0, 2, 4))
        except Exception:
            r0, g0, b0 = (0, 0, 0)
        r = int(bg[0] + (r0 - bg[0]) * opacity)
        g = int(bg[1] + (g0 - bg[1]) * opacity)
        b = int(bg[2] + (b0 - bg[2]) * opacity)
        color = f"#{r:02x}{g:02x}{b:02x}"

        # Style (gras + italique)
        weight = "bold" if cfg.get("watermark_bold") else "normal"
        slant = "italic" if cfg.get("watermark_italic", True) else "roman"

        # Position dans la page
        margin = max(8, int(page_w * 0.05))
        pos = cfg.get("watermark_position", "center")
        placements = {
            "haut-g":  (x0 + margin, y0 + margin, "nw"),
            "haut-d":  (x0 + page_w - margin, y0 + margin, "ne"),
            "centre":  (x0 + page_w / 2, y0 + page_h / 2, "center"),
            "center":  (x0 + page_w / 2, y0 + page_h / 2, "center"),
            "bas-g":   (x0 + margin, y0 + page_h - margin, "sw"),
            "bas-d":   (x0 + page_w - margin, y0 + page_h - margin, "se"),
        }
        tx, ty, anc = placements.get(pos, placements["centre"])

        # Taille de police adaptée à la page (capée pour rester subtile)
        size = max(8, min(int(page_h * 0.04), 18))

        # Si rotation != 0, ajoute un suffixe textuel
        rot = int(cfg.get("watermark_rotation", 0))
        display_text = text if rot == 0 else f"{text}  (rot {rot:+d}°)"

        self.canvas.create_text(
            tx, ty, text=display_text,
            font=("Segoe UI", size, weight, slant),
            fill=color, anchor=anc,
        )

    # ----- Sous-rendus par onglet ---------------------------------------

    @staticmethod
    def _anchor_for(align: str) -> str:
        return {"left": "w", "right": "e",
                  "center": "center", "justify": "w"}.get(align, "w")

    def _fit_font(self, text: str, base_size: int,
                    bold: bool, usable_w: float) -> int:
        """Retourne la plus grande taille de police telle que `text` tienne
        dans `usable_w`. base_size = taille demandee en pt UI (qu'on retro-projete
        sur le canvas en multipliant par un facteur pour rester lisible)."""
        # On part de base_size mais on convertit "pt voulu" → "pt canvas".
        # En pratique on cape entre 6 et base_size pour eviter les debordements.
        weight = "bold" if bold else "normal"
        for size in range(int(base_size), 5, -1):
            tmp = self.canvas.create_text(
                -9999, -9999, text=text,
                font=("Segoe UI", size, weight), anchor="center",
            )
            bbox = self.canvas.bbox(tmp)
            self.canvas.delete(tmp)
            if bbox is None or (bbox[2] - bbox[0]) <= usable_w:
                return size
        return 6

    def _draw_cover(self, x0, y0, page_w, page_h, margin,
                     accent, accent_subtle, text_color,
                     title, title_pt, subtitle_pt, align,
                     italic=False, underline=False,
                     h_align="center", v_align="center") -> None:
        # Zone photo de couverture — positionnee selon H/V alignment pour
        # qu'on voie l'effet sur la couverture aussi (pas que sur les pages).
        photo_w = (page_w - 2 * margin) * 0.85  # 85 % de la largeur utile
        photo_h = page_h * 0.45                  # 45 % de la hauteur
        # Position X selon h_align
        usable_w = page_w - 2 * margin
        if h_align == "left":
            px = x0 + margin
        elif h_align == "right":
            px = x0 + page_w - margin - photo_w
        else:
            px = x0 + margin + (usable_w - photo_w) / 2
        # Position Y selon v_align (dans la moitie haute de la page)
        zone_top = y0 + margin
        zone_h = page_h * 0.50
        if v_align == "top":
            py = zone_top
        elif v_align == "bottom":
            py = zone_top + zone_h - photo_h
        else:
            py = zone_top + (zone_h - photo_h) / 2
        self.canvas.create_rectangle(
            px, py, px + photo_w, py + photo_h,
            fill=accent_subtle, outline=accent, width=1,
        )
        usable_w = page_w - 2 * margin

        # Position horizontale selon l'alignement.
        if align == "left":
            tx, anc = x0 + margin, "w"
        elif align == "right":
            tx, anc = x0 + page_w - margin, "e"
        else:
            tx, anc = x0 + page_w / 2, "center"

        # Titre : taille adaptee + style (italique / souligne).
        title_size = self._fit_font(title, title_pt, True, usable_w)
        weight = "bold"
        slant = "italic" if italic else "roman"
        # tk supporte underline via 4-tuple font (Segoe UI, size, "bold underline")
        font_tuple = ("Segoe UI", title_size, weight, slant)
        title_id = self.canvas.create_text(
            tx, y0 + page_h * 0.70,
            text=title, font=font_tuple,
            fill=text_color, anchor=anc,
        )
        # Souligne : dessine un trait sous le titre
        if underline:
            bbox = self.canvas.bbox(title_id)
            if bbox:
                self.canvas.create_line(
                    bbox[0], bbox[3] + 1, bbox[2], bbox[3] + 1,
                    fill=text_color, width=max(1, title_size // 14),
                )

        # Sous-titre (factice)
        subtitle = "Sous-titre stylise"
        sub_size = self._fit_font(subtitle, subtitle_pt, False, usable_w)
        self.canvas.create_text(
            tx, y0 + page_h * 0.80,
            text=subtitle, font=("Segoe UI", sub_size, "italic"),
            fill=COLORS["text_muted"], anchor=anc,
        )

    def _draw_inner_page(self, x0, y0, page_w, page_h, margin, gap,
                          accent, accent_subtle, text_color,
                          photos_per_page, body_pt, caption_pt, align,
                          border_w=0, border_color="#000000",
                          border_radius=0, shadow=False,
                          margin_right=None,
                          h_align="center", v_align="center",
                          edge_align="none") -> None:
        """Dessine la page interieure avec :
        - margin (cote gauche) et margin_right (cote droit) eventuellement
          asymetriques pour le mode livre,
        - h_align / v_align utilises pour positionner les photos dans leur
          cellule (left/center/right + top/center/bottom),
        - photos aux proportions VARIEES pour montrer l'effet sur images mixtes.
        """
        if margin_right is None:
            margin_right = margin
        n = max(1, min(9, int(photos_per_page)))
        layouts = {
            1: (1, 1), 2: (1, 2), 3: (1, 3), 4: (2, 2),
            5: (2, 3), 6: (2, 3), 7: (3, 3), 8: (3, 3), 9: (3, 3),
        }
        rows, cols = layouts[n]
        header_h = max(14, body_pt * 1.6)
        photo_top = y0 + margin + header_h + gap
        usable_w = page_w - margin - margin_right - gap * (cols - 1)
        usable_h = page_h - margin - (photo_top - y0) - margin - gap * (rows - 1)
        cell_w = max(8, usable_w / cols)
        cell_h = max(8, usable_h / rows)

        sample = "Mon etape"
        text_w = page_w - margin - margin_right
        # Bandeau texte aligne selon le text_alignment principal
        if align == "left":
            tx, anc = x0 + margin, "w"
        elif align == "right":
            tx, anc = x0 + page_w - margin_right, "e"
        else:
            tx, anc = x0 + margin + text_w / 2, "center"
        body_size = self._fit_font(sample, body_pt, True, text_w)
        self.canvas.create_text(
            tx, y0 + margin + header_h / 2,
            text=sample, font=("Segoe UI", body_size, "bold"),
            fill=text_color, anchor=anc,
        )

        # Largeur de bordure clampee pour ne pas avaler la photo dans le preview.
        bw = max(0, min(int(border_w), 5))
        outline = border_color if bw > 0 else accent
        outline_w = bw if bw > 0 else 1
        # Rayon des coins arrondis (sera ramene a 0 si trop grand).
        radius = max(0, min(int(border_radius * 0.6), int(min(cell_w, cell_h) / 3)))

        # On donne aux photos des PROPORTIONS DIFFERENTES pour montrer l'effet
        # de l'alignement quand les images n'ont pas toutes la meme taille.
        # photo_ratios[i] = (w_ratio, h_ratio) entre 0.5 et 1.0 du cell.
        photo_ratios = [
            (1.00, 1.00),  # plein cell
            (0.70, 1.00),  # plus etroite (portrait)
            (1.00, 0.65),  # plus basse (paysage)
            (0.85, 0.85),  # carre legerement plus petit
            (0.55, 0.95),  # tres etroite (portrait haute)
            (0.95, 0.55),  # tres etiree (paysage)
            (0.80, 0.80),  # carre moyen
            (1.00, 0.85),  # large basse
            (0.65, 1.00),  # etroite haute
        ]

        drawn = 0
        for r in range(rows):
            for c in range(cols):
                if drawn >= n:
                    break
                px = x0 + margin + c * (cell_w + gap)
                py = photo_top + r * (cell_h + gap)
                # Recupere les proportions assignees a cette photo (cycle)
                rw, rh = photo_ratios[drawn % len(photo_ratios)]
                pw = cell_w * rw
                ph = cell_h * rh

                # ─── Edge alignment OVERRIDE ─────────────────────────────
                # "inner" : pousse les photos vers le centre de la planche
                #   - colonne 0 (gauche)  → photo callee a droite de la cellule
                #   - colonne cols-1 (droite) → photo callee a gauche
                #   - colonnes du milieu → photo centree
                #   - meme regle verticalement (rows)
                effective_h = h_align
                effective_v = v_align
                if edge_align == "inner" and cols > 1:
                    if c == 0:
                        effective_h = "right"
                    elif c == cols - 1:
                        effective_h = "left"
                    else:
                        effective_h = "center"
                if edge_align == "inner" and rows > 1:
                    if r == 0:
                        effective_v = "bottom"
                    elif r == rows - 1:
                        effective_v = "top"
                    else:
                        effective_v = "center"

                # Positionne la photo dans son cell selon H/V alignment.
                if effective_h == "left":
                    cx = px
                elif effective_h == "right":
                    cx = px + cell_w - pw
                else:
                    cx = px + (cell_w - pw) / 2
                if effective_v == "top":
                    cy = py
                elif effective_v == "bottom":
                    cy = py + cell_h - ph
                else:
                    cy = py + (cell_h - ph) / 2
                # Ombre legere (offset 2px) si l'option est cochee
                if shadow:
                    self._rounded_rect(
                        cx + 2, cy + 2, cx + pw + 2, cy + ph + 2,
                        radius, fill=COLORS["border"], outline="",
                    )
                # Photo (accent_subtle = teinte douce pour ne pas etre criard)
                self._rounded_rect(
                    cx, cy, cx + pw, cy + ph,
                    radius,
                    fill=accent_subtle, outline=outline, width=outline_w,
                )
                drawn += 1

        cap = "legende photo"
        cap_size = max(6, min(int(caption_pt), int(cell_h * 0.4)))
        self.canvas.create_text(
            tx, y0 + page_h - margin / 2,
            text=cap, font=("Segoe UI", cap_size),
            fill=COLORS["text_subtle"], anchor=anc,
        )

    def _rounded_rect(self, x1, y1, x2, y2, radius,
                        fill="", outline="", width=1):
        """Helper : rectangle avec coins arrondis (approxime par polygone)."""
        if radius <= 0:
            self.canvas.create_rectangle(
                x1, y1, x2, y2,
                fill=fill, outline=outline, width=width,
            )
            return
        r = radius
        # Polygone qui suit un rectangle arrondi (approx avec petits segments)
        pts = []
        # Angle haut-gauche
        for i in range(4):
            a = (180 + i * 30) * 3.14159 / 180
            import math
            pts.extend([x1 + r - r * math.cos(a),
                         y1 + r - r * math.sin(a)])
        # Angle haut-droit
        for i in range(4):
            import math
            a = (270 + i * 30) * 3.14159 / 180
            pts.extend([x2 - r - r * math.cos(a),
                         y1 + r - r * math.sin(a)])
        # Angle bas-droit
        for i in range(4):
            import math
            a = (0 + i * 30) * 3.14159 / 180
            pts.extend([x2 - r - r * math.cos(a),
                         y2 - r - r * math.sin(a)])
        # Angle bas-gauche
        for i in range(4):
            import math
            a = (90 + i * 30) * 3.14159 / 180
            pts.extend([x1 + r - r * math.cos(a),
                         y2 - r - r * math.sin(a)])
        self.canvas.create_polygon(
            *pts, smooth=True,
            fill=fill or "", outline=outline or "", width=width,
        )

    def _draw_separator(self, x0, y0, page_w, page_h,
                          accent, accent2, step_label, title_pt) -> None:
        self.canvas.create_text(
            x0 + page_w / 2, y0 + page_h / 2 - 14,
            text="•", font=("Segoe UI", int(page_h * 0.12)),
            fill=accent,
        )
        size = self._fit_font(step_label, title_pt, True,
                                page_w - 2 * 16)
        self.canvas.create_text(
            x0 + page_w / 2, y0 + page_h / 2 + 14,
            text=step_label, font=("Segoe UI", size, "bold"),
            fill=accent2,
        )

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
