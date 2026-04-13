from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class StrategyDecision:
    target_btc_pct: float
    current_btc_value: float
    target_btc_value: float
    delta_asset_value: float
    estimated_fee: float
    trade_value: float
    trade_quantity: float
    side: str
    should_trade: bool
    reason: str


class RangeRebalancingStrategy:
    def __init__(
        self,
        low_price: float,
        high_price: float,
        fee_rate: float,
        min_trade_value: float,
        min_price_move_pct: float,
    ):
        if low_price >= high_price:
            raise ValueError("low_price must be less than high_price")
        self.low_price = low_price
        self.high_price = high_price
        self.fee_rate = fee_rate
        self.min_trade_value = min_trade_value
        self.min_price_move_pct = min_price_move_pct

    def target_btc_pct(self, price: float) -> float:
        if price <= self.low_price:
            return 1.0
        if price >= self.high_price:
            return 0.0
        return (self.high_price - price) / (self.high_price - self.low_price)

    def evaluate(
        self,
        price: float,
        current_btc_value: float,
        portfolio_value: float,
        last_trade_price: Optional[float],
    ) -> StrategyDecision:
        target_pct = self.target_btc_pct(price)
        target_btc_value = portfolio_value * target_pct
        delta_asset_value = target_btc_value - current_btc_value
        estimated_fee = abs(delta_asset_value) * self.fee_rate
        trade_value = abs(delta_asset_value)
        should_trade = True
        reason = "trade conditions met"

        if trade_value < self.min_trade_value:
            should_trade = False
            reason = "delta below min_trade_value"
        elif last_trade_price is not None:
            price_move = abs(price - last_trade_price) / last_trade_price
            if price_move < self.min_price_move_pct:
                should_trade = False
                reason = "price move below threshold"
        if should_trade and trade_value <= 2 * estimated_fee:
            should_trade = False
            reason = "trade too small after fees"

        if delta_asset_value > 0:
            side = "buy"
            trade_quantity = delta_asset_value / price
        elif delta_asset_value < 0:
            side = "sell"
            trade_quantity = abs(delta_asset_value) / price
        else:
            side = "hold"
            trade_quantity = 0.0
            should_trade = False
            reason = "target allocation already met"

        return StrategyDecision(
            target_btc_pct=target_pct,
            current_btc_value=current_btc_value,
            target_btc_value=target_btc_value,
            delta_asset_value=delta_asset_value,
            estimated_fee=estimated_fee,
            trade_value=trade_value,
            trade_quantity=trade_quantity,
            side=side,
            should_trade=should_trade,
            reason=reason,
        )
