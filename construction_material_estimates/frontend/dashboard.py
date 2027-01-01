"""Main window after login: sidebar navigation + Home page (stats, low-stock alerts)."""
import tkinter as tk
from tkinter import messagebox, ttk

from frontend.chart import PALETTE
from frontend.widgets import hero, stat_card
from frontend.themes import FormDialog, field, guarded, make_tree
from backend.utils import money, qty_text

NAV = [("home", "Home"), ("materials", "Materials & Suppliers"), ("estimate", "Estimate & Compare"),
       ("project", "Project & Bill"), ("chart", "Cost Charts"), ("activity", "Activity Log")]
COMMON = [("chat", "Messages"), ("notes", "Notifications"), ("activity", "Activity Log")]
SELLER_NAV = [("home", "Shop Home"), ("products", "My Products"), ("orders", "Orders"), ("sales", "Sales & Customers")] + COMMON
ADMIN_NAV = [("users", "Users"), ("complaints", "Complaints")]
NAV = NAV[:-1] + [("orders", "My Orders"), ("shops", "Shops")] + COMMON


class HomePage(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, padding=16)
        ctx, theme = app.ctx, app.themes.theme
        stats = ctx.reports.dashboard_stats(ctx.catalog, len(ctx.project_names()))
        hero(self, f"Welcome back, {ctx.user.full_name}", "Estimate. Compare. Build.")
        row = ttk.Frame(self)
        row.pack(fill="x", pady=12)
        cards = [("Materials", stats["materials"]), ("Suppliers", stats["suppliers"]),
                 ("Price offers", stats["offers"]), ("Low stock", stats["low_stock"]),
                 ("My projects", stats["projects"])]
        for i, (label, value) in enumerate(cards):
            stat_card(row, label, value, PALETTE[i]).grid(row=0, column=i, sticky="nsew", padx=6)
            row.columnconfigure(i, weight=1)
        if stats["cheapest"]:
            ttk.Label(self, text=f"Cheapest item: {stats['cheapest'][0]} ({money(stats['cheapest'][1])})    "
                                 f"Most expensive: {stats['priciest'][0]} ({money(stats['priciest'][1])})    "
                                 f"Average price: {money(stats['avg_price'])}").pack(anchor="w")
        project = ctx.project
        text = (f"Open project: {project.name} - {len(project.lines)} items, total {money(project.grand_total)} "
                f"({project.budget_status()[1]})") if project else "No project open. Go to 'Project & Bill' to start one."
        ttk.Label(self, text=text, style="Muted.TLabel").pack(anchor="w", pady=(4, 10))
        alerts = ctx.catalog.low_stock_alerts()
        ttk.Label(self, text=f"Low stock alerts ({len(alerts)})", style="Heading.TLabel").pack(anchor="w")
        frame, tree = make_tree(self, [("m", "Material", 160, "w"), ("s", "Supplier", 190, "w"),
                                       ("p", "Phone", 130, "w"), ("st", "Stock left", 90, "e"),
                                       ("lv", "Alert level", 90, "e")], theme, height=10)
        frame.pack(fill="both", expand=True, pady=6)
        for m, o in alerts:
            tree.insert("", "end", values=(m.name, o.supplier, o.phone, qty_text(o.stock), qty_text(m.low_stock_level)),
                        tags=("low",))
        if not alerts:
            ttk.Label(self, text="All stock levels are fine.", style="Good.TLabel").pack(anchor="w")


