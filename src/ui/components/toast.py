"""Toast : notifications ephemeres en bas a droite de la fenetre."""

from __future__ import annotations

from typing import Callable, Optional

import customtkinter as ctk

from src.ui.components.design_system import COLORS, FONTS, RADIUS, SPACING


_LEVELS = {
    "success": (COLORS["success"], COLORS["success_subtle"]),
    "warning": (COLORS["warning"], COLORS["warning_subtle"]),
    "danger":  (COLORS["danger"],  COLORS["danger_subtle"]),
    "info":    (COLORS["info"],    COLORS["info_subtle"]),
}


class Toast(ctk.CTkFrame):
    def __init__(
        self,
        parent,
        message: str,
        level: str = "info",
        action_label: Optional[str] = None,
        on_action: Optional[Callable[[], None]] = None,
        duration: int = 4000,
    ):
        accent, bg = _LEVELS.get(level, _LEVELS["info"])
        super().__init__(
            parent, fg_color=bg, border_color=accent, border_width=1,
            corner_radius=RADIUS["base"],
        )
        self._closed = False

        bar = ctk.CTkFrame(self, fg_color=accent, width=4, corner_radius=0)
        bar.pack(side="left", fill="y")

        ctk.CTkLabel(
            self, text=message, font=FONTS["body_sm"],
            text_color=COLORS["text"], anchor="w", justify="left",
            wraplength=360,
        ).pack(side="left", padx=SPACING["md"], pady=SPACING["sm"])

        if action_label and on_action:
            ctk.CTkButton(
                self, text=action_label, font=FONTS["label_sm"],
                fg_color="transparent", text_color=accent,
                hover_color=COLORS["bg_hover"], width=80,
                command=lambda: (on_action(), self.dismiss()),
            ).pack(side="left", padx=(0, SPACING["sm"]))

        ctk.CTkButton(
            self, text="×", font=FONTS["h2"],
            fg_color="transparent", text_color=COLORS["text_muted"],
            hover_color=COLORS["bg_hover"], width=24,
            command=self.dismiss,
        ).pack(side="right", padx=SPACING["xs"])

        if duration > 0:
            self.after(duration, self.dismiss)

    def dismiss(self) -> None:
        if self._closed:
            return
        self._closed = True
        try:
            self.destroy()
        except Exception:
            pass


class ToastManager:
    """Pile de toasts en bas a droite.

    Refonte : le conteneur ne prend AUCUNE place tant qu'aucun toast n'est
    affiche. Avant, un CTkFrame transparent "place()" en se laissait parfois
    une trace de cadre gris a l'ecran ; ici on cree le conteneur a la volee
    a chaque show() et on le detruit quand il est vide.
    """

    def __init__(self, root):
        self.root = root
        self.container: ctk.CTkFrame | None = None

    def _ensure_container(self) -> None:
        if self.container is None:
            self.container = ctk.CTkFrame(self.root, fg_color="transparent")
            self.container.place(relx=1.0, rely=1.0,
                                  x=-SPACING["lg"], y=-SPACING["lg"],
                                  anchor="se")

    def _maybe_destroy_container(self) -> None:
        if (self.container is not None
                and not self.container.winfo_children()):
            try:
                self.container.place_forget()
                self.container.destroy()
            except Exception:
                pass
            self.container = None

    def show(self, message: str, level: str = "info", **kwargs) -> Toast:
        self._ensure_container()
        toast = Toast(self.container, message, level=level, **kwargs)
        toast.pack(pady=(SPACING["xs"], 0), anchor="e")
        # Apres destruction du toast, on nettoie le conteneur si vide
        original_dismiss = toast.dismiss

        def _wrapped_dismiss(*a, **kw):
            original_dismiss(*a, **kw)
            # Differe le check : le widget se detruit dans tk apres le tick.
            try:
                self.root.after(50, self._maybe_destroy_container)
            except Exception:
                pass
        toast.dismiss = _wrapped_dismiss  # type: ignore
        return toast

    def success(self, message: str, **kwargs) -> Toast:
        return self.show(message, "success", **kwargs)

    def warning(self, message: str, **kwargs) -> Toast:
        return self.show(message, "warning", **kwargs)

    def danger(self, message: str, **kwargs) -> Toast:
        return self.show(message, "danger", **kwargs)

    def info(self, message: str, **kwargs) -> Toast:
        return self.show(message, "info", **kwargs)
