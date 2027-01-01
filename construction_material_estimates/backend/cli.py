"""Terminal menu (CLI). Run:  python backend/cli.py"""
import getpass
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.context import AppContext  # noqa: E402
from backend.errors import AppError, ValidationError  # noqa: E402
from backend.utils import money, qty_text  # noqa: E402

BANNER = "\n=== Construction Material Estimates & Cost Comparison ==="


class CLI:
    def __init__(self, ctx=None):
        self.ctx = ctx or AppContext()

    # ---- small helpers -------------------------------------------------
    @staticmethod
    def ask(prompt, default=None):
        suffix = f" [{default}]" if default is not None else ""
        text = input(f"  {prompt}{suffix}: ").strip()
        return text if text or default is None else str(default)

    @staticmethod
    def table(headers, rows):
        widths = [max([len(str(h))] + [len(str(r[i])) for r in rows]) for i, h in enumerate(headers)]
        print("  " + "  ".join(str(h).ljust(w) for h, w in zip(headers, widths)))
        print("  " + "  ".join("-" * w for w in widths))
        for row in rows:
            print("  " + "  ".join(str(c).ljust(w) for c, w in zip(row, widths)))

    def menu(self, title, items, back="Back"):
        while True:
            print(f"\n--- {title} ---")
            for i, (label, _) in enumerate(items, 1):
                print(f"  {i}) {label}")
            print(f"  0) {back}")
            choice = input("> ").strip()
            if choice == "0":
                return
            if choice.isdigit() and 1 <= int(choice) <= len(items):
                try:
                    items[int(choice) - 1][1]()
                except AppError as exc:
                    print(f"  ! {exc.message}")
            else:
                print("  ! Please choose a number from the menu.")

    def need_project(self):
        if self.ctx.project is None:
            raise ValidationError("Open or create a project first (Project menu).")
        return self.ctx.project

    # ---- top level -----------------------------------------------------
    def run(self):
        print(BANNER)
        try:
            while True:
                if self.ctx.user is None:
                    if not self.auth_menu():
                        break
                else:
                    self.main_menu()
                    self.ctx.logout()
        except (KeyboardInterrupt, EOFError):
            self.ctx.logout()
            print("\nBye!")

    def auth_menu(self) -> bool:
        print("\n1) Log in\n2) Sign up\n0) Exit")
        choice = input("> ").strip()
        try:
            if choice == "1":
                self.ctx.accounts.login(self.ask("Username"), getpass.getpass("  Password: "))
                print(f"  Welcome, {self.ctx.user.full_name}!")
                if not self.ctx.user.is_seller:
                    self.show_low_stock(brief=True)
            elif choice == "2":
                role = "seller" if self.ask("Account type: 1) Buyer  2) Seller", "1") == "2" else "buyer"
                shop = self.ask("Shop name") if role == "seller" else ""
                phone = self.ask("Phone") if role == "seller" else ""
                self.ctx.accounts.signup(self.ask("Username"), getpass.getpass("  Password: "),
                                         getpass.getpass("  Confirm password: "), self.ask("Full name", ""),
                                         role, shop, phone)
                print("  Account created. You can log in now.")
            elif choice == "0":
                return False
            else:
                print("  ! Please choose 1, 2 or 0.")
        except AppError as exc:
            print(f"  ! {exc.message}")
        return True

    def main_menu(self):
        if self.ctx.user.is_seller:
            self.menu("Seller menu", [
                ("My products", self.list_products),
                ("Sell existing material", lambda: self.ctx.sell_existing(
                    self.ask("Material name"), self.ask("Price per unit"), self.ask("Stock"))),
                ("Add new product", lambda: self.ctx.sell_new(
                    self.ask("Name"), self.ask("Category"), self.ask("Unit"), self.ask("Quantity per sq ft"),
                    self.ask("Low stock level", 100), self.ask("Bulk tiers (blank = none)", ""),
                    self.ask("Price per unit"), self.ask("Stock"))),
                ("Update price / stock", lambda: self.ctx.update_product(
                    self.ask("Material name"), self.ask("New price"), self.ask("New stock"))),
                ("Remove product", lambda: self.ctx.remove_product(self.ask("Material name"))),
                ("Activity log", self.show_activity),
                ("Change password", self.change_password),
            ], back="Log out")
            return
        self.menu("Buyer menu", [
            ("Materials & suppliers", self.materials_menu),
            ("Estimate & compare suppliers", self.estimate_flow),
            ("Project", self.project_menu),
            ("Bill, reports & charts", self.reports_menu),
            ("Activity log", self.show_activity),
            ("Change password", self.change_password),
        ], back="Log out")

    # ---- materials -----------------------------------------------------
    def materials_menu(self):
        self.menu("Materials", [
            ("List / search / filter / sort", self.list_materials),
            ("Supplier phone directory", self.show_directory),
            ("Low stock alerts", self.show_low_stock),
            ("Export catalog to CSV", self.export_catalog),
        ])

    def list_materials(self):
        text = self.ask("Search name/supplier (blank = all)", "")
        category = self.ask(f"Category ({', '.join(['All'] + self.ctx.catalog.categories())})", "All")
        sort = self.ask("Sort by name/price/stock/category", "name")
        desc = self.ask("Descending? y/n", "n").lower().startswith("y")
        rows = []
        for m in self.ctx.catalog.query(text, category, sort, desc):
            for o in m.offers or [None]:
                low = "LOW" if o and o.stock <= m.low_stock_level else ""
                rows.append((m.name, m.category, m.unit, o.supplier if o else "-", o.phone if o else "-",
                             f"{o.price:,.2f}" if o else "-", qty_text(o.stock) if o else "-", low))
        self.table(["Material", "Category", "Unit", "Supplier", "Phone", "Price", "Stock", ""], rows)

    def show_directory(self):
        rows = [(n, d["phone"], ", ".join(d["materials"])) for n, d in self.ctx.catalog.supplier_directory().items()]
        self.table(["Supplier", "Phone", "Supplies"], rows)

    def show_low_stock(self, brief=False):
        alerts = self.ctx.catalog.low_stock_alerts()
        if not alerts:
            if not brief:
                print("  All stock levels are fine.")
            return
        print(f"  ! {len(alerts)} low-stock alert(s):")
        self.table(["Material", "Supplier", "Phone", "Stock", "Alert level"],
                   [(m.name, o.supplier, o.phone, qty_text(o.stock), qty_text(m.low_stock_level))
                    for m, o in alerts])

    def export_catalog(self):
        self.ctx.export_catalog(self.ask("Save to file", "catalog_export.csv"))
        print("  Exported.")

    def list_products(self):
        self.table(["Product", "Unit", "Price", "Stock"],
                   [(m.name, m.unit, f"{o.price:,.2f}", qty_text(o.stock)) for m, o in self.ctx.my_products()])

    # ---- estimate ------------------------------------------------------
    def estimate_flow(self):
        project = self.need_project()
        material = self.ctx.catalog.get(self.ask("Material name"))
        area, wastage = self.ask("Area (sq ft)"), self.ask("Wastage %", 5)
        est = self.ctx.planner.estimate(material, area, wastage, project)
        print(f"\n  Need {qty_text(est.quantity)} {material.unit} of {material.name}")
        self.table(["Rank", "Supplier", "Phone", "Rate", "Disc%", "Total", "Stock left", "Status"],
                   [(i, q.supplier, q.phone, f"{q.unit_price:,.2f}", f"{q.discount_pct:g}", f"{q.total:,.2f}",
                     qty_text(q.available), q.status) for i, q in enumerate(est.quotes, 1)])

        def cheapest():
            line = self.ctx.planner.add_cheapest(project, material, area, wastage)
            self.ctx.log(f"Added {line.material} from {line.supplier}")
            print(f"  Added {qty_text(line.quantity)} {line.unit} from {line.supplier} ({money(line.total)}). Call: {line.phone}")

        def chosen():
            line = self.ctx.planner.add_quote(project, est, self.ask("Supplier name"))
            self.ctx.log(f"Added {line.material} from {line.supplier}")
            print(f"  Added {money(line.total)} from {line.supplier}.")

        def smart():
            plan = self.ctx.planner.smart_buy(material, est.quantity, project)
            self.table(["Supplier", "Phone", "Qty", "Rate", "Total"], [(a.supplier, a.phone, qty_text(a.quantity),
                       f"{a.unit_price:,.2f}", f"{a.total:,.2f}") for a in plan.allocations])
            print(f"  Plan total: {money(plan.total)}")
            if plan.shortfall:
                print(f"  ! Short by {qty_text(plan.shortfall)} {material.unit}.")
            if self.ask("Add to project? y/n", "y").lower().startswith("y"):
                self.ctx.planner.apply_smart_buy(project, plan)
                self.ctx.log(f"Smart Buy {material.name}")
                print("  Added.")

        self.menu("Add to project", [("Cheapest available supplier", cheapest), ("Choose a supplier", chosen),
                                     ("Smart Buy (split between suppliers)", smart)])

    # ---- project -------------------------------------------------------
    def project_menu(self):
        self.menu("Project", [
            ("New project", self.new_project), ("Open project", self.open_project),
            ("Save project", lambda: (self.ctx.save_project(), print("  Saved."))),
            ("Delete project", self.delete_project), ("List my projects", self.list_projects),
            ("Set budget / labour / tax / discount", self.set_terms), ("Client details", self.client_details),
            ("Show lines", self.show_lines), ("Remove a line", self.remove_line),
            ("Undo last line", self.undo), ("Clear all lines", self.clear),
            ("Check stock conflicts", self.conflicts),
        ])

    def new_project(self):
        p = self.ctx.new_project(self.ask("Project name"), self.ask("Budget", 0), self.ask("Labour %", 0),
                                 self.ask("Tax %", 0), self.ask("Discount %", 0))
        print(f"  Project '{p.name}' created and opened.")

    def open_project(self):
        names = self.ctx.project_names()
        print("  Your projects:", ", ".join(names) or "(none)")
        self.ctx.open_project(self.ask("Project name"))
        print("  Opened.")

    def delete_project(self):
        self.ctx.delete_project(self.ask("Project name"))
        print("  Deleted.")

    def list_projects(self):
        print("  " + (", ".join(self.ctx.project_names()) or "(no projects yet)"))

    def set_terms(self):
        p = self.need_project()
        p.set_terms(self.ask("Budget", p.budget), self.ask("Labour %", p.labour_pct),
                    self.ask("Tax %", p.tax_pct), self.ask("Discount %", p.discount_pct))
        print(f"  Grand total: {money(p.grand_total)} - {p.budget_status()[1]}")

    def client_details(self):
        self.need_project()
        c = self.ctx.project.client
        self.ctx.set_client(self.ask("Client name", c.name), self.ask("Client phone", c.phone),
                            self.ask("Client address", c.address), self.ask("Site address", c.site))
        print("  Saved.")

    def show_lines(self):
        p = self.need_project()
        self.table(["#", "Material", "Supplier", "Phone", "Qty", "Rate", "Total"],
                   [(i, l.material, l.supplier, l.phone, qty_text(l.quantity), f"{l.unit_price:,.2f}",
                     f"{l.total:,.2f}") for i, l in enumerate(p.lines, 1)])
        print(f"  Grand total: {money(p.grand_total)} - {p.budget_status()[1]}")

    def remove_line(self):
        self.show_lines()
        number = self.ask("Line number to remove")
        if not number.isdigit():
            raise ValidationError("Enter a line number.")
        self.need_project().remove_line(int(number) - 1)
        print("  Removed.")

    def undo(self):
        line = self.need_project().undo_last()
        print(f"  Removed last line: {line.material} from {line.supplier}.")

    def clear(self):
        p = self.need_project()
        if self.ask(f"Remove all {len(p.lines)} lines? y/n", "n").lower().startswith("y"):
            print(f"  Cleared {p.clear()} lines.")

    def conflicts(self):
        problems = self.ctx.planner.stock_conflicts(self.need_project(), self.ctx.catalog)
        print("\n".join("  ! " + p for p in problems) if problems else "  No stock conflicts.")

    # ---- reports -------------------------------------------------------
    def reports_menu(self):
        self.menu("Bill & reports", [
            ("Preview bill", lambda: print(self.ctx.reports.bill_text(self.need_project()))),
            ("Save bill as TXT", lambda: self._export("txt")), ("Save bill as CSV", lambda: self._export("csv")),
            ("Save bill as PDF", lambda: self._export("pdf")),
            ("Print bill", lambda: (self.ctx.reports.print_bill(self.need_project()), print("  Sent to printer."))),
            ("Cost summary by category", lambda: print(self.ctx.reports.category_summary_text(self.need_project()))),
            ("Cost chart (text)", self.text_chart), ("Dashboard", self.dashboard),
        ])

    def _export(self, kind):
        project = self.need_project()
        path = self.ask("Save to file", f"bill.{kind}")
        getattr(self.ctx.reports, f"export_{kind}")(project, path)
        self.ctx.log(f"Exported bill as {kind.upper()}")
        print(f"  Saved {path}")

    def text_chart(self):
        data = self.ctx.reports.item_costs(self.need_project())
        top = max(data.values(), default=0) or 1
        for name, value in sorted(data.items(), key=lambda kv: -kv[1]):
            print(f"  {name:<18} {'#' * int(value / top * 40):<40} {money(value)}")

    def dashboard(self):
        s = self.ctx.reports.dashboard_stats(self.ctx.catalog, len(self.ctx.project_names()))
        print(f"  Materials: {s['materials']}  Suppliers: {s['suppliers']}  Offers: {s['offers']}  "
              f"Low stock: {s['low_stock']}  My projects: {s['projects']}")
        if s["cheapest"]:
            print(f"  Cheapest: {s['cheapest'][0]} ({money(s['cheapest'][1])})   "
                  f"Most expensive: {s['priciest'][0]} ({money(s['priciest'][1])})   Average: {money(s['avg_price'])}")

    def show_activity(self):
        entries = self.ctx.activity.recent(30, self.ctx.user.username)
        self.table(["Time", "Action"], [(e.time, e.action) for e in entries])

    def change_password(self):
        self.ctx.accounts.change_password(getpass.getpass("  Current password: "),
                                          getpass.getpass("  New password: "), getpass.getpass("  Confirm: "))
        print("  Password changed.")


if __name__ == "__main__":
    CLI().run()
