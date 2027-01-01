"""Pricing rules: an abstract base class with concrete rules that override discount_percent()."""
from abc import ABC, abstractmethod


class PricingRule(ABC):
    @abstractmethod
    def discount_percent(self, quantity: float) -> float:
        """Discount (0-90) for buying this quantity."""

    def unit_price(self, base_price: float, quantity: float) -> float:
        return round(base_price * (1 - self.discount_percent(quantity) / 100), 2)

    def describe(self) -> str:
        return type(self).__name__


class NoDiscount(PricingRule):
    def discount_percent(self, quantity: float) -> float:
        return 0.0


class TieredDiscount(PricingRule):
    """tiers is a list of (min_quantity, discount_percent) tuples."""

    def __init__(self, tiers):
        self.tiers = sorted(tiers)

    def discount_percent(self, quantity: float) -> float:
        return max((pct for min_qty, pct in self.tiers if quantity >= min_qty), default=0.0)

    def describe(self) -> str:
        return f"{super().describe()} ({len(self.tiers)} tiers)"


class SeasonalDiscount(TieredDiscount):
    """Multilevel inheritance: PricingRule -> TieredDiscount -> SeasonalDiscount."""

    def __init__(self, tiers, extra_percent: float):
        super().__init__(tiers)
        self.extra_percent = extra_percent

    def discount_percent(self, quantity: float) -> float:
        return min(90.0, super().discount_percent(quantity) + self.extra_percent)
