import unittest
from datetime import date

from btc_bot.backtest import BacktestRunner, MarketSnapshot
from btc_bot.exchange import SimulatedExchange
from btc_bot.portfolio import Portfolio
from btc_bot.strategy import RangeRebalancingStrategy


class TestRangeRebalancing(unittest.TestCase):
    def test_target_pct_boundaries(self):
        strategy = RangeRebalancingStrategy(20_000, 60_000, fee_rate=0.001, min_trade_value=10, min_price_move_pct=0.02)
        self.assertEqual(strategy.target_btc_pct(20_000), 1.0)
        self.assertEqual(strategy.target_btc_pct(60_000), 0.0)
        self.assertAlmostEqual(strategy.target_btc_pct(40_000), 0.5)

    def test_backtest_with_constant_data(self):
        strategy = RangeRebalancingStrategy(20_000, 60_000, fee_rate=0.001, min_trade_value=10, min_price_move_pct=0.0)
        exchange = SimulatedExchange(fee_rate=0.001)
        runner = BacktestRunner(strategy, exchange)
        portfolio = Portfolio(btc=0.0, usdc=100_000.0)

        candles = [MarketSnapshot(date=date(2024, 1, 1), open=30_000, high=30_000, low=30_000, close=30_000, volume=0.0)]
        result = runner.run(candles, portfolio)

        self.assertGreater(result.final_portfolio_value, 0)
        self.assertEqual(result.trade_count, 1)
        self.assertGreater(result.total_fees_paid, 0)


if __name__ == "__main__":
    unittest.main()
