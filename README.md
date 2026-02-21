execution_sim

This is an execution cost and slippage modelling project.

You can:
- simulate order execution under a simple Almgren–Chriss style linear impact model,
- compare TWAP vs VWAP vs POV,
- evaluate realised vs modelled costs across regimes (volatility, liquidity, order size).

Quick start

1) Create a virtual environment and install
```bash
python -m venv .venv
source .venv/bin/activate 

pip install -r requirements.txt
```

2) Run a single simulation (synthetic market)
```bash
python run_sim.py --config config.toml --strategy twap
python run_sim.py --config config.toml --strategy vwap
python run_sim.py --config config.toml --strategy pov
```

3) Use the notebook
Open: `notebooks/experiments.ipynb`

It shows:
- single-path walkthrough plots (inventory, child orders, execution vs mid),
- Monte Carlo distributions (histograms, CDF),
- parameter sweeps (vol, liquidity, order size, POV participation),
- modelled vs realised cost comparison.

Data format (if you want to use real data)

Provide a CSV with at least these columns:

| column | type | meaning |
|---|---:|---|
| timestamp | string/datetime | optional but recommended |
| mid | float | mid price per bar |
| volume | float | bar volume in shares/contracts |
| spread_bps | float | optional per-bar spread (bps). If missing, config spread is used. |

Example file: `data/sample_minute_bars.csv`

Run with:
```bash
python run_sim.py --config config.toml --strategy twap --market_csv data/sample_minute_bars.csv
```

Where to change parameters

Edit `config.toml`:
- `[market]` for horizon, volatility, volume profile, spread, seed
- `[order]` for side, total quantity, start/end bars
- `[impact]` for temporary/permanent impact coefficients and execution noise
- `[strategy.pov]` for participation rate

Project structure

- `execution_sim/market.py`: synthetic market generator (price + volume profile)
- `execution_sim/strategies.py`: TWAP / VWAP / POV child-order schedulers
- `execution_sim/impact_models.py`: linear temporary + permanent impact
- `execution_sim/simulator.py`: ties market + strategy + impact into fills + summary metrics
- `execution_sim/metrics.py`: implementation shortfall, VWAP slippage, cost breakdown
- `execution_sim/io.py`: TOML config loading + CSV market loading
- `run_sim.py`: simple CLI entry point
- `notebooks/experiments.ipynb`: the research-style experiments notebook