from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class Trade:
    side: str
    quantity: float
    price: float
    notional: float
    fee: float


class Exchange(ABC):
    @abstractmethod
    def execute_market_order(self, side: str, quantity: float, price: float) -> Trade:
        raise NotImplementedError

    @abstractmethod
    def estimate_fee(self, notional: float) -> float:
        raise NotImplementedError


class SimulatedExchange(Exchange):
    def __init__(self, fee_rate: float):
        self.fee_rate = fee_rate

    def estimate_fee(self, notional: float) -> float:
        return abs(notional) * self.fee_rate

    def execute_market_order(self, side: str, quantity: float, price: float) -> Trade:
        notional = quantity * price
        fee = self.estimate_fee(notional)
        return Trade(side=side, quantity=quantity, price=price, notional=notional, fee=fee)


class KrakenExchange(Exchange):
    def __init__(self, api_key: str, api_secret: str, fee_rate: float):
        self.api_key = api_key
        self.api_secret = api_secret
        self.fee_rate = fee_rate

    def estimate_fee(self, notional: float) -> float:
        return abs(notional) * self.fee_rate

    def execute_market_order(self, side: str, quantity: float, price: float) -> Trade:
        raise NotImplementedError(
            "KrakenExchange is a placeholder for live integration. Use the same strategy logic with a live adapter."
        )
