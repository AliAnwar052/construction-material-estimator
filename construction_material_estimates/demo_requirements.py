"""Run this in the viva: python demo_requirements.py. It shows each course requirement working."""
from backend.catalog import Catalog
from backend.models import Material, ProjectLine, SupplierOffer
from backend.planner import Planner
from backend.pricing import NoDiscount, PricingRule, SeasonalDiscount, TieredDiscount
from backend.utils import sum_money


def title(text):
    print(f"\n=== {text} ===")


brick = Material.create("Brick", "Masonry", "pcs", 10, 100, "500:5;1000:10")
brick.add_offer(SupplierOffer.create("Shop A", "0300-1111111", 20, 5000))
brick.add_offer(SupplierOffer.create("Shop B", "0300-2222222", 18, 300))

title("1. Abstract base class + concrete rules (polymorphism, multilevel inheritance, super())")
try:
    PricingRule()
except TypeError as error:
    print("Cannot create the abstract class:", error)
for rule in (NoDiscount(), TieredDiscount([(500, 5), (1000, 10)]), SeasonalDiscount([(500, 5), (1000, 10)], 2)):
    print(f"{rule.describe():<32} 1200 pcs -> {rule.discount_percent(1200)}% off")

title("2. Multiple inheritance, mixins and method resolution order")
print(" -> ".join(type(brick).mro_names()))
print(brick)

title("3. Method overloading with an optional argument")
print("All suppliers:", brick.total_stock(), "| Shop B only:", brick.total_stock("Shop B"))

title("4. __str__ and operator overloading (<, +)")
quotes = Planner().estimate(brick, 100, 0).quotes
print("Quotes sorted with <:", [str(q) for q in sorted(quotes)])
a = ProjectLine("Brick", "Masonry", "pcs", "Shop A", "0300-1111111", 100, 20)
b = ProjectLine("Brick", "Masonry", "pcs", "Shop A", "0300-1111111", 50, 22)
print("a + b =", a + b)

title("5. Recursion (Smart Buy split) and custom decorator (@traced)")
plan = Planner().smart_buy(brick, 1000)
print([(x.supplier, x.quantity) for x in plan.allocations], "shortfall", plan.shortfall)
print("smart_buy was called", Planner.smart_buy.calls, "time(s)")

title("6. Flexible arguments, map() and filter()")
print("sum_money(1.005, 2, 3) =", sum_money(1.005, 2, 3))
catalog = Catalog()
catalog.add_material(brick)
print("Names (map):", catalog.material_names())
print("Low stock (filter):", [(m.name, o.supplier) for m, o in catalog.low_stock_alerts()])
