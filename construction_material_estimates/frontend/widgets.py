import tkinter as tk
from tkinter import ttk

from frontend.backdrop import Backdrop


def hero(parent, title, subtitle):
    banner = Backdrop(parent, title, subtitle)
    banner.configure(height=150)
    banner.crane = 0.62
    banner.pack(fill="x", pady=(0, 14))
    return banner


def stat_card(parent, label, value, color):
    card = ttk.Frame(parent, style="Card.TFrame")
    tk.Frame(card, height=5, bg=color).pack(fill="x")
    body = ttk.Frame(card, style="Card.TFrame", padding=(18, 14))
    body.pack(fill="x")
    number = ttk.Label(body, text="0" if isinstance(value, int) else str(value), style="CardBig.TLabel", foreground=color)
    number.pack(anchor="w")
    ttk.Label(body, text=label, style="CardMuted.TLabel").pack(anchor="w")
    if isinstance(value, int) and value:
        def count(step=1):
            if number.winfo_exists():
                number.configure(text=str(round(value * step / 15)))
                if step < 15:
                    number.after(30, count, step + 1)
        count()
    return card
