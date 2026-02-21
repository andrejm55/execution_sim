from __future__ import annotations
from dataclasses import dataclass
from typing import Optional, Dict, Any
import numpy as np
import pandas as pd
from .types import Order, SimResult
from .impact_models import LinearImpactModel
from .metrics import implementation_shortfall_bps, vwap_market_price, vwap_slippage_bps, cost_breakdown

@dataclass
class ExecutionSimulator:
    impact: LinearImpactModel
    seed: int = 0

    def run(
        self,
        *,
        market: pd.DataFrame,
        order: Order,
        strategy,
    ) -> SimResult:
        rng = np.random.default_rng(self.seed)
        n = len(market)
        if order.end_bar > n:
            raise ValueError(f"order.end_bar={order.end_bar} beyond market length n={n}")

        remaining = float(order.quantity)
        fills = []

        arrival_mid = float(market.loc[order.start_bar, "mid"])
        mid_after_perm = arrival_mid

        for t in range(order.start_bar, order.end_bar):
            if remaining <= 0:
                break

            q_child = float(strategy.child_quantity(t=t, market=market, order=order, remaining=remaining))
            q_child = float(max(0.0, min(q_child, remaining)))
            if q_child <= 0:
                continue

            row = market.loc[t]

            #compute bps components for bookkeeping (signed)
            sign = order.sign()
            spread_half_bps = float(row.get("spread_bps", 0.0)) / 2.0
            temp_bps = self.impact.temp_impact_bps(q_child, float(row["volume"]))
            perm_bps = self.impact.perm_impact_bps(q_child, float(row["volume"]))
            noise_bps = float(rng.normal(loc=0.0, scale=self.impact.cfg.noise_bps))

            exec_price = mid_after_perm * (1.0 + sign * (spread_half_bps + temp_bps + noise_bps) / 1e4)
            # update mid for permanent impact going forward
            mid_after_perm = mid_after_perm * (1.0 + sign * perm_bps / 1e4)

            # cost components in price terms: sign*(exec - mid_no_perm)      meow
            # Here mid_no_perm is the mid after previous permanent moves (mid_after_perm before update),
            # which is the reference for temp/spread/noise at this step
            # We stored exec derived from that same reference, so we can decompose in bps:
            ref_mid = exec_price / (1.0 + sign * (spread_half_bps + temp_bps + noise_bps) / 1e4)
            #price costs:
            spread_cost = q_child * (sign * (ref_mid * (spread_half_bps / 1e4)))
            temp_cost = q_child * (sign * (ref_mid * (temp_bps / 1e4)))
            perm_cost = q_child * (sign * (ref_mid * (perm_bps / 1e4)))
            noise_cost = q_child * (sign * (ref_mid * (noise_bps / 1e4)))

            fills.append(
                {
                    "t": int(t),
                    "q": float(q_child),
                    "mid_ref": float(ref_mid),
                    "exec_price": float(exec_price),
                    "volume": float(row["volume"]),
                    "spread_half_bps": float(spread_half_bps),
                    "temp_bps": float(temp_bps),
                    "perm_bps": float(perm_bps),
                    "noise_bps": float(noise_bps),
                    "spread_cost": float(spread_cost),
                    "temp_cost": float(temp_cost),
                    "perm_cost": float(perm_cost),
                    "noise_cost": float(noise_cost),
                }
            )

            remaining -= q_child

        fills_df = pd.DataFrame(fills)
        if fills_df.empty:
            fills_df = pd.DataFrame(columns=["t","q","mid_ref","exec_price","volume"])

        qty_done = float(fills_df["q"].sum()) if not fills_df.empty else 0.0
        avg_exec = float((fills_df["q"] * fills_df["exec_price"]).sum() / qty_done) if qty_done > 0 else float("nan")

        market_vwap = vwap_market_price(market, order.start_bar, order.end_bar)
        is_bps = implementation_shortfall_bps(fills_df, arrival_mid, order.side)
        vwap_slip_bps = vwap_slippage_bps(fills_df, market_vwap, order.side)
        breakdown = cost_breakdown(fills_df) if not fills_df.empty else {}

        summary: Dict[str, Any] = {
            "strategy": getattr(strategy, "name", strategy.__class__.__name__),
            "side": order.side,
            "qty_target": float(order.quantity),
            "qty_filled": float(qty_done),
            "arrival_mid": float(arrival_mid),
            "avg_exec": float(avg_exec),
            "market_vwap": float(market_vwap),
            "implementation_shortfall_bps": float(is_bps),
            "vwap_slippage_bps": float(vwap_slip_bps),
            **{f"cost_{k}": v for k, v in breakdown.items()},
            "unfilled_qty": float(max(0.0, order.quantity - qty_done)),
        }

        return SimResult(fills=fills_df, summary=summary)
