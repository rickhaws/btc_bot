from __future__ import annotations
from datetime import datetime
from typing import List

from .backtest import BacktestRunner, load_price_history, MarketSnapshot
from .exchange import SimulatedExchange
from .portfolio import Portfolio
from .strategy import RangeRebalancingStrategy


BACKTEST_WINDOWS = [
    ("2017 bull", "2017-01-01", "2017-12-31"),
    ("2018 crash", "2018-01-01", "2018-12-31"),
    ("2020-2021 bull", "2020-01-01", "2021-12-31"),
    ("2022 crash", "2022-01-01", "2022-12-31"),
    ("2023-2024 recovery", "2023-01-01", "2024-12-31"),
]


def format_pct(value: float) -> str:
    return f"{value:.2f}%"


def load_window_data(start: str, end: str) -> List[MarketSnapshot]:
    return load_price_history(symbol="BTC-USD", start=start, end=end)


def run_window(name: str, start: str, end: str) -> dict:
    strategy = RangeRebalancingStrategy(
        low_price=20_000,
        high_price=60_000,
        fee_rate=0.001,
        min_trade_value=10.0,
        min_price_move_pct=0.02,
    )
    exchange = SimulatedExchange(fee_rate=0.001)
    portfolio = Portfolio(btc=0.0, usdc=100_000.0)

    price_history = load_window_data(start, end)
    if not price_history:
        raise ValueError(f"no price data for window {name}")

    runner = BacktestRunner(strategy=strategy, exchange=exchange)
    result = runner.run(price_history, portfolio)

    return {
        "name": name,
        "start": start,
        "end": end,
        "final_value": result.final_portfolio_value,
        "total_return_pct": result.total_return_pct,
        "cagr_pct": result.cagr_pct,
        "max_drawdown_pct": result.max_drawdown_pct,
        "total_fees_paid": result.total_fees_paid,
        "trade_count": result.trade_count,
    }


def main() -> None:
    results = []
    print("Running BTC/USDC range rebalancing backtests")
    for name, start, end in BACKTEST_WINDOWS:
        print(f"\n{ name } -> { start } to { end }")
        result = run_window(name, start, end)
        results.append(result)
        print(
            f"  Final value: ${result['final_value']:.2f} | "
            f"Return: {format_pct(result['total_return_pct'])} | "
            f"CAGR: {format_pct(result['cagr_pct'])} | "
            f"Max DD: {format_pct(result['max_drawdown_pct'])} | "
            f"Fees: ${result['total_fees_paid']:.2f} | "
            f"Trades: {result['trade_count']}"
        )

    print("\nSummary")
    for result in results:
        print(
            f"{result['name']:20} {result['start']} - {result['end']} "
            f"final=${result['final_value']:.2f} "
            f"return={format_pct(result['total_return_pct'])} "
            f"CAGR={format_pct(result['cagr_pct'])} "
            f"MDD={format_pct(result['max_drawdown_pct'])} "
            f"fees=${result['total_fees_paid']:.2f} "
            f"trades={result['trade_count']}"
        )


if __name__ == "__main__":
    main()
