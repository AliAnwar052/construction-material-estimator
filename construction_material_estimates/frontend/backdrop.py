import random
import tkinter as tk


def mix(a, b, t):
    pa, pb = [int(a[i:i + 2], 16) for i in (1, 3, 5)], [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{int(x + (y - x) * t):02x}" for x, y in zip(pa, pb))


class Backdrop(tk.Canvas):
    TOP, BOTTOM, ORANGE = "#0b1630", "#1f3a73", "#f26b0f"

    def __init__(self, parent, title="Construction Material Estimates", subtitle="Estimate. Compare. Build."):
        super().__init__(parent, highlightthickness=0, bg=self.TOP)
        self.title, self.subtitle = title, subtitle
        self.bubbles, self.windows, self.crane = [], [], 0.12
        self.bind("<Configure>", self.draw)
        self.after(60, self.tick)

    def draw(self, _event=None):
        self.delete("all")
        w, h = self.winfo_width(), self.winfo_height()
        rnd = random.Random(7)
        for y in range(0, h, 4):
            self.create_rectangle(0, y, w, y + 4, fill=mix(self.TOP, self.BOTTOM, y / max(h, 1)), outline="")
        self.bubbles = []
        for _ in range(14):
            r, x, y = rnd.randint(20, 70), rnd.randint(0, w), rnd.randint(0, h)
            item = self.create_oval(x - r, y - r, x + r, y + r, fill="#2c4c8f", outline="", stipple="gray25")
            self.bubbles.append((item, rnd.uniform(0.3, 1.0)))
        self.create_oval(w * 0.82 - 70, h * 0.22 - 70, w * 0.82 + 70, h * 0.22 + 70, fill=self.ORANGE, outline="", stipple="gray50")
        self.windows, x = [], 0
        while x < w:
            bw, bh = rnd.randint(50, 110), rnd.randint(int(h * 0.15), int(h * 0.42))
            self.create_rectangle(x, h - bh, x + bw, h, fill="#0a1226", outline="#14224a")
            for wx in range(x + 8, x + bw - 12, 16):
                for wy in range(h - bh + 10, h - 14, 20):
                    lit = rnd.random() < 0.3
                    self.windows.append(self.create_rectangle(wx, wy, wx + 7, wy + 10, outline="",
                                                              fill="#ffc14d" if lit else "#16244a"))
            x += bw + 4
        cx = w * self.crane
        self.create_line(cx, h, cx, h * 0.38, fill=self.ORANGE, width=5)
        self.create_line(cx - 30, h * 0.38, cx + 170, h * 0.38, fill=self.ORANGE, width=5)
        self.create_line(cx + 150, h * 0.38, cx + 150, h * 0.38 + 50, fill="#ffc14d", width=2)
        self.create_rectangle(cx + 138, h * 0.38 + 50, cx + 162, h * 0.38 + 66, fill="#ffc14d", outline="")
        self.create_text(36, 34, text=self.title, anchor="w", fill="white", font=("Segoe UI", 20, "bold"))
        self.create_text(36, 64, text=self.subtitle, anchor="w", fill="#ffa94d", font=("Segoe UI", 12))
        self.create_rectangle(36, 82, 116, 86, fill=self.ORANGE, outline="")

    def tick(self):
        if not self.winfo_exists():
            return
        for item, speed in self.bubbles:
            self.move(item, 0, -speed)
            if self.coords(item)[3] < 0:
                self.move(item, 0, self.winfo_height() + 160)
        if self.windows and random.random() < 0.35:
            item = random.choice(self.windows)
            self.itemconfigure(item, fill="#16244a" if self.itemcget(item, "fill") == "#ffc14d" else "#ffc14d")
        self.after(40, self.tick)
