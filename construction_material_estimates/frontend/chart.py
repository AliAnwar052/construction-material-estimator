"""Cost charts drawn on a Tk canvas (no extra libraries): by category or by item."""
import math
import tkinter as tk
from tkinter import ttk

from backend.utils import money
from frontend.widgets import stat_card

PALETTE = ["#f26b0f", "#1d4ed8", "#0ea5a4", "#f5b301", "#7c3aed", "#e11d48", "#64748b", "#16a34a"]


class Donut:
    def __init__(self, canvas, theme, data, label="Total"):
        self.canvas, self.theme, self.label, self.job, self.step = canvas, theme, label, None, 0
        self.items = sorted(((k, v) for k, v in data.items() if v > 0), key=lambda kv: -kv[1])
        self.total = sum(v for _, v in self.items)

    def start(self, _event=None):
        if self.job:
            self.canvas.after_cancel(self.job)
        self.step = 0
        self.animate()

    def animate(self):
        if not self.canvas.winfo_exists():
            return
        self.step += 1
        self.render(1 - (1 - self.step / 25) ** 3)
        if self.step < 25:
            self.job = self.canvas.after(20, self.animate)

    def render(self, progress):
        c, t = self.canvas, self.theme
        c.delete("all")
        w, h = c.winfo_width(), c.winfo_height()
        if not self.total:
            c.create_text(w / 2, h / 2, text="No data yet", fill=t.muted, font=("Segoe UI", 12))
            return
        r = max(40, min(h / 2 - 20, w * 0.3))
        cx, cy, thick = r + 30, h / 2, r * 0.36
        box = (cx - r + thick / 2, cy - r + thick / 2, cx + r - thick / 2, cy + r - thick / 2)
        angle, left = 90, 360 * progress
        for i, (name, value) in enumerate(self.items):
            extent = 360 * value / self.total
            used = min(extent, left, 359.9)
            if used > 0.2:
                c.create_arc(box, start=angle, extent=-used, style="arc", width=thick, outline=PALETTE[i % len(PALETTE)])
            angle, left = angle - extent, left - used
        c.create_text(cx, cy - 10, text=money(self.total * progress), fill=t.text, font=("Segoe UI", 14, "bold"))
        c.create_text(cx, cy + 14, text=self.label, fill=t.muted, font=("Segoe UI", 10))
        x = cx + r + 40
        for i, (name, value) in enumerate(self.items[:10]):
            y = max(30, cy - 14 * min(len(self.items), 10)) + i * 28
            c.create_rectangle(x, y, x + 14, y + 14, fill=PALETTE[i % len(PALETTE)], outline="")
            c.create_text(x + 24, y + 7, anchor="w", fill=t.text, font=("Segoe UI", 10),
                          text=f"{name[:22]}   {value / self.total * 100:.1f}%")


def nice_max(value: float) -> float:
    step = 10 ** (len(str(int(value))) - 1) / 2
    return math.ceil(value / step) * step


def short_money(value: float) -> str:
    return f"{value / 1000:,.0f}k" if value >= 1000 else f"{value:,.0f}"


