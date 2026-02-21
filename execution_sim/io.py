from __future__ import annotations
from dataclasses import asdict
from typing import Any, Dict, Optional
import os
import pandas as pd
try:
    import tomllib  
except Exception: 
    import tomli as tomllib  # type: ignore
from .types import MarketConfig, Order, ImpactConfig


def load_toml(path: str) -> Dict[str, Any]:
    with open(path, "rb") as f:
        return tomllib.load(f)

def load_config(path: str) -> tuple[MarketConfig, Order, ImpactConfig, Dict[str, Any]]:
    cfg = load_toml(path)
    m = cfg["market"]
    o = cfg["order"]
    im = cfg["impact"]
    market = MarketConfig(
        dt_seconds=int(m["dt_seconds"]),
        horizon_minutes=int(m["horizon_minutes"]),
        s0=float(m["s0"]),
        annual_vol=float(m["annual_vol"]),
        spread_bps=float(m["spread_bps"]),
        avg_bar_volume=float(m["avg_bar_volume"]),
        volume_profile=str(m["volume_profile"]),
        seed=int(m["seed"]),
    )
    order = Order(
        side=str(o["side"]).lower(),
        quantity=float(o["quantity"]),
        start_bar=int(o["start_bar"]),
        end_bar=int(o["end_bar"]),
    )
    impact = ImpactConfig(
        temporary_bps=float(im["temporary_bps"]),
        permanent_bps=float(im["permanent_bps"]),
        noise_bps=float(im["noise_bps"]),
    )
    # return raw too (e.g. strategy params)
    return market, order, impact, cfg

def load_market_csv(path: str) -> pd.DataFrame:
    """
    Expected columns (min):
      - timestamp: ISO string or anything pandas can parse
      - mid: mid price (float)
      - volume: traded volume during the bar (float, in shares or contracts)

    Optional:
      - spread_bps: per-bar spread (float bps). If absent, config spread is used.
    """
    df = pd.read_csv(path)
    if "timestamp" in df.columns:
        df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
    required = {"mid", "volume"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"CSV missing required columns: {sorted(missing)}")
    return df
