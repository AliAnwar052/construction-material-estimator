import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

from backend.errors import ValidationError
from backend.utils import money, now_str
from frontend.backdrop import mix
from frontend.chart import PALETTE, Donut
from frontend.themes import FormDialog, field, guarded, make_tree


class TablePage(ttk.Frame):
    title, columns, actions = "", (), ()

    def __init__(self, parent, app):
        super().__init__(parent, padding=12)
        self.app, self.ctx, self.market = app, app.ctx, app.ctx.market
        ttk.Label(self, text=self.title, style="Title.TLabel").pack(anchor="w")
        frame, self.tree = make_tree(self, [(c, c, 150, "w") for c in self.columns], app.themes.theme)
        frame.pack(fill="both", expand=True, pady=8)
        line = ttk.Frame(self)
        line.pack(fill="x")
        for text, name in self.actions:
            ttk.Button(line, text=text, command=guarded(getattr(self, name))).pack(side="left", padx=3)
        self.refresh()

    def refresh(self):
        self.tree.delete(*self.tree.get_children())
        self.items = list(self.rows())
        for i, (values, _) in enumerate(self.items):
            self.tree.insert("", "end", iid=str(i), values=values)

    def selected(self):
        if not self.tree.selection():
            raise ValidationError("Select a row first.")
        return self.items[int(self.tree.selection()[0])][1]

    def form(self, title, fields, action):
        def submit(v):
            action(v)
            self.refresh()
        FormDialog(self, title, fields, submit, "OK")


class OrdersPage(TablePage):
    title = "Orders"
    columns = ("No", "Buyer", "Shop", "Material", "Qty", "Total", "Status")

    @property
    def actions(self):
        if self.ctx.user.is_seller:
            return (("Accept", "accept"), ("Reject", "reject"), ("Mark delivered", "deliver"), ("Refresh", "refresh"))
        return (("Order items of open project", "place"), ("Cancel order", "cancel"), ("Rate shop", "rate"), ("Refresh", "refresh"))

    def rows(self):
        for o in self.market.orders():
            yield (o["id"], o["buyer"], o["shop"], o["material"], o["quantity"], money(o["total"]), o["status"]), o

    def change(self, status):
        self.market.set_status(self.selected()["id"], status)
        self.refresh()

    def accept(self):
        self.change("Accepted")

    def reject(self):
        self.change("Rejected")

    def deliver(self):
        self.change("Delivered")

    def cancel(self):
        self.market.cancel(self.selected()["id"])
        self.refresh()

    def place(self):
        sent, skipped = self.market.place_order()
        self.refresh()
        if skipped:
            raise ValidationError(f"{sent} order(s) sent. {skipped} item(s) have no registered seller; call them.")

    def rate(self):
        shop = self.selected()["shop"]
        self.form(f"Rate {shop}", [field("r", "Rating 1-5", "5"), field("t", "Review")],
                  lambda v: self.market.review(shop, v["r"], v["t"]))


class ShopsPage(TablePage):
    title = "Shops"
    columns = ("Shop", "Phone", "Rating", "Verified", "Favourite")
    actions = (("Add / remove favourite", "favourite"),)

    def rows(self):
        shops = self.ctx.catalog.supplier_directory()
        for name in sorted(shops, key=lambda s: not self.market.is_favourite(s)):
            yield (name, shops[name]["phone"], self.market.rating(name),
                   "Yes" if self.market.is_verified(name) else "No",
                   "Yes" if self.market.is_favourite(name) else ""), name

    def favourite(self):
        self.market.toggle_favourite(self.selected())
        self.refresh()


