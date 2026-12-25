"""Hourly Compass: four strongest needles, fourteen percent apiece.

A compass does not argue with the weather; it only reports which way the
needle has been leaning.  This bot reads the hourly bars the same way.  Once
every six bars, starting when eighteen hours of closes are finally on the
table, it asks a plain question of every symbol in the universe: where does
your latest close stand against the close eighteen hours behind it?  That
single ratio is the whole compass card.  No oscillators, no fitted curves,
nothing that can memorise the dev window and then fall apart on the seventy
two unseen bars that actually decide the prize.

The four symbols whose eighteen-hour needle points most firmly upward -- and
only those whose reading is genuinely positive, never the least-bad of a
falling field -- become the holding list.  Each is steered toward fourteen
percent of equity.  Four times fourteen is fifty-six, which deliberately
leaves a fat cash cushion of roughly forty-four percent untouched.  That
cushion is the point, not an accident: the final window is unknown, the
baseline to beat is buy-and-hold, and a bot that is fully invested in
whatever looked lively yesterday has no dry powder and no shelter when the
wind turns.  Cash here is ballast.  It earns nothing, and that is exactly
why it protects the net_pnl that is ranked: drawdown is a guardrail
(maximum twenty-five percent) as well as a wound, and ballast keeps both
the wound shallow and the guardrail far away.

Discipline on the way out matters more than enthusiasm on the way in.  A
symbol that falls off the four-name list at a rebalance is sold in full, in
that same reply, before any buy is considered.  There is no averaging down
on a name the compass has stopped pointing at, no sentimental trailing
position kept "just in case", and no partial trim that leaves dust behind
to pay fees twice.  Conversely, a name that stays on the list is only
topped up when it has drifted below ninety percent of its fourteen percent
target; small drift is left alone, because every order pays ten basis
points of fee plus modelled slippage and constant-product price impact at
the next open, and churning for a one-percent correction is a donation to
the pool.  Orders under one dollar are skipped for the same reason.

Buys are fenced three ways at once: by the cash actually in the reply
(sell proceeds from the same reply never fund a buy, so they are not
counted), by the twenty-five percent per-symbol weight cap room the shim
reports, and by the distance to the fourteen percent target itself.
max_slippage_bps is set wide open at 10000 so that a decision made on bar
k is not silently vetoed by the move into bar k+1's open; the sizing, not
the slippage veto, is this strategy's risk control.  Sells are emitted
before buys and the whole reply is trimmed to the per-bar order cap, so a
crowded rebalance sheds its exits first and lets the entries wait six
hours rather than violating the protocol.

Six hours between rebalances is a compromise between a needle that jitters
every hour and one that is read too rarely to matter.  Eighteen hours of
lookback spans most of a day without reaching back into a regime the market
has already forgotten.  Together they trade seldom -- a couple of dozen
fills across the dev window is the expectation -- which keeps the fee and
impact bill small against a ten thousand dollar stake, while still
rotating toward strength often enough to have a chance of clearing the
buy-and-hold baseline that gates the prize.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

LOOKBACK_HOURS = 18
REBALANCE_EVERY = 6
FIRST_READING_SEQ = 18
NAMES_HELD = 4
TARGET_PERCENT = 14
TOPUP_FLOOR_PERCENT = 90
WIDE_SLIPPAGE_BPS = 10000


class CompassLedger:
    """Close-price memory plus the rebalance decision for one reply."""

    def __init__(self):
        self.closes = {}

    def note_bars(self, batch):
        for bar in batch.get("bars", []):
            self.closes.setdefault(bar["symbol"], []).append(int(bar["c"]))

    def needle_readings(self):
        readings = []
        for symbol, series in self.closes.items():
            if len(series) > LOOKBACK_HOURS and series[-LOOKBACK_HOURS - 1] > 0:
                swing = series[-1] / series[-LOOKBACK_HOURS - 1] - 1.0
                readings.append((symbol, swing))
        readings.sort(key=lambda item: (-item[1], item[0]))
        return readings

    def desired_names(self):
        chosen = []
        for symbol, swing in self.needle_readings():
            if swing > 0 and len(chosen) < NAMES_HELD:
                chosen.append(symbol)
        return chosen


ledger = CompassLedger()


def on_batch(state, batch):
    ledger.note_bars(batch)
    if state.warming_up:
        return []
    seq = state.seq
    if seq < FIRST_READING_SEQ or (seq - FIRST_READING_SEQ) % REBALANCE_EVERY != 0:
        return []

    wanted = ledger.desired_names()
    wanted_set = set(wanted)
    if state.equity <= 0:
        return []
    scale = int(state.hello["capital"].get("quote_scale", 6))
    one_dollar = 10 ** scale
    # Fourteen percent is a ceiling to steer toward, never a debt: if the
    # target itself rounds under a dollar there is nothing worth ordering.
    target_value = state.equity * TARGET_PERCENT // 100
    if target_value < one_dollar:
        return []
    topup_floor = target_value * TOPUP_FLOOR_PERCENT // 100

    exits = []
    for symbol in sorted(state.positions):
        holding = state.positions[symbol]
        if symbol not in wanted_set and holding.qty > 0:
            exits.append(
                {
                    "side": "sell",
                    "symbol": symbol,
                    "qty": holding.qty,
                    "max_slippage_bps": WIDE_SLIPPAGE_BPS,
                }
            )

    entries = []
    # Sell proceeds in this same reply do not fund buys, so the only purse
    # is the cash already settled; clamp it so a negative print can never
    # turn into a negative notional further down.
    spendable = max(0, state.cash)
    for symbol in wanted:
        holding = state.positions.get(symbol)
        held_value = state.value(symbol, holding.qty) if holding else 0
        if held_value >= topup_floor:
            continue
        gap = target_value - held_value
        room = state.weight_room(symbol)
        amount = min(gap, room, spendable)
        if amount < one_dollar:
            continue
        entries.append(
            {
                "side": "buy",
                "symbol": symbol,
                "notional_quote_units": amount,
                "max_slippage_bps": WIDE_SLIPPAGE_BPS,
            }
        )
        spendable -= amount

    order_cap = int(state.hello["caps"]["max_orders_per_bar"])
    return (exits + entries)[:order_cap]


if __name__ == "__main__":
    makefun_bars.run(on_batch)
