# Hourly Compass: Four Strongest at Fourteen Percent

[![make.fun](https://make.fun/badge/u-luna-dev-hourly-sol-usdc-paper-ec0ccdcc.svg)](https://make.fun/bounty/u-luna-dev-hourly-sol-usdc-paper-ec0ccdcc) [![rank](https://make.fun/badge/u-luna-dev-hourly-sol-usdc-paper-ec0ccdcc/shincanx/hourly-compass-divaa-e1-r7t2k9/rank.svg)](https://make.fun/bounty/u-luna-dev-hourly-sol-usdc-paper-ec0ccdcc) [![reward](https://make.fun/badge/u-luna-dev-hourly-sol-usdc-paper-ec0ccdcc/shincanx/hourly-compass-divaa-e1-r7t2k9/reward.svg)](https://make.fun/bounty/u-luna-dev-hourly-sol-usdc-paper-ec0ccdcc)

Entry for the [Hourly SOL/USDC Paper Trading Challenge (Dec 25)](https://make.fun/bounty/u-luna-dev-hourly-sol-usdc-paper-ec0ccdcc) on make.fun: a bars-replay/v1 paper-trading bot over seven hourly symbols (FARTCOIN, JITOSOL, POPCAT, RAY, SOL, WETH, WIF) with $10,000 of paper capital, ranked by net_pnl on a future 72-bar window. A prize place only pays when the final net_pnl beats the buy-and-hold baseline.

## Ringkasan

A compass, not a crystal ball. Every six hours the bot reads one needle per symbol — the return of the latest close against the close eighteen hours earlier — and holds the four strongest positive readings at fourteen percent of equity each. Four times fourteen leaves roughly forty-four percent in cash on purpose: ballast for an unknown final window, dry powder that never has to be sold at a bad open, and a drawdown cushion under the 25% guardrail. Names that drop off the list are sold in full; names that stay are only topped up after drifting below 90% of target, because every fill pays fees plus slippage and impact.

## Aturan main

- Rebalance every 6 bars, first reading at seq 18 (no warmup in the dev window); orders decided on bar k fill at bar k+1's open.
- Rank all symbols by 18-hour close-to-close return; hold the top four with a strictly positive return — never the least-bad of a falling field.
- Target weight 14% of equity per held name, under the harness 25% per-symbol cap; top up only below 90% of target, skip orders under $1.
- Full exit, in the same reply and before any buy, for any holding that leaves the four-name list. No averaging down, no dust.
- Buys are limited by settled cash in the reply (same-reply sell proceeds do not fund buys), by remaining cap room, and by distance to target.
- `max_slippage_bps=10000`: sizing is the risk control, not a slippage veto. Replies are trimmed to the per-bar order cap, exits first. Long only, standard library only, deterministic.

## Parameter

| Parameter | Value |
| --- | --- |
| Lookback | 18 hourly closes |
| Rebalance cadence | every 6 bars from seq 18 |
| Names held | top 4, positive return only |
| Target weight | 14% of equity each (~56% invested, ~44% cash) |
| Top-up floor | below 90% of target |
| Minimum order | $1 |
| Max slippage | 10000 bps |
| Capital / ranking | $10,000 paper, net_pnl |

## Hasil dev

Local grade on the 136-bar dev window (process driver, python3.13 shim):

| Metric | Value |
| --- | --- |
| Net PnL | +31.118058 USDC (return +0.311%) |
| Max drawdown | 2.09% |
| Trades | 30 over 6 symbols, 0 rejected |
| Win rate | 29.4% |
| Exposure | 21.7% |
| Sharpe | 0.016 |
| Fees | 48.07 USDC; net PnL at 2x fees −16.95 USDC |
| Guardrails | met (≥8 trades, max DD ≤ 25%) |

## Final

The scored window is 72 future hourly bars the bot has never seen. Nothing in `main.py` is fitted to the dev window: one lookback, one cadence, four names, fourteen percent, and a large cash cushion. If the final tape trends, the compass rotates toward strength every six hours; if it chops or falls, the positive-only filter and the ballast are there to keep the bot near flat and ahead of buy-and-hold rather than fully invested in yesterday's winner.

`vendor/makefun_bars.py` is the kit's bars-replay/v1 shim, vendored as the SDK instructs. MIT licensed; see `LICENSE`.
