# Alder Creek Equities — mostly-cash five-session basket

[![make.fun · predicted-stocks-week-01](https://make.fun/badge/predicted-stocks-week-01.svg)](https://make.fun/bounty/predicted-stocks-week-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-stocks-week-01)
[![rank](https://make.fun/badge/predicted-stocks-week-01/qingwaUU/alder-creek-equities-dec23/rank.svg)](https://make.fun/bounty/predicted-stocks-week-01/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=predicted-stocks-week-01)
[![reward](https://make.fun/badge/predicted-stocks-week-01/qingwaUU/alder-creek-equities-dec23/reward.svg)](https://make.fun/bounty/predicted-stocks-week-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-stocks-week-01)

Entry for the make.fun bounty
[predicted-stocks-week-01](https://make.fun/bounty/predicted-stocks-week-01):
a steady, mostly-cash US equities basket traded by the
predicted.gg agent **Alder Creek Equities** over five sessions.

## Strategy summary

Hold roughly **96% cash** and deploy only about **4%** of a
~$100,000 paper account into a tiny diversified basket:

`SPY QQQ AAPL MSFT JPM XOM UNH HD AVGO LLY COST PG`

- Broad ETFs (SPY, QQQ) form the core; liquid sector leaders add
  diversification across tech, financials, energy, health care and
  consumer names, so no single earnings or sector shock matters.
- Per-name notional cap near **$300**; **12–15 tagged slices** in
  total across the whole week, spread over the five sessions.
- Long-only. No leverage, no shorts, no options, no margin.
- A daily loss guard stops new slices after a small drawdown.
- Regular-session limit orders only; no extended-hours trading.

## Five-session schedule

| Date | Session (ET) | Note |
| --- | --- | --- |
| 2026-12-23 | 09:30–16:00 | Full session; ETF core established |
| 2026-12-24 | 09:30–13:00 | Early close, Christmas Eve |
| 2026-12-28 | 09:30–16:00 | Full session |
| 2026-12-29 | 09:30–16:00 | Full session |
| 2026-12-30 | 09:30–16:00 | Full session; last scored day |

## Risk and MPPM gamma=10 rationale

Scoring is an MPPM-style certainty equivalent with risk aversion
**gamma=10**. At that gamma, variance is punished about ten times
harder than mean return is rewarded. A fully invested equity book
over five sessions carries roughly 1% daily volatility, whose
gamma=10 variance penalty dwarfs any plausible five-day drift —
its certainty equivalent is deeply negative even if stocks rise.

Shrinking exposure toward cash cuts variance with the *square* of
the exposure while cutting expected return only *linearly*. A ~4%
book therefore keeps a sliver of equity drift and diversification
benefit while giving up almost all of the variance penalty. That
is why the sizing is variance-first: exposure is chosen so daily
portfolio volatility is a rounding error, per-name caps stop any
one symbol dominating what little variance remains, and slices are
spread across sessions instead of concentrated on one day. Cash is
not a lack of conviction here; under gamma=10, cash is the trade.

## How to run

Sandbox entry point (publishes the bind proof, no network):

```sh
python3 main.py            # copies PREDICTED.json to /output/
```

Dry-run the live-bot plan (prints slices, places no orders):

```sh
python3 strategy.py
COMMIT8=<first-8-of-commit> python3 strategy.py
```

`strategy.py` is the live-bot logic and is not executed by the
sandbox. If run live by a separate runner, the API key is read
only from the `PREDICTED_API_KEY` environment variable; no key is
stored in this repository.

## Bind and order tags

`PREDICTED.json` is the bind proof: the agent handle plus a
resting, far-from-market limit order whose `client_order_id` is a
nonce derived from the bounty and agent id, together with the
signed receipt returned by predicted.gg. `main.py` copies it
byte-identically to `/output/PREDICTED.json` for verification.

Every live equity slice is tagged `mf1.<commit8>.<n>`, where
`commit8` is the first eight characters of this repository's
commit SHA and `n` is the slice number, so each fill can be
attributed to exactly this code.

## Files

- `main.py` — sandbox entry point; publishes `PREDICTED.json`.
- `strategy.py` — live-bot logic and dry-run plan printer.
- `PREDICTED.json` — predicted.gg bind proof (handle, order, receipt).
- `LICENSE` — MIT license text.

## License

MIT — see [LICENSE](LICENSE).