class DashboardFrame(ttk.Frame):
    def __init__(self, app, page="home"):
        super().__init__(app)
        self.app, self.page = app, None
        side = ttk.Frame(self, style="Side.TFrame", padding=(10, 14))
        side.pack(side="left", fill="y")
        logo = app.assets.get("logo.png", subsample=4)
        if logo:
            ttk.Label(side, image=logo, style="Side.TLabel").pack(pady=(0, 6))
        ttk.Label(side, text=f"{app.ctx.user.role.title()} Panel", style="SideTitle.TLabel").pack()
        ttk.Label(side, text=f"Signed in as {app.ctx.user.username}", style="SideMuted.TLabel").pack(pady=(0, 16))
        for text, command in (("Log out", app.logout), ("Change password", self.change_password),
                              ("Edit profile", self.edit_profile), ("Dark / Light mode", app.toggle_theme)):
            ttk.Button(side, text=text, style="Side.TButton", command=command).pack(side="bottom", fill="x", pady=1)
        self.build_menu(side, {"buyer": NAV, "seller": SELLER_NAV, "admin": ADMIN_NAV}[app.ctx.user.role])
        theme, user = app.themes.theme, app.ctx.user
        main = ttk.Frame(self)
        main.pack(side="left", fill="both", expand=True)
        head = ttk.Frame(main, style="Head.TFrame", padding=(26, 12))
        head.pack(fill="x")
        self.crumb = ttk.Label(head, style="Head.TLabel")
        self.crumb.pack(side="left")
        chip = ttk.Frame(head, style="Head.TFrame")
        chip.pack(side="right")
        avatar = tk.Canvas(chip, width=40, height=40, highlightthickness=0, bg=theme.surface)
        avatar.create_oval(2, 2, 38, 38, fill=theme.primary, outline="")
        avatar.create_text(20, 20, text=user.full_name[:1].upper(), fill=theme.primary_fg, font=("Segoe UI", 13, "bold"))
        avatar.pack(side="left", padx=(0, 10))
        who = ttk.Frame(chip, style="Head.TFrame")
        who.pack(side="left")
        ttk.Label(who, text=user.full_name, style="HeadName.TLabel").pack(anchor="w")
        ttk.Label(who, text=user.role.title(), style="HeadMuted.TLabel").pack(anchor="w")
        tk.Frame(main, height=1, bg=theme.border).pack(fill="x")
        self.content = ttk.Frame(main)
        self.content.pack(fill="both", expand=True)
        self.show_page(page)

    def build_menu(self, side, items):
        area = ttk.Frame(side, style="Side.TFrame")
        area.pack(fill="both", expand=True)
        canvas = tk.Canvas(area, width=190, height=100, highlightthickness=0, bg=self.app.themes.theme.sidebar)
        bar = ttk.Scrollbar(area, orient="vertical", style="Side.Vertical.TScrollbar", command=canvas.yview)
        menu = ttk.Frame(canvas, style="Side.TFrame")
        window = canvas.create_window(0, 0, window=menu, anchor="nw")
        canvas.configure(yscrollcommand=bar.set)
        bar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        canvas.bind("<Configure>", lambda e: canvas.itemconfigure(window, width=e.width))
        menu.bind("<Configure>", lambda _e: canvas.configure(scrollregion=canvas.bbox("all")))

        def scroll(event):
            if menu.winfo_height() > canvas.winfo_height():
                canvas.yview_scroll(-1 if event.num == 4 or event.delta > 0 else 1, "units")

        self.labels = dict(items)
        self.buttons = {key: ttk.Button(menu, text=label, style="Side.TButton", command=lambda k=key: self.show_page(k))
                        for key, label in items}
        buttons = list(self.buttons.values())
        for button in buttons:
            button.pack(fill="x", pady=1)
        for widget in (canvas, menu, *buttons):
            for event in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
                widget.bind(event, scroll)

    def show_page(self, key):
        from frontend.activity import ActivityPage
        from frontend.chart import ChartPage
        from frontend.estimate import EstimatePage
        from frontend.materials import MaterialsPage
        from frontend.project import ProjectPage
        pages = {"home": HomePage, "materials": MaterialsPage, "estimate": EstimatePage,
                 "project": ProjectPage, "chart": ChartPage, "activity": ActivityPage}
        if self.app.ctx.user.is_seller:
            from frontend.seller import SellerHomePage, SellerProductsPage
            pages = {"home": SellerHomePage, "products": SellerProductsPage, "activity": ActivityPage}
        from frontend import market
        extra = {"orders": market.OrdersPage, "chat": market.ChatPage, "notes": market.NotesPage}
        pages.update(extra, shops=market.ShopsPage, sales=market.SalesPage,
                     users=market.UsersPage, complaints=market.ComplaintsPage)
        if self.app.ctx.user.role == "admin" and key == "home":
            key = "users"
        self.app.ctx.autosave()
        if self.page is not None:
            self.page.destroy()
        self.app.current_page = key
        self.page = pages[key](self.content, self.app)
        self.page.pack(fill="both", expand=True)
        for name, button in self.buttons.items():
            button.configure(style="SideActive.TButton" if name == key else "Side.TButton")
        self.crumb.configure(text=f"Dashboard   /   {self.labels.get(key, '')}")

    def edit_profile(self):
        FormDialog(self, "Edit profile", [field("name", "Full name", self.app.ctx.user.full_name)],
                   lambda v: self.app.ctx.accounts.update_profile(v["name"]), "Save")

    def change_password(self):
        def submit(v):
            self.app.ctx.accounts.change_password(v["old"], v["new"], v["confirm"])
            messagebox.showinfo("Done", "Your password was changed.")
        FormDialog(self, "Change password", [field("old", "Current password", secret=True),
                                             field("new", "New password (6+ characters)", secret=True),
                                             field("confirm", "Confirm new password", secret=True)],
                   submit, "Change")
