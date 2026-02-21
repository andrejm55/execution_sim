from execution_sim.market import generate_synthetic_market
from execution_sim.types import MarketConfig, Order
from execution_sim.impact_models import LinearImpactModel
from execution_sim.simulator import ExecutionSimulator
from execution_sim.strategies import TWAP
from execution_sim.types import ImpactConfig

def test_basic_run():
    mcfg = MarketConfig(dt_seconds=60, horizon_minutes=30, s0=100, annual_vol=0.2, spread_bps=2.0,
                        avg_bar_volume=50000, volume_profile="flat", seed=1)
    market = generate_synthetic_market(mcfg)
    order = Order(side="buy", quantity=10000, start_bar=0, end_bar=len(market))
    impact = LinearImpactModel(ImpactConfig(temporary_bps=10, permanent_bps=2, noise_bps=0.0))
    sim = ExecutionSimulator(impact=impact, seed=2)
    res = sim.run(market=market, order=order, strategy=TWAP())
    assert res.summary["qty_filled"] == 10000
