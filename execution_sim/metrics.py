from __future__ import annotations
import numpy as np
import pandas as pd
from .types import Order


def implementation_shortfall_bps(fills: pd.DataFrame, arrival_price: float, side: str) -> float:
    sign = 1 if side == "buy" else -1
    # IS = sign * (avg_exec - arrival) / arrival
    qty = fills["q"].sum()
    if qty <= 0:
        return float("nan")
    vwap_exec = (fills["q"] * fills["exec_price"]).sum() / qty
    is_frac = sign * (vwap_exec - arrival_price) / arrival_price
    return float(is_frac * 1e4)

def vwap_market_price(market: pd.DataFrame, start: int, end: int) -> float:
    sub = market.iloc[start:end]
    tot = sub["volume"].sum()
    if tot <= 0:
        return float("nan")
    return float((sub["mid"] * sub["volume"]).sum() / tot)

def vwap_slippage_bps(fills: pd.DataFrame, market_vwap: float, side: str) -> float:
    sign = 1 if side == "buy" else -1
    qty = fills["q"].sum()
    if qty <= 0 or not np.isfinite(market_vwap):
        return float("nan")
    vwap_exec = (fills["q"] * fills["exec_price"]).sum() / qty
    slip = sign * (vwap_exec - market_vwap) / market_vwap
    return float(slip * 1e4)

def cost_breakdown(fills: pd.DataFrame) -> dict:
    #columns produced by the simulator: spread_bps, temp_bps, perm_bps, noise_bps (signed)
    cols = ["spread_cost", "temp_cost", "perm_cost", "noise_cost"]
    out = {}
    for c in cols:
        out[c] = float(fills[c].sum())
    out["total_cost"] = float(sum(out.values()))
    return out