def avatar(parent, name, size, bg):
    canvas = tk.Canvas(parent, width=size, height=size, highlightthickness=0, bg=bg)
    canvas.create_oval(1, 1, size - 1, size - 1, fill=PALETTE[sum(map(ord, name)) % len(PALETTE)], outline="")
    canvas.create_text(size / 2, size / 2, text=name[:1].upper(), fill="#ffffff", font=("Segoe UI", size // 3, "bold"))
    return canvas


def round_rect(canvas, x1, y1, x2, y2, r, **kw):
    points = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2, x2 - r, y2,
              x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
    return canvas.create_polygon(points, smooth=True, **kw)


class ChatPage(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, padding=(20, 14))
        self.ctx, self.market, self.theme = app.ctx, app.ctx.market, app.themes.theme
        t = self.theme
        self.me, self.friend, self.names, self.last = self.ctx.user.username, None, [], {}
        self.body, self.small = tkfont.Font(family="Segoe UI", size=10), tkfont.Font(family="Segoe UI", size=8)
        self.query = tk.StringVar()
        self.query.trace_add("write", lambda *_: self.show_contacts())

        left = tk.Frame(self, bg=t.surface, width=320)
        left.pack(side="left", fill="y")
        left.pack_propagate(False)
        top = tk.Frame(left, bg=t.surface)
        top.pack(fill="x", padx=16, pady=(16, 8))
        tk.Label(top, text="Messages", bg=t.surface, fg=t.text, font=("Segoe UI", 15, "bold")).pack(side="left")
        ttk.Button(top, text="+ New chat", style="Primary.TButton", command=self.new_chat).pack(side="right")
        ttk.Entry(left, textvariable=self.query).pack(fill="x", padx=16, pady=(0, 8))
        ttk.Button(left, text="Send complaint to admin", command=self.complain).pack(side="bottom", fill="x", padx=16, pady=12)
        holder = tk.Frame(left, bg=t.surface)
        holder.pack(fill="both", expand=True)
        self.list_canvas = tk.Canvas(holder, bg=t.surface, highlightthickness=0)
        self.bar = ttk.Scrollbar(holder, orient="vertical", command=self.list_canvas.yview)
        self.list_canvas.configure(yscrollcommand=self.bar.set)
        self.list_canvas.pack(side="left", fill="both", expand=True)
        self.contacts = tk.Frame(self.list_canvas, bg=t.surface)
        window = self.list_canvas.create_window(0, 0, window=self.contacts, anchor="nw")
        self.list_canvas.bind("<Configure>", lambda e: (self.list_canvas.itemconfigure(window, width=e.width), self.toggle_bar()))
        self.contacts.bind("<Configure>", lambda _e: self.list_canvas.configure(scrollregion=self.list_canvas.bbox("all")))

        ttk.Frame(self, width=16).pack(side="left")
        right = tk.Frame(self, bg=t.surface)
        right.pack(side="left", fill="both", expand=True)
        self.header = tk.Frame(right, bg=t.surface)
        self.header.pack(fill="x", padx=18, pady=10)
        tk.Frame(right, height=1, bg=t.border).pack(fill="x")
        composer = tk.Frame(right, bg=t.surface)
        composer.pack(side="bottom", fill="x", padx=16, pady=12)
        ttk.Button(composer, text="Send", style="Primary.TButton", command=self.send).pack(side="right", padx=(10, 0))
        self.text = tk.StringVar()
        entry = ttk.Entry(composer, textvariable=self.text)
        entry.pack(side="left", fill="x", expand=True)
        entry.bind("<Return>", lambda _e: self.send())
        self.view = tk.Canvas(right, bg=t.bg, highlightthickness=0)
        self.view.pack(fill="both", expand=True)
        for event in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.view.bind(event, self.scroll)
        self.view.bind("<Configure>", lambda _e: self.show_messages())
        self.refresh()

    def scroll(self, event):
        self.view.yview_scroll(-1 if event.num == 4 or event.delta > 0 else 1, "units")

    def other(self, message):
        return message["to"] if message["sender"] == self.me else message["sender"]

    def refresh(self):
        self.last = {}
        for m in self.market.inbox():
            self.last.setdefault(self.other(m), m)
        self.names = list(self.last)
        if self.friend is None and self.names:
            self.friend = self.names[0]
        if self.friend and self.friend not in self.names:
            self.names.insert(0, self.friend)
        self.show_contacts()
        self.show_header()
        self.show_messages()

    def show_contacts(self):
        t, word = self.theme, self.query.get().strip().lower()
        for row in self.contacts.winfo_children():
            row.destroy()
        for name in (n for n in self.names if word in n.lower()):
            bg = t.select if name == self.friend else t.surface
            row = tk.Frame(self.contacts, bg=bg, cursor="hand2")
            row.pack(fill="x")
            message = self.last.get(name)
            if message:
                tk.Label(row, text=message["time"][11:16], bg=bg, fg=t.muted, font=("Segoe UI", 8)).pack(side="right", padx=14)
            avatar(row, name, 44, bg).pack(side="left", padx=(16, 12), pady=10)
            info = tk.Frame(row, bg=bg)
            info.pack(side="left", fill="x", expand=True)
            tk.Label(info, text=name, bg=bg, fg=t.text, font=("Segoe UI", 10, "bold"), anchor="w").pack(fill="x")
            preview = ("You: " if message and message["sender"] == self.me else "") + (message["text"] if message else "New chat")
            tk.Label(info, text=preview[:30], bg=bg, fg=t.muted, font=("Segoe UI", 9), anchor="w").pack(fill="x")
            for widget in (row, info, *row.winfo_children(), *info.winfo_children()):
                widget.bind("<Button-1>", lambda _e, n=name: self.open(n))
        self.after_idle(self.toggle_bar)

    def toggle_bar(self):
        if self.contacts.winfo_reqheight() > self.list_canvas.winfo_height():
            self.bar.pack(side="right", fill="y", before=self.list_canvas)
        else:
            self.bar.pack_forget()

    def show_header(self):
        t = self.theme
        for child in self.header.winfo_children():
            child.destroy()
        if not self.friend:
            tk.Label(self.header, text="Select a chat or press + New chat", bg=t.surface, fg=t.muted,
                     font=("Segoe UI", 11)).pack(pady=8)
            return
        user = self.ctx.users_repo.find(self.friend)
        role = "" if user is None else user.role.title() + (f"  |  {user.shop_name}" if user.shop_name else "")
        avatar(self.header, self.friend, 42, t.surface).pack(side="left", padx=(0, 12))
        info = tk.Frame(self.header, bg=t.surface)
        info.pack(side="left")
        tk.Label(info, text=self.friend, bg=t.surface, fg=t.text, font=("Segoe UI", 12, "bold"), anchor="w").pack(fill="x")
        tk.Label(info, text=role, bg=t.surface, fg=t.muted, font=("Segoe UI", 9), anchor="w").pack(fill="x")
        ttk.Button(self.header, text="Refresh", command=self.refresh).pack(side="right")

    def show_messages(self):
        c, t = self.view, self.theme
        c.delete("all")
        w = c.winfo_width()
        if not self.friend or w < 100:
            return
        y, day, wrap = 18, None, int(w * 0.55)
        for m in reversed(self.market.inbox()):
            if self.other(m) != self.friend:
                continue
            if m["time"][:10] != day:
                day = m["time"][:10]
                label = c.create_text(w / 2, y + 11, text="Today" if day == now_str()[:10] else day, fill=t.muted, font=self.small)
                x1, y1, x2, y2 = c.bbox(label)
                c.tag_lower(round_rect(c, x1 - 12, y1 - 4, x2 + 12, y2 + 4, 10, fill=t.surface, outline=""), label)
                y += 40
            mine = m["sender"] == self.me
            text = c.create_text(0, 0, text=m["text"], width=wrap, anchor="nw", font=self.body, fill=t.primary_fg if mine else t.text)
            x1, y1, x2, y2 = c.bbox(text)
            stamp = m["time"][11:16]
            bw, bh = max(x2 - x1, self.small.measure(stamp) + 4) + 28, (y2 - y1) + 34
            bx = w - 26 - bw if mine else 26
            c.coords(text, bx + 14, y + 9)
            bubble = round_rect(c, bx, y, bx + bw, y + bh, 14, fill=t.primary if mine else t.surface,
                                outline="" if mine else t.border)
            c.tag_lower(bubble, text)
            c.create_text(bx + bw - 12, y + bh - 10, text=stamp, anchor="e", font=self.small,
                          fill=mix(t.primary, t.primary_fg, 0.55) if mine else t.muted)
            y += bh + 10
        c.configure(scrollregion=(0, 0, w, y + 8))
        c.yview_moveto(1.0 if y > c.winfo_height() else 0)

    def open(self, name):
        self.friend = name
        self.refresh()

    @guarded
    def send(self):
        if not self.friend:
            raise ValidationError("Start a chat first.")
        self.market.send(self.friend, self.text.get())
        self.text.set("")
        self.refresh()

    @guarded
    def new_chat(self):
        users = [u.username for u in self.ctx.users_repo.all() if u.username != self.me]
        if not users:
            raise ValidationError("There are no other users yet.")

        def submit(v):
            self.friend = v["to"]
            self.refresh()
        FormDialog(self, "New chat", [field("to", "Chat with", users[0], users)], submit, "Open")

    @guarded
    def complain(self):
        FormDialog(self, "Complaint to admin", [field("t", "Your complaint")],
                   lambda v: self.market.complain(v["t"]), "Send")


class NotesPage(TablePage):
    title = "Notifications"
    columns = ("Time", "Notification")
    actions = (("Refresh", "refresh"),)

    def rows(self):
        for n in self.market.notifications():
            yield (n["time"], n["text"]), n


class SalesPage(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, padding=12)
        market, theme = app.ctx.market, app.themes.theme
        totals = market.sales()
        ttk.Label(self, text=f"Sales: {money(sum(totals.values()))}", style="Title.TLabel").pack(anchor="w")
        canvas = tk.Canvas(self, height=300, highlightthickness=1, highlightbackground=theme.border, bg=theme.surface)
        canvas.pack(fill="x", pady=8)
        donut = Donut(canvas, theme, totals, "Total sales")
        canvas.bind("<Configure>", donut.start)
        ttk.Label(self, text="Customers", style="Heading.TLabel").pack(anchor="w")
        for name, count in market.customers():
            ttk.Label(self, text=f"{name}: {count} order(s)").pack(anchor="w")


class UsersPage(TablePage):
    title = "Users"
    columns = ("Username", "Name", "Role", "Shop", "Verified")
    actions = (("Verify seller", "verify"), ("Reset password", "reset"), ("Delete user", "delete"))

    def rows(self):
        for u in self.ctx.users_repo.all():
            yield (u.username, u.full_name, u.role, u.shop_name,
                   "Yes" if u.username in self.market.data["verified"] else ""), u

    def verify(self):
        user = self.selected()
        if not user.is_seller:
            raise ValidationError("Select a seller.")
        self.market.verify(user.username)
        self.refresh()

    def reset(self):
        name = self.selected().username
        self.form(f"New password for {name}", [field("p", "Password", secret=True)],
                  lambda v: self.ctx.accounts.reset_password(name, v["p"]))

    def delete(self):
        self.ctx.accounts.delete_user(self.selected().username)
        self.refresh()


class ComplaintsPage(TablePage):
    title = "Complaints"
    columns = ("Time", "User", "Complaint", "Status")
    actions = (("Mark resolved", "resolve"),)

    def rows(self):
        for i, c in enumerate(self.market.data["complaints"]):
            yield (c["time"], c["user"], c["text"], c["status"]), i

    def resolve(self):
        self.market.resolve(self.selected())
        self.refresh()
