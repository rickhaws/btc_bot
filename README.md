# BTC/USDC Range Rebalancer

Clean Python architecture for a BTC/USDC linear range rebalancing strategy with simulation-first backtesting.

## Design

- `btc_bot.strategy`: Strategy logic and decision rules.
- `btc_bot.portfolio`: Portfolio accounting and position updates.
- `btc_bot.exchange`: Exchange interface plus simulation execution.
- `btc_bot.backtest`: Backtest runner, metrics, and historical data loading.
- `btc_bot.run_batch`: Batch evaluator for historical windows.

## Installation

```bash
python -m pip install -r requirements.txt
```

## Run batch backtests

```bash
python -m btc_bot.run_batch
```

## Strategy parameters

- Pair: BTC/USDC
- Resolution: daily close
- Range: `L = 20_000`, `H = 60_000`
- Allocation: linear from 100% BTC at `L` to 0% BTC at `H`
- Fees: percentage of trade notional
- Filters: minimum trade value, minimum price move, minimum fee cover

## Historical windows

- 2017 bull
- 2018 crash
- 2020–2021 bull
- 2022 crash
- 2023–2024 recovery

## Live integration

`btc_bot.exchange.Exchange` is the core interface. `RangeRebalancingStrategy` is independent of execution; the same strategy can be used in a live Kraken adapter with no change to strategy logic.
