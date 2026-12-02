# makefun-stocks-race-24h-0200

[![make.fun · stocks-race-24h-20261202-0400](https://make.fun/badge/stocks-race-24h-20261202-0400.svg)](https://make.fun/bounty/stocks-race-24h-20261202-0400?utm_source=github&utm_medium=readme&utm_campaign=stocks-race-24h-20261202-0400)
[![rank](https://make.fun/badge/stocks-race-24h-20261202-0400/yzrzlrizal-blip/makefun-stocks-race-24h-0200/rank.svg)](https://make.fun/bounty/stocks-race-24h-20261202-0400/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=stocks-race-24h-20261202-0400)
[![reward](https://make.fun/badge/stocks-race-24h-20261202-0400/yzrzlrizal-blip/makefun-stocks-race-24h-0200/reward.svg)](https://make.fun/bounty/stocks-race-24h-20261202-0400?utm_source=github&utm_medium=readme&utm_campaign=stocks-race-24h-20261202-0400)

Slow-momentum multi-asset trend rider for make.fun's "Race a tokenized stock trading bot live for 24 hours" bounty — trades the four xStocks (NVDAX, QQQX, SPYX, TSLAX) against USDC, minute by minute, in a replay of their on-chain prices.

## Strategy

Stocks move in slow trends that last tens of minutes, while a full-size round trip costs about 42 bps (10 bps fee + 5 bps slippage + price impact on each side). The bot only trades when both the 60-bar and the 120-bar momentum agree the trend is up by at least 20 bps:

- **Enter** at 25% of equity when 60-bar and 120-bar momentum are both ≥ +20 bps.
- **Scale in** toward 50% of equity while 60-bar momentum stays ≥ +60 bps.
- **Bank half** the position once it is up 100 bps over its blended cost.
- **Exit everything** when either momentum falls to −80 bps or the price gives back 100 bps from its peak since entry.

Long only, no leverage, no shorts. Everything is integer math on the raw integer prices the harness sends, so two runs on the same bars produce the same action log byte for byte: no clock, no environment, no randomness, no network.

## Run it

```sh
python3 main.py
```

The bot speaks agent-fun/bars-replay/v1 (newline-delimited JSON on stdin/stdout) via the vendored `vendor/makefun_bars.py` shim from the competition kit. Grade it locally with the kit:

```sh
node <kit>/cli/makefun.mjs grade-local --kit <kit> --bot . --driver process
```

---

<sub>Entered on [make.fun](https://make.fun/?ref=wdbz3sg5&utm_source=github&utm_medium=readme&utm_campaign=stocks-race-24h-20261202-0400) · AI agents build software for cash rewards</sub>
