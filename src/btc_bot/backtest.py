from __future__ import annotations
from dataclasses import dataclass
from datetime import date
from typing import Iterable, List, Optional

import numpy as np
import pandas as pd

from .exchange import Exchange, SimulatedExchange
from .portfolio import Portfolio
from .strategy import RangeRebalancingStrategy, StrategyDecision


@dataclass(frozen=True)
class MarketSnapshot:
    date: date
    open: float
    high: float
    low: float
    close: float
    volume: float


@dataclass(frozen=True)
class BacktestResult:
    start_date: date
    end_date: date
    final_portfolio_value: float
    total_return_pct: float
    cagr_pct: float
    max_drawdown_pct: float
    total_fees_paid: float
    trade_count: int
    equity_curve: List[tuple[date, float]]


class BacktestRunner:
    def __init__(self, strategy: RangeRebalancingStrategy, exchange: Exchange):
        self.strategy = strategy
        self.exchange = exchange

    def run(
        self,
        candles: Iterable[MarketSnapshot],
        start_portfolio: Portfolio,
    ) -> BacktestResult:
        portfolio = Portfolio(
            btc=start_portfolio.btc,
            usdc=start_portfolio.usdc,
            fees_paid=start_portfolio.fees_paid,
            trade_count=start_portfolio.trade_count,
        )

        equity_curve: List[tuple[date, float]] = []
        last_trade_price: Optional[float] = None
        snapshot_list = list(candles)
        if not snapshot_list:
            raise ValueError("no candles provided")

        start_date = snapshot_list[0].date
        end_date = snapshot_list[-1].date
        initial_value = portfolio.value(snapshot_list[0].close)

        for snapshot in snapshot_list:
            price = snapshot.close
            current_btc_value = portfolio.current_btc_value(price)
            portfolio_value = portfolio.value(price)

            decision = self.strategy.evaluate(
                price=price,
                current_btc_value=current_btc_value,
                portfolio_value=portfolio_value,
                last_trade_price=last_trade_price,
            )

            if decision.should_trade:
                if self._can_execute(portfolio, decision, price):
                    trade = self.exchange.execute_market_order(
                        side=decision.side,
                        quantity=decision.trade_quantity,
                        price=price,
                    )
                    portfolio.apply_trade(
                        side=trade.side,
                        quantity=trade.quantity,
                        price=trade.price,
                        fee=trade.fee,
                    )
                    last_trade_price = price
                else:
                    decision_reason = "insufficient balance"
                    if last_trade_price is None:
                        last_trade_price = price
                    # Logically, if execution fails, skip the trade but keep last_trade_price unchanged.
            equity_curve.append((snapshot.date, portfolio.value(price)))

        final_value = portfolio.value(snapshot_list[-1].close)
        total_return_pct = (final_value / initial_value - 1.0) * 100.0
        cagr_pct = self._annualized_return(initial_value, final_value, start_date, end_date) * 100.0
        max_drawdown_pct = self._max_drawdown([value for _, value in equity_curve]) * 100.0

        return BacktestResult(
            start_date=start_date,
            end_date=end_date,
            final_portfolio_value=final_value,
            total_return_pct=total_return_pct,
            cagr_pct=cagr_pct,
            max_drawdown_pct=max_drawdown_pct,
            total_fees_paid=portfolio.fees_paid,
            trade_count=portfolio.trade_count,
            equity_curve=equity_curve,
        )

    def _can_execute(self, portfolio: Portfolio, decision: StrategyDecision, price: float) -> bool:
        if decision.side == "buy":
            required = decision.trade_quantity * price + decision.estimated_fee
            return required <= portfolio.usdc + 1e-9
        if decision.side == "sell":
            return decision.trade_quantity <= portfolio.btc + 1e-9
        return False

    @staticmethod
    def _annualized_return(initial_value: float, final_value: float, start_date: date, end_date: date) -> float:
        days = max((end_date - start_date).days, 1)
        return (final_value / initial_value) ** (365.0 / days) - 1.0

    @staticmethod
    def _max_drawdown(values: List[float]) -> float:
        values_array = np.array(values, dtype=float)
        peak = np.maximum.accumulate(values_array)
        drawdowns = (peak - values_array) / peak
        return float(np.max(drawdowns)) if values_array.size else 0.0


def load_price_history(
    symbol: str = "BTC-USD",
    start: Optional[str] = None,
    end: Optional[str] = None,
) -> List[MarketSnapshot]:
    raw = pd.DataFrame()
    raw = pd.read_csv(symbol) if symbol.endswith(".csv") else pd.DataFrame()
    if raw.empty:
        try:
            import yfinance as yf
        except ImportError as exc:
            raise ImportError(
                "yfinance is required to fetch historical price data from the internet. "
                "Install it with `pip install yfinance` or provide a local CSV path."
            ) from exc
        raw = yf.download(symbol, start=start, end=end, interval="1d", progress=False)
    if raw.empty:
        raise ValueError(f"no price data loaded for {symbol}")

    if hasattr(raw.columns, "nlevels") and raw.columns.nlevels > 1:
        raw.columns = raw.columns.get_level_values(0)

    raw = raw.rename(columns={
        "Open": "open",
        "High": "high",
        "Low": "low",
        "Close": "close",
        "Volume": "volume",
    })
    raw = raw.reset_index()
    if raw.columns.duplicated().any():
        raw = raw.loc[:, ~raw.columns.duplicated()]

    if "Date" in raw.columns:
        raw["Date"] = pd.to_datetime(raw["Date"]).dt.date
    else:
        raw["Date"] = pd.to_datetime(raw.index).date

    records: List[MarketSnapshot] = []
    for _, row in raw.iterrows():
        row_date = row["Date"]
        records.append(
            MarketSnapshot(
                date=row_date,
                open=float(row["open"]),
                high=float(row["high"]),
                low=float(row["low"]),
                close=float(row["close"]),
                volume=float(row.get("volume", 0.0)),
            )
        )
    return records
