from __future__ import annotations
from dataclasses import dataclass
from typing import Protocol, Optional
import numpy as np
import pandas as pd
from .types import Order

class Strategy(Protocol):
    name: str
    def child_quantity(self, *, t: int, market: pd.DataFrame, order: Order, remaining: float) -> float: ...

@dataclass(frozen=True)
class TWAP:
    name: str = "TWAP"

    def child_quantity(self, *, t: int, market: pd.DataFrame, order: Order, remaining: float) -> float:
        n = max(order.end_bar - max(t, order.start_bar), 1)
        q = remaining / n
        return float(max(0.0, q))

@dataclass(frozen=True)
class VWAP:
    name: str = "VWAP"

    def child_quantity(self, *, t: int, market: pd.DataFrame, order: Order, remaining: float) -> float:
        start = max(t, order.start_bar)
        end = order.end_bar
        future_vol = market.loc[start:end-1, "volume"].to_numpy()
        total_future = float(future_vol.sum())
        if total_future <= 0:
            n = max(end - start, 1)
            return float(remaining / n)
        weight = float(market.loc[t, "volume"]) / total_future
        q = remaining * weight
        return float(max(0.0, q))

@dataclass(frozen=True)
class POV:
    participation: float = 0.1
    name: str = "POV"

    def child_quantity(self, *, t: int, market: pd.DataFrame, order: Order, remaining: float) -> float:
        bar_vol = float(market.loc[t, "volume"])
        q = self.participation * bar_vol
        return float(max(0.0, min(q, remaining)))
