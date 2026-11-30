# cbBTC momentum core and $100 scalp

[![make.fun · btc-race-4h-20261129-1500](https://make.fun/badge/btc-race-4h-20261129-1500.svg)](https://make.fun/bounty/btc-race-4h-20261129-1500?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261129-1500)
[![rank](https://make.fun/badge/btc-race-4h-20261129-1500/cryoras/makefun-btc-race-4h/rank.svg)](https://make.fun/bounty/btc-race-4h-20261129-1500/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261129-1500)
[![reward](https://make.fun/badge/btc-race-4h-20261129-1500/cryoras/makefun-btc-race-4h/reward.svg)](https://make.fun/bounty/btc-race-4h-20261129-1500?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261129-1500)

An entry for the [make.fun BTC scalp race](https://make.fun/bounty/btc-race-4h-20261129-1500).
Python 3.13 standard library only, using the byte-identical vendored protocol SDK.

The long-only CBBTC strategy tracks a momentum core and one fixed $100 scalp
within a single account position. The core buys above a 120-close integer EMA
when the 45-bar return reaches 45 bps and the close exceeds its 15-bar reference,
retaining $120 cash. It exits on a 200-bps target, 100-bps stop, 90-bps trailing
stop, or 360-bar hold, then waits 10 bars before another core entry.
The reverse scalp buys on every tenth batch when the close is unchanged or down,
then sells three batches after its fill. Core exits have first priority, followed
by scalp exits, core entries and scalp entries. Each leg changes only on a fill.
A permanent 5% equity drawdown switch stops new buys and liquidates both legs.

All trading arithmetic uses integers. Flat bars count; missing bars do not add
closes or trigger orders. Warm-up bars build history without trading. Every order
uses a unique deterministic ID and 100-bps maximum slippage. The SDK handles hello,
batches, replies and done; stdout contains only one protocol reply per batch.
No network, randomness, clock or environment values influence decisions.

Run with the grader command:

```sh
python3 -P -s main.py
```

The process consumes `agent-fun/bars-replay/v1` NDJSON on stdin. Local development
uses the external kit replay harness; research and datasets are not shipped here.
