"""Alder Creek Equities — live-bot logic (not run in the sandbox).

Design summary
--------------
Mostly cash, on purpose. The account starts near $100,000 of paper
equity and this strategy only ever deploys about 4% of it into a
tiny, diversified basket of large-cap US names (broad ETFs plus
sector leaders). The other ~96% stays in cash for all five sessions.

Why so small? The score is an MPPM-style certainty equivalent with
risk aversion gamma=10. At that gamma, variance is punished roughly
ten times harder than mean return is rewarded, so the certainty
equivalent of a full-size equity book over five sessions is deeply
negative even when its expected return is positive. Shrinking the
book toward cash shrinks variance quadratically while shrinking
expected return only linearly, so a small book keeps a sliver of
equity drift while giving up almost all of the variance penalty.
Sizing is therefore variance-first: choose exposure so the daily
portfolio volatility is a rounding error, then stop.

Mechanics
---------
* 12-15 tagged slices total across the week, never more.
* Per-name notional cap near $300 on a $100k account.
* Every order carries client_order_id "mf1.<commit8>.<n>" so each
  fill is attributable to this exact repository commit.
* No leverage, no shorts, no options, no margin, long-only.
* A daily loss guard halts new slices after a small drawdown.
* Sessions: Dec 23, Dec 24 (early close), Dec 28, Dec 29, Dec 30.

This module is import-safe and side-effect free. Running it prints
a dry-run plan and places no orders. A live runner (not included)
would read the API key only from the PREDICTED_API_KEY environment
variable; no key is ever hardcoded here.
"""

import os
from dataclasses import dataclass

# ------------------------------------------------------------------
# Universe: broad market ETFs first, then liquid sector leaders.
# Weights are fractions of the *deployed* sleeve, not of equity.
# ------------------------------------------------------------------
BASKET = {
    "SPY": 0.20,   # broad US market
    "QQQ": 0.14,   # large-cap growth
    "AAPL": 0.08,
    "MSFT": 0.08,
    "AVGO": 0.06,
    "JPM": 0.07,   # financials
    "XOM": 0.06,   # energy
    "UNH": 0.06,   # health care
    "LLY": 0.06,   # pharma
    "HD": 0.06,    # consumer discretionary
    "COST": 0.07,  # consumer staples / retail
    "PG": 0.06,    # staples, defensive ballast
}

EQUITY_USD = 100_000.0
DEPLOY_FRACTION = 0.04          # ~4% invested, ~96% cash
PER_NAME_CAP_USD = 300.0        # hard cap per symbol, all week
MAX_SLICES = 15                 # tagged orders for the whole week
DAILY_LOSS_GUARD_USD = 120.0    # stop adding after this day loss
GAMMA = 10                      # MPPM risk aversion assumed

# Five trading sessions in the scoring window (US/Eastern dates).
# Dec 24 is the Christmas Eve early close (13:00 ET).
SESSIONS = (
    ("2026-12-23", "09:30", "16:00", "full session"),
    ("2026-12-24", "09:30", "13:00", "early close, Christmas Eve"),
    ("2026-12-28", "09:30", "16:00", "full session"),
    ("2026-12-29", "09:30", "16:00", "full session"),
    ("2026-12-30", "09:30", "16:00", "full session, last scored day"),
)


@dataclass(frozen=True)
class Slice:
    """One planned tagged order."""

    n: int
    session_date: str
    symbol: str
    notional_usd: float


def basket_weights():
    """Return normalised basket weights (they already sum to 1)."""
    total = sum(BASKET.values())
    return {symbol: weight / total for symbol, weight in BASKET.items()}


def target_notionals(equity_usd=EQUITY_USD):
    """Per-name target notional, capped, for the deployed sleeve.

    The cap binds before the weight does for the two ETFs, which
    is intentional: no single name may dominate the variance.
    """
    sleeve = equity_usd * DEPLOY_FRACTION
    return {
        symbol: round(min(weight * sleeve, PER_NAME_CAP_USD), 2)
        for symbol, weight in basket_weights().items()
    }


def slice_plan(equity_usd=EQUITY_USD):
    """Split targets into 12-15 slices spread over the sessions.

    Day one establishes the ETF core; later sessions add the single
    names in small clips. Splitting clips across days also keeps
    any one session's variance contribution tiny, which is the
    whole point under gamma=10.
    """
    targets = target_notionals(equity_usd)
    # (session index, symbol, fraction of that name's target)
    schedule = [
        (0, "SPY", 0.6), (0, "QQQ", 0.6), (0, "MSFT", 1.0),
        (1, "AAPL", 1.0), (1, "JPM", 1.0),
        (2, "SPY", 0.4), (2, "AVGO", 1.0), (2, "XOM", 1.0),
        (2, "UNH", 1.0),
        (3, "QQQ", 0.4), (3, "LLY", 1.0), (3, "HD", 1.0),
        (4, "COST", 1.0), (4, "PG", 1.0),
    ]
    plan = []
    for index, (session_idx, symbol, fraction) in enumerate(schedule, 1):
        notional = round(targets[symbol] * fraction, 2)
        plan.append(Slice(index, SESSIONS[session_idx][0], symbol, notional))
    return plan


