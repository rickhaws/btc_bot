from dataclasses import dataclass


@dataclass
class Portfolio:
    btc: float
    usdc: float
    fees_paid: float = 0.0
    trade_count: int = 0

    def value(self, price: float) -> float:
        return self.btc * price + self.usdc

    def current_btc_value(self, price: float) -> float:
        return self.btc * price

    def apply_trade(
        self,
        side: str,
        quantity: float,
        price: float,
        fee: float,
    ) -> None:
        if quantity <= 0:
            raise ValueError("quantity must be positive")

        notional = quantity * price
        if side == "buy":
            cost = notional + fee
            if cost > self.usdc + 1e-9:
                raise ValueError("insufficient USDC for buy")
            self.usdc -= cost
            self.btc += quantity
        elif side == "sell":
            if quantity > self.btc + 1e-9:
                raise ValueError("insufficient BTC for sell")
            self.btc -= quantity
            self.usdc += notional - fee
        else:
            raise ValueError(f"unexpected trade side: {side}")

        self.fees_paid += fee
        self.trade_count += 1
