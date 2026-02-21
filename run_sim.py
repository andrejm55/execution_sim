from __future__ import annotations
import argparse
import json
import pandas as pd
import csv
import os
from datetime import datetime, timezone
from execution_sim.io import load_config, load_market_csv
from execution_sim.market import generate_synthetic_market
from execution_sim.impact_models import LinearImpactModel
from execution_sim.simulator import ExecutionSimulator
from execution_sim.strategies import TWAP, VWAP, POV


def write_summary_to_csv(summary: dict, csv_path: str = "results/execution_summary.csv") -> None:
    os.makedirs(os.path.dirname(csv_path), exist_ok=True)

    file_exists = os.path.isfile(csv_path)

    row = dict(summary)
    row["timestamp_utc"] = datetime.now(timezone.utc).isoformat()
    row["run_id"] = f'{row.get("strategy","")}_{int(datetime.now(timezone.utc).timestamp())}'

    fieldnames = ["timestamp_utc", "run_id"] + list(summary.keys())

    with open(csv_path, mode="a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if not file_exists:
            writer.writeheader()
        writer.writerow(row)


def make_strategy(cfg_raw: dict, name: str):
    name = name.lower()
    if name == "twap":
        return TWAP()
    if name == "vwap":
        return VWAP()
    if name == "pov":
        p = float(cfg_raw.get("strategy", {}).get("pov", {}).get("participation", 0.10))
        return POV(participation=p)
    raise ValueError("strategy must be one of: twap, vwap, pov")


def main():
    ap = argparse.ArgumentParser(description="Run a single execution simulation.")
    ap.add_argument("--config", default="config.toml", help="Path to TOML config.")
    ap.add_argument("--strategy", default="twap", help="twap|vwap|pov")
    ap.add_argument("--market_csv", default=None, help="Optional CSV for market (mid, volume, timestamp).")
    ap.add_argument("--out", default=None, help="Optional path to write fills CSV.")
    args = ap.parse_args()

    market_cfg, order, impact_cfg, raw = load_config(args.config)
    if args.market_csv:
        market = load_market_csv(args.market_csv)
    else:
        market = generate_synthetic_market(market_cfg)

    impact = LinearImpactModel(impact_cfg)
    sim = ExecutionSimulator(impact=impact, seed=market_cfg.seed + 100)
    strat = make_strategy(raw, args.strategy)

    res = sim.run(market=market, order=order, strategy=strat)
    print(json.dumps(res.summary, indent=2))

    write_summary_to_csv(res.summary)

    if args.out:
        res.fills.to_csv(args.out, index=False)
        print(f"Wrote fills to {args.out}")

if __name__ == "__main__":
    main()