def make_tag(commit8, n):
    """Build the client_order_id tag for slice *n* of this commit."""
    commit8 = (commit8 or "00000000").strip().lower()[:8]
    if len(commit8) != 8 or any(c not in "0123456789abcdef" for c in commit8):
        raise ValueError("commit8 must be 8 lowercase hex characters")
    if not 1 <= n <= MAX_SLICES:
        raise ValueError(f"slice number must be within 1..{MAX_SLICES}")
    return f"mf1.{commit8}.{n}"


def risk_checks(plan, equity_usd=EQUITY_USD, day_pnl_usd=0.0):
    """Return a list of risk violations; empty means the plan is sane."""
    problems = []
    if len(plan) > MAX_SLICES:
        problems.append(f"{len(plan)} slices exceeds cap {MAX_SLICES}")
    deployed = sum(item.notional_usd for item in plan)
    if deployed > equity_usd * DEPLOY_FRACTION * 1.05:
        problems.append(f"deployed ${deployed:.2f} above 4% sleeve")
    per_name = {}
    for item in plan:
        per_name[item.symbol] = per_name.get(item.symbol, 0.0) + item.notional_usd
        if item.symbol not in BASKET:
            problems.append(f"{item.symbol} is not in the basket")
        if item.notional_usd <= 0:
            problems.append(f"slice {item.n} has non-positive notional")
    for symbol, total in per_name.items():
        if total > PER_NAME_CAP_USD + 0.01:
            problems.append(f"{symbol} ${total:.2f} above per-name cap")
    if day_pnl_usd <= -DAILY_LOSS_GUARD_USD:
        problems.append("daily loss guard tripped; no new slices today")
    return problems


def order_payload(item, commit8, reference_price):
    """Build one long-only limit order payload for a slice.

    Quantity is derived from the notional and a reference price,
    rounded down so the cap is never exceeded by rounding up.
    """
    if reference_price <= 0:
        raise ValueError("reference_price must be positive")
    qty = int(item.notional_usd / reference_price * 10000) / 10000
    return {
        "client_order_id": make_tag(commit8, item.n),
        "symbol": item.symbol,
        "asset_class": "equity",
        "side": "buy",               # long-only; shorts never used
        "qty": f"{qty:.4f}",
        "type": "limit",
        "limit_price": f"{reference_price:.2f}",
        "time_in_force": "day",
        "extended_hours": False,     # regular session only
    }


def api_key_from_env():
    """Read the live API key from the environment, never from code."""
    key = os.environ.get("PREDICTED_API_KEY", "").strip()
    if not key:
        raise RuntimeError("PREDICTED_API_KEY is not set")
    return key


def print_dry_run(commit8="00000000"):
    """Print the full plan; places no orders and needs no key."""
    plan = slice_plan()
    deployed = sum(item.notional_usd for item in plan)
    print("Alder Creek Equities — dry-run plan (no orders placed)")
    print(f"equity ${EQUITY_USD:,.0f} | deployed ${deployed:,.2f} "
          f"({deployed / EQUITY_USD:.2%}) | cash {1 - deployed / EQUITY_USD:.2%}")
    print(f"gamma={GAMMA} variance-first sizing; per-name cap "
          f"${PER_NAME_CAP_USD:.0f}; max slices {MAX_SLICES}")
    for date, open_t, close_t, note in SESSIONS:
        print(f"session {date} {open_t}-{close_t} ET ({note})")
    for item in plan:
        tag = make_tag(commit8, item.n)
        print(f"  slice {item.n:2d} {item.session_date} {item.symbol:5s} "
              f"${item.notional_usd:7.2f}  {tag}")
    problems = risk_checks(plan)
    print("risk checks:", "OK" if not problems else "; ".join(problems))
    # Cash share is the headline number under gamma=10; say it last.
    print(f"cash retained: ${EQUITY_USD - deployed:,.2f} "
          f"of ${EQUITY_USD:,.0f} — variance first, drift second.")
    return plan


if __name__ == "__main__":
    print_dry_run(os.environ.get("COMMIT8", "00000000"))
