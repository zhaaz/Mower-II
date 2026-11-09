"""Einheitliche, sichere Enter-Standards für Tk-Dialoge."""

from __future__ import annotations

import tkinter as tk
from collections.abc import Callable
from tkinter import ttk


def set_enter_default(
        window: tk.Misc,
        button: ttk.Button,
        *,
        enabled: Callable[[], bool] | None = None,
        focus_delay_ms: int = 150,
) -> None:
    """Fokussiert einen sicheren Standardbutton und löst ihn mit Enter aus."""

    def can_invoke() -> bool:
        return (enabled is None or enabled()) and str(button.cget("state")) == "normal"

    def on_return(_event: tk.Event) -> str | None:
        if can_invoke():
            button.invoke()
            return "break"
        return None

    window.bind("<Return>", on_return, add="+")
    window.after(focus_delay_ms, lambda: button.focus_force() if can_invoke() else None)
