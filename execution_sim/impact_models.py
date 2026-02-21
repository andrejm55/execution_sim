from __future__ import annotations
from dataclasses import dataclass
import numpy as np
import pandas as pd
from .types import ImpactConfig, Order

@dataclass(frozen=True)
class LinearImpactModel:
    """
    Almgren-Chriss inspired linear impact model.

    Execution price are modelled as:
      exec = mid + sign * (spread/2 + temp_impact + noise)
    and the mid is updated for permanent impact:
      mid_{t+} = mid_t + sign * perm_impact

    temp_impact_bps and perm_impact_bps are applied as:
      impact_bps = coeff_bps * (q / max(volume, eps))

    where q is the child order size in shares and volume is bar volume in shares.
    """
    cfg: ImpactConfig
    eps_volume: float = 1e-9

    def temp_impact_bps(self, q: float, bar_volume: float) -> float:
        frac = q / max(bar_volume, self.eps_volume)
        return self.cfg.temporary_bps * frac

    def perm_impact_bps(self, q: float, bar_volume: float) -> float:
        frac = q / max(bar_volume, self.eps_volume)
        return self.cfg.permanent_bps * frac

    def execute_child(
        self,
        *,
        order: Order,
        market_row: pd.Series,
        q_child: float,
        rng: np.random.Generator,
        mid_after_perm: float,
    ) -> tuple[float, float]:
        """
        Returns (execution_price, mid_after_perm_updated).

        mid_after_perm is the mid price that already includes any permanent impact from earlier fills.
        """
        sign = order.sign()
        spread_half_bps = float(market_row.get("spread_bps", 0.0)) / 2.0

        temp_bps = self.temp_impact_bps(q_child, float(market_row["volume"]))
        perm_bps = self.perm_impact_bps(q_child, float(market_row["volume"]))
        noise_bps = rng.normal(loc=0.0, scale=self.cfg.noise_bps)

        # bps to price shift (approximately; for small bps)
        exec_price = mid_after_perm * (1.0 + sign * (spread_half_bps + temp_bps + noise_bps) / 1e4)

        # permanent impact updates mid going forward
        mid_after = mid_after_perm * (1.0 + sign * perm_bps / 1e4)
        return float(exec_price), float(mid_after)