class ChartPage(ttk.Frame):
    MODES = (("By category", "category"), ("By item", "item"), ("Donut", "donut"))

    def __init__(self, parent, app):
        super().__init__(parent, padding=(20, 14))
        self.ctx, self.theme, self.job = app.ctx, app.themes.theme, None
        head = ttk.Frame(self)
        head.pack(fill="x")
        titles = ttk.Frame(head)
        titles.pack(side="left")
        ttk.Label(titles, text="Cost Analysis", style="Title.TLabel").pack(anchor="w")
        ttk.Label(titles, text=self.ctx.project.name if self.ctx.project else "No project open",
                  style="Muted.TLabel").pack(anchor="w")
        toggle = ttk.Frame(head)
        toggle.pack(side="right")
        self.mode, self.buttons = tk.StringVar(value="category"), {}
        for text, value in self.MODES:
            self.buttons[value] = ttk.Button(toggle, text=text, command=lambda v=value: self.pick(v))
            self.buttons[value].pack(side="left", padx=2)
        self.stats = ttk.Frame(self)
        self.stats.pack(fill="x", pady=12)
        card = ttk.Frame(self, style="Card.TFrame", padding=14)
        card.pack(fill="both", expand=True)
        self.canvas = tk.Canvas(card, bg=self.theme.surface, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", lambda _e: self.draw())
        self.pick("category")

    def data(self) -> dict:
        project = self.ctx.project
        if not project:
            return {}
        return self.ctx.reports.item_costs(project) if self.mode.get() == "item" else self.ctx.reports.category_costs(project)

    def pick(self, value):
        self.mode.set(value)
        for key, button in self.buttons.items():
            button.configure(style="Primary.TButton" if key == value else "TButton")
        for child in self.stats.winfo_children():
            child.destroy()
        data = self.data()
        if data and sum(data.values()):
            total = sum(data.values())
            name, top = max(data.items(), key=lambda kv: kv[1])
            cards = [("Total cost", money(total)), (f"Largest: {name[:22]}", f"{top / total * 100:.0f}%"),
                     ("Items in project", len(self.ctx.project.lines))]
            for i, (label, shown) in enumerate(cards):
                stat_card(self.stats, label, shown, PALETTE[i]).grid(row=0, column=i, sticky="nsew", padx=6)
                self.stats.columnconfigure(i, weight=1, uniform="stat")
        self.animate()

    def animate(self, step=0):
        if step == 0 and self.job:
            self.after_cancel(self.job)
        self.draw(1 - (1 - step / 20) ** 3)
        if step < 20:
            self.job = self.after(20, self.animate, step + 1)

    def draw(self, p=1.0):
        c, t = self.canvas, self.theme
        c.delete("all")
        w, h = c.winfo_width(), c.winfo_height()
        data = self.data()
        if not data or sum(data.values()) == 0:
            c.create_oval(w / 2 - 34, h / 2 - 64, w / 2 + 34, h / 2 + 4, outline=t.border, width=4)
            c.create_text(w / 2, h / 2 + 34, fill=t.muted, font=("Segoe UI", 12),
                          text="No data yet. Open a project and add some items." if not self.ctx.project
                          else "This project has no items yet.")
            return
        if self.mode.get() == "donut":
            Donut(c, t, data, "Project cost").render(p)
            return
        items = sorted(data.items(), key=lambda kv: -kv[1])
        total, top = sum(data.values()), nice_max(max(data.values()))
        left, right, y0, axis = 190, 210, 14, 34
        span = max(60, w - left - right)
        slot = min(56, (h - y0 - axis) / len(items))
        bar_h = slot * 0.56
        bottom = y0 + slot * len(items)
        for k in range(5):
            x = left + span * k / 4
            c.create_line(x, y0 - 4, x, bottom, fill=t.border, dash=(3, 4))
            c.create_text(x, bottom + 14, text=short_money(top * k / 4), fill=t.muted, font=("Segoe UI", 9))
        for i, (name, value) in enumerate(items):
            y, color = y0 + i * slot + (slot - bar_h) / 2, PALETTE[i % len(PALETTE)]
            x2 = left + span * value / top * p
            c.create_text(left - 14, y + bar_h / 2, text=name[:24], anchor="e", fill=t.text, font=("Segoe UI", 10))
            radius = bar_h / 2
            if x2 - left > 2 * radius:
                c.create_rectangle(left, y, x2 - radius, y + bar_h, fill=color, outline="")
                c.create_oval(x2 - 2 * radius, y, x2, y + bar_h, fill=color, outline="")
            else:
                c.create_rectangle(left, y, max(left + 2, x2), y + bar_h, fill=color, outline="")
            label = c.create_text(x2 + 10, y + bar_h / 2, anchor="w", fill=t.text, text=money(value * p),
                                  font=("Segoe UI", 10, "bold"))
            c.create_text(c.bbox(label)[2] + 8, y + bar_h / 2, anchor="w", fill=t.muted, font=("Segoe UI", 9),
                          text=f"{value / total * 100:.1f}%")
