from __future__ import annotations
from dataclasses import dataclass
from typing import Optional, Literal, Dict, Any
import pandas as pd

Side = Literal["buy", "sell"]

@dataclass(frozen=True)
class Order:
    side: Side
    quantity: float
    start_bar: int
    end_bar: int 

    def sign(self) -> int:
        return 1 if self.side == "buy" else -1

@dataclass(frozen=True)
class MarketConfig:
    dt_seconds: int
    horizon_minutes: int
    s0: float
    annual_vol: float
    spread_bps: float
    avg_bar_volume: float
    volume_profile: str
    seed: int

@dataclass(frozen=True)
class ImpactConfig:
    temporary_bps: float
    permanent_bps: float
    noise_bps: float

@dataclass
class SimResult:
    fills: pd.DataFrame
    summary: Dict[str, Any]
