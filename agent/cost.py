"""Tracks token usage and estimated USD cost; stops the agent before the limit."""
from dataclasses import dataclass


class BudgetExceeded(Exception):
    pass


@dataclass
class Prices:
    # USD per 1M tokens. VERIFY on https://api-docs.deepseek.com/quick_start/pricing
    input_miss: float = 1.32
    input_hit: float = 0.044
    output: float = 3.96


class CostTracker:
    def __init__(self, limit_usd: float = 0.80, prices: Prices | None = None):
        self.limit = limit_usd
        self.p = prices or Prices()
        self.hit = self.miss = self.out = 0

    def add_usage(self, usage) -> float:
        get = (lambda k: usage.get(k, 0)) if isinstance(usage, dict) else (lambda k: getattr(usage, k, 0) or 0)
        prompt = get("prompt_tokens")
        hit = get("prompt_cache_hit_tokens")
        miss = get("prompt_cache_miss_tokens") or max(prompt - hit, 0)
        self.hit += hit
        self.miss += miss
        self.out += get("completion_tokens")
        return self.cost

    @property
    def cost(self) -> float:
        return (self.miss * self.p.input_miss + self.hit * self.p.input_hit + self.out * self.p.output) / 1_000_000

    def check(self):
        if self.cost >= self.limit:
            raise BudgetExceeded(f"Cost ${self.cost:.4f} reached limit ${self.limit:.2f}")

    def summary(self) -> str:
        return f"in(miss)={self.miss} in(hit)={self.hit} out={self.out} cost=${self.cost:.4f}/${self.limit:.2f}"
