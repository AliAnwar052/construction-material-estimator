from tkinter import messagebox, ttk

from backend.errors import ValidationError
from backend.models import CATEGORIES
from backend.utils import qty_text
from frontend.chart import PALETTE
from frontend.widgets import hero, stat_card
from frontend.themes import FormDialog, field, guarded, make_tree

COLUMNS = [("m", "Product", 160, "w"), ("c", "Category", 150, "w"), ("u", "Unit", 60, "w"),
           ("p", "Price (Rs)", 100, "e"), ("s", "Stock", 90, "e"), ("a", "Alert", 70, "w")]


def fill(tree, products):
    tree.delete(*tree.get_children())
    for i, (m, o) in enumerate(products):
        low = o.stock <= m.low_stock_level
        tree.insert("", "end", iid=str(i), tags=("low",) if low else (), values=(
            m.name, m.category, m.unit, f"{o.price:,.2f}", qty_text(o.stock), "LOW" if low else ""))


class SellerHomePage(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, padding=16)
        user, products = app.ctx.user, app.ctx.my_products()
        low = [(m, o) for m, o in products if o.stock <= m.low_stock_level]
        hero(self, f"Welcome back, {user.full_name}", f"{user.shop_name}   |   {user.phone}")
        row = ttk.Frame(self)
        row.pack(fill="x", pady=12)
        cards = [("My products", len(products)), ("Low stock", len(low)),
                 ("Stock value (Rs)", f"{sum(o.price * o.stock for _, o in products):,.0f}")]
        for i, (label, value) in enumerate(cards):
            stat_card(row, label, value, PALETTE[i]).grid(row=0, column=i, sticky="nsew", padx=6)
            row.columnconfigure(i, weight=1)
        ttk.Label(self, text="Low stock products", style="Heading.TLabel").pack(anchor="w")
        frame, tree = make_tree(self, COLUMNS, app.themes.theme, height=10)
        frame.pack(fill="both", expand=True, pady=6)
        fill(tree, low)


class SellerProductsPage(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, padding=12)
        self.ctx = app.ctx
        ttk.Label(self, text="My Products", style="Title.TLabel").pack(anchor="w")
        frame, self.tree = make_tree(self, COLUMNS, app.themes.theme, height=16)
        frame.pack(fill="both", expand=True, pady=8)
        line = ttk.Frame(self)
        line.pack(fill="x")
        for text, cmd in (("Sell existing material", self.add_existing), ("Add new product", self.add_new),
                          ("Update price / stock", self.update), ("Remove product", self.remove)):
            ttk.Button(line, text=text, command=cmd).pack(side="left", padx=3)
        self.refresh()

    def refresh(self):
        self.products = self.ctx.my_products()
        fill(self.tree, self.products)

    def selected(self):
        sel = self.tree.selection()
        if not sel:
            raise ValidationError("Select a product first.")
        return self.products[int(sel[0])]

    def form(self, title, fields, action, button):
        def submit(v):
            action(v)
            self.refresh()
        FormDialog(self, title, fields, submit, button)

    @guarded
    def add_existing(self):
        mine = {m.name for m, _ in self.ctx.my_products()}
        names = [m.name for m in self.ctx.catalog.query(sort="name") if m.name not in mine]
        if not names:
            raise ValidationError("You already sell every material. Use 'Add new product'.")
        self.form("Sell existing material", [
            field("name", "Material", names[0], names), field("price", "Price per unit (Rs)"),
            field("stock", "Stock available")],
            lambda v: self.ctx.sell_existing(v["name"], v["price"], v["stock"]), "Add")

    @guarded
    def add_new(self):
        self.form("Add new product", [
            field("name", "Product name"), field("category", "Category", CATEGORIES[0], CATEGORIES, editable=True),
            field("unit", "Unit (pcs, bag, kg, cft...)"), field("per", "Quantity needed per 1 sq ft", "1"),
            field("low", "Low stock alert level", "100"),
            field("tiers", "Bulk discount tiers (optional)", hint="Format: 500:5;1000:10"),
            field("price", "Price per unit (Rs)"), field("stock", "Stock available")],
            lambda v: self.ctx.sell_new(v["name"], v["category"], v["unit"], v["per"], v["low"],
                                        v["tiers"], v["price"], v["stock"]), "Add")

    @guarded
    def update(self):
        m, o = self.selected()
        self.form(f"Update {m.name}", [field("price", "Price per unit (Rs)", o.price), field("stock", "Stock", o.stock)],
                  lambda v: self.ctx.update_product(m.name, v["price"], v["stock"]), "Update")

    @guarded
    def remove(self):
        m, _ = self.selected()
        if messagebox.askyesno("Remove", f"Stop selling {m.name}?"):
            self.ctx.remove_product(m.name)
            self.refresh()
