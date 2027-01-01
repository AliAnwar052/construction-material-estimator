# Course requirements: where each one is shown

Run `python demo_requirements.py` in the viva. It prints every item below working. Run `python -m unittest backend.test_app` for the tests.

| Requirement | Where in the code | How to show it |
|---|---|---|
| Domain rule (allocation, conflict check, discount) | `Planner.smart_buy`, `Planner.stock_conflicts`, `backend/pricing.py` | Estimate & Compare -> Smart Buy |
| Lists, tuples, sets, dictionaries | lists: `Material.offers`; tuples: discount tiers `(500, 5)`; sets: `Catalog.categories`, `material_names`; dicts: `supplier_directory`, `stock_conflicts` | point to the lines |
| Input/output, conversion, validation | `backend/utils.py` (`parse_float`, `validate_phone`) and the forms | type a wrong phone number |
| Functions, modules, main entry | `backend/`, `frontend/`, `frontend/main.py` | |
| Flexible arguments | `sum_money(*amounts)`, `traced` (`*args, **kwargs`) in `backend/utils.py` | demo section 6 |
| Recursion | `Planner._allocate` (Smart Buy split) | demo section 5 |
| Classes, class/instance attributes, class/static methods, properties | `Material`, `Project`, `Material.create`, `BulkDiscountMaterial.parse_tiers`, `@property` | |
| Class diagram | `class_diagram.md` (Mermaid) | paste into mermaid.live |
| Abstract base class + 2 implementations | `PricingRule` in `backend/pricing.py` (`NoDiscount`, `TieredDiscount`, `SeasonalDiscount`) | demo section 1 |
| `super()`, single and multilevel inheritance | `BulkDiscountMaterial(Material)`, `SeasonalDiscount -> TieredDiscount -> PricingRule` | demo section 1 |
| Multiple inheritance, mixin, MRO | `Material(StockMixin, LabelMixin)`, `Material.mro_names()` | demo section 2 |
| Method overloading with optional arguments | `Material.total_stock(supplier=None)` | demo section 3 |
| `__str__` and operator overloading | `Quote.__lt__`, `ProjectLine.__add__`, `__str__` on Material, Quote, ProjectLine | demo section 4 |
| Custom decorator | `traced` (`backend/utils.py`), `guarded` (`frontend/themes.py`) | demo section 5 |
| lambda, comprehension, map, filter, zip | `Catalog.material_names` (map), `Catalog.low_stock_alerts` (filter), lambdas in `catalog.py`, `zip` in `cli.py` | demo section 6 |
| Exceptions (bad input, file errors) | `backend/errors.py`, `StorageError` in `storage.py` | invalid phone, missing file |
| Save and reload (CSV/JSON) | `backend/storage.py`, `splash/data/` | add a material, close, reopen |
| GUI with labels, entries, buttons | `frontend/` | run `python frontend/main.py` |
| Tests and sample data | `backend/test_app.py` (63 tests), `splash/data/materials.csv` | |

Main workflow to present: Sign up -> Estimate & Compare -> Smart Buy -> Order -> Seller accepts.
