"""Slow-momentum multi-asset trend rider for the tokenized-stocks 24h race.

Trades the four xStocks (NVDAX, QQQX, SPYX, TSLAX) against USDC on the
agent-fun/bars-replay/v1 protocol, one minute bar at a time.

Idea: stocks move in slow trends that last tens of minutes, while a full-size
round trip costs about 42 bps (10 bps fee + 5 bps slippage + price impact on
each side). So the bot only trades when both the 60-bar and the 120-bar
momentum agree the trend is up by at least 20 bps, enters at a quarter of
equity, scales in toward half of equity while the trend strengthens, banks
half the position once it is up 100 bps over its blended cost, and exits
everything when momentum turns down or the price gives back 100 bps from
its peak since entry. Long only, no leverage, no shorts.

Everything is integer math on the raw integer prices the harness sends, so
two runs on the same bars produce the same action log byte for byte: no
clock, no environment, no randomness, no network.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))

import makefun_bars

BPS = 10_000

# Strategy knobs, tuned on the kit's dev window (see README).
ENTRY_BPS = 25          # 60-bar and 120-bar momentum must both clear this to enter
ADD_BPS = 60            # momentum at which a holding position is scaled in
EXIT_MOM_BPS = -80      # momentum at or below this exits the whole position
TRAIL_BPS = 100         # give-back from the peak close since entry that exits
TAKE_BPS = 80           # gain over blended cost at which half the position is banked
TARGET_WEIGHT_BPS = 2500  # first entry takes this share of equity
MAX_WEIGHT_BPS = 5000     # no position ever grows past this share of equity
HISTORY_BARS = 121      # closes kept per symbol (120-bar momentum needs 121)
MIN_NOTIONAL = 1_000_000  # 1 USDC, the smallest buy the replay accepts
TAKE_MIN_VALUE = 2 * MIN_NOTIONAL  # only bank half when the position is worth this
MAX_SLIPPAGE_BPS = 200  # a fill may move at most 2% from the latest close

SYMBOLS = ("NVDAX", "QQQX", "SPYX", "TSLAX")

# Per-symbol close history (raw integer closes, oldest first) and the highest
# close seen since the current position was opened.
closes = {sym: [] for sym in SYMBOLS}
peaks = {}


def momentum_bps(history, lag):
    """(close now / close `lag` bars ago - 1) in basis points, integer math."""
    now = history[-1]
    ref = history[-1 - lag]
    return (now - ref) * BPS // ref


def on_batch(state, batch):
    """Decide this minute's orders from the bars that just closed."""
    if state.warming_up:
        return []
    for bar in batch.get("bars", []):
        sym = bar["symbol"]
        if sym in closes:
            closes[sym].append(int(bar["c"]))
    orders = []
    cash_left = state.cash
    for sym in SYMBOLS:
        hist = closes[sym]
        if len(hist) <= 120:
            continue
        close = hist[-1]
        m60 = momentum_bps(hist, 60)
        m120 = momentum_bps(hist, 120)
        held = state.positions.get(sym)
        if held is None:
            peaks.pop(sym, None)
            if m60 >= ENTRY_BPS and m120 >= ENTRY_BPS:
                spend = min(state.equity * TARGET_WEIGHT_BPS // BPS, cash_left)
                if spend >= MIN_NOTIONAL:
                    orders.append({
                        "side": "buy",
                        "symbol": sym,
                        "notional_quote_units": spend,
                        "max_slippage_bps": MAX_SLIPPAGE_BPS,
                    })
                    cash_left -= spend
                    peaks[sym] = close
            continue
        if close > peaks.get(sym, 0):
            peaks[sym] = close
        value = state.value(sym, held.qty)
        gain_bps = (value - held.cost) * BPS // held.cost if held.cost > 0 else 0
        peak = peaks.get(sym, close)
        trail_bps = (peak - close) * BPS // peak if peak > 0 else 0
        if gain_bps >= TAKE_BPS and value >= TAKE_MIN_VALUE:
            qty = held.qty // 2
            if qty > 0 and state.value(sym, qty) >= MIN_NOTIONAL:
                orders.append({
                    "side": "sell",
                    "symbol": sym,
                    "qty": qty,
                    "max_slippage_bps": MAX_SLIPPAGE_BPS,
                })
        elif m60 <= EXIT_MOM_BPS or m120 <= EXIT_MOM_BPS or trail_bps >= TRAIL_BPS:
            orders.append({
                "side": "sell",
                "symbol": sym,
                "qty": held.qty,
                "max_slippage_bps": MAX_SLIPPAGE_BPS,
            })
            peaks.pop(sym, None)
        elif m60 >= ADD_BPS:
            room = state.equity * MAX_WEIGHT_BPS // BPS - value
            spend = min(room, cash_left)
            if spend >= MIN_NOTIONAL:
                orders.append({
                    "side": "buy",
                    "symbol": sym,
                    "notional_quote_units": spend,
                    "max_slippage_bps": MAX_SLIPPAGE_BPS,
                })
                cash_left -= spend
    return orders


makefun_bars.run(on_batch)
