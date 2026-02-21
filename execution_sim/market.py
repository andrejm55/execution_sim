from __future__ import annotations
import numpy as np
import pandas as pd
from .types import MarketConfig

def _u_shape_weights(n: int) -> np.ndarray:
    # Simple U-shaped intraday profile: high at open/close, lower mid-session
    x = np.linspace(-1, 1, n)
    w = 0.6 + 0.8 * (x**2)   # min 0.6, max 1.4
    return w / w.mean()

def generate_synthetic_market(cfg: MarketConfig) -> pd.DataFrame:
    """
    Generates a minute-bar-like market dataframe with columns:
      - t: bar index
      - mid: simulated mid price
      - volume: simulated bar volume
      - spread_bps: constant spread (bps) from cfg
    """
    rng = np.random.default_rng(cfg.seed)
    n = int(cfg.horizon_minutes * 60 / cfg.dt_seconds)

    # Convert annual vol to per-step vol (assumes 252*6.5h trading not enforced here)
    # keeping it simple - use 252 trading days and 390 minutes/day as common equity convention.
    minutes_per_year = 252 * 390
    dt_minutes = cfg.dt_seconds / 60.0
    step_vol = cfg.annual_vol / np.sqrt(minutes_per_year / dt_minutes)

    # log returns
    rets = rng.normal(loc=0.0, scale=step_vol, size=n)
    logp = np.log(cfg.s0) + np.cumsum(rets)
    mid = np.exp(logp)

    if cfg.volume_profile.lower() == "u_shape":
        weights = _u_shape_weights(n)
    elif cfg.volume_profile.lower() == "flat":
        weights = np.ones(n)
    else:
        raise ValueError("volume_profile must be 'u_shape' or 'flat'")

    # volume with some randomness around profile
    vol_noise = rng.lognormal(mean=0.0, sigma=0.25, size=n)
    volume = cfg.avg_bar_volume * weights * vol_noise

    df = pd.DataFrame(
        {
            "t": np.arange(n),
            "mid": mid,
            "volume": volume,
            "spread_bps": np.full(n, cfg.spread_bps, dtype=float),
        }
    )
    return df
