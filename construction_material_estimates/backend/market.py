import json

from backend.errors import ValidationError
from backend.utils import now_str, require_text

KEYS = ("orders", "reviews", "favourites", "messages", "complaints", "notes", "verified")


class Market:
    def __init__(self, ctx):
        self.ctx = ctx
        self.path = ctx.paths.root / "market.json"
        self.data = {k: [] for k in KEYS}
        if self.path.exists():
            self.data.update(json.loads(self.path.read_text(encoding="utf-8")))

    def save(self):
        self.path.write_text(json.dumps(self.data, indent=2), encoding="utf-8")

    def me(self, role=None):
        user = self.ctx.accounts.require_login()
        if role and user.role != role:
            raise ValidationError(f"Only {role} accounts can do this.")
        return user

    def add(self, key, **item):
        item["time"] = now_str()
        self.data[key].append(item)
        self.save()

    def shop_owner(self, shop):
        return next((u.username for u in self.ctx.users_repo.all() if u.shop_name.lower() == shop.lower() and shop), None)

    def notify(self, user, text):
        self.add("notes", user=user, text=text)

    def notifications(self):
        name = self.me().username
        return [n for n in reversed(self.data["notes"]) if n["user"] == name]

    def place_order(self):
        buyer, project = self.me("buyer"), self.ctx.project
        if project is None or not project.lines:
            raise ValidationError("Open a project with items first.")
        fresh = [x for x in project.lines if not x.ordered]
        if not fresh:
            raise ValidationError("All items of this project are already ordered.")
        orders = [(self.shop_owner(x.supplier), x) for x in fresh]
        orders = [(s, x) for s, x in orders if s]
        for seller, line in orders:
            line.ordered = True
            number = len(self.data["orders"]) + 1
            self.add("orders", id=number, buyer=buyer.username, seller=seller, shop=line.supplier,
                     material=line.material, quantity=line.quantity, total=line.total, status="Pending",
                     project=project.name)
            self.notify(seller, f"New order #{number} from {buyer.username}: {line.material}")
        self.ctx.save_project()
        return len(orders), len(fresh) - len(orders)

    def orders(self):
        user = self.me()
        return [o for o in reversed(self.data["orders"]) if user.username in (o["buyer"], o["seller"])]

    def set_status(self, number, status):
        seller = self.me("seller")
        order = next((o for o in self.orders() if o["id"] == number), None)
        allowed = {"Pending": ("Accepted", "Rejected"), "Accepted": ("Delivered",)}
        if order is None or status not in allowed.get(order["status"], ()):
            raise ValidationError("This order cannot be changed that way.")
        if status == "Accepted":
            offer = self.ctx.catalog.get(order["material"]).get_offer(seller.shop_name)
            if offer.stock < order["quantity"]:
                raise ValidationError("Not enough stock for this order.")
            self.ctx.update_product(order["material"], offer.price, offer.stock - order["quantity"])
        order["status"] = status
        if status == "Rejected":
            self.release(order)
        self.notify(order["buyer"], f"Order #{number} is now {status}")

    def release(self, order):
        project = self.ctx.project_repo.load(order["buyer"], order["project"]) if order.get("project") else None
        line = next((x for x in project.lines if x.ordered and x.material == order["material"]
                     and x.supplier == order["shop"] and x.quantity == order["quantity"]), None) if project else None
        if line:
            line.ordered = False
            self.ctx.project_repo.save(project)

    def cancel(self, number):
        buyer = self.me("buyer")
        order = next((o for o in self.orders() if o["id"] == number and o["buyer"] == buyer.username), None)
        if order is None or order["status"] != "Pending":
            raise ValidationError("Only your pending orders can be cancelled.")
        order["status"] = "Cancelled"
        self.release(order)
        self.notify(order["seller"], f"Order #{number} was cancelled by {buyer.username}")

    def sales(self):
        totals = {}
        for o in self.orders():
            if o["status"] in ("Accepted", "Delivered"):
                totals[o["material"]] = totals.get(o["material"], 0) + o["total"]
        return totals

    def customers(self):
        mine = self.orders()
        return [(b, sum(1 for o in mine if o["buyer"] == b)) for b in sorted({o["buyer"] for o in mine})]

    def review(self, shop, rating, text):
        user = self.me("buyer")
        if str(rating) not in ("1", "2", "3", "4", "5"):
            raise ValidationError("Rating must be 1 to 5.")
        if not any(o["buyer"] == user.username and o["shop"] == shop and o["status"] == "Delivered" for o in self.data["orders"]):
            raise ValidationError("You can review a shop after it delivers your order.")
        self.add("reviews", user=user.username, shop=shop, rating=int(rating), text=text.strip())

    def rating(self, shop):
        stars = [r["rating"] for r in self.data["reviews"] if r["shop"] == shop]
        return f"{sum(stars) / len(stars):.1f} ({len(stars)})" if stars else "-"

    def toggle_favourite(self, shop):
        item = [self.me("buyer").username, shop]
        favs = self.data["favourites"]
        favs.remove(item) if item in favs else favs.append(item)
        self.save()

    def is_favourite(self, shop):
        return [self.me().username, shop] in self.data["favourites"]

    def send(self, to, text):
        sender, to = self.me().username, str(to).strip().lower()
        if not self.ctx.users_repo.find(to):
            raise ValidationError("No user with that username.")
        self.add("messages", sender=sender, to=to, text=require_text(text, "Message", 300))
        self.notify(to, f"New message from {sender}")

    def inbox(self):
        name = self.me().username
        return [m for m in reversed(self.data["messages"]) if name in (m["sender"], m["to"])]

    def complain(self, text):
        self.add("complaints", user=self.me().username, text=require_text(text, "Complaint", 300), status="Open")

    def resolve(self, index):
        self.me("admin")
        self.data["complaints"][index]["status"] = "Resolved"
        self.save()

    def verify(self, username):
        self.me("admin")
        if username not in self.data["verified"]:
            self.data["verified"].append(username)
            self.save()
            self.notify(username, "Your shop is now verified")

    def is_verified(self, shop):
        return self.shop_owner(shop) in self.data["verified"]
