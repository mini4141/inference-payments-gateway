"""Python port of legacy/fees.php and legacy/settle.pl (fee engine and settlement batch).

The legacy code used floats (amount * rate * (1 - discount) + 0.5). This port uses integer
arithmetic in basis points so a result can never depend on float noise. Where the two
differ, `legacy/characterize.py` reports it (see docs/MIGRATION.md).
"""
from collections import defaultdict

EXPONENT = {"USD": 2, "EUR": 2, "GBP": 2, "IDR": 0, "JPY": 0}
FIXED_FEE = {"USD": 30, "EUR": 25, "GBP": 20, "IDR": 500, "JPY": 40}
MIN_FEE = 50
CAP_FEE = 500000


def _rate_bp(amount: int, unit: int) -> int:
    if amount < 100 * unit:
        return 300
    if amount < 1000 * unit:
        return 250
    return 200


def _discount_pct(volume: int, unit: int) -> int:
    if volume >= 100000 * unit:
        return 20
    if volume >= 10000 * unit:
        return 10
    return 0


def fee_parts(amount: int, currency: str, volume: int) -> tuple[int, int, int] | None:
    """Return (percentage_fee, fixed_fee, total_fee) in minor units, or None if unsupported."""
    cur = currency.upper()
    if cur not in EXPONENT or amount < 0 or volume < 0:
        return None
    unit = 10 ** EXPONENT[cur]
    num = amount * _rate_bp(amount, unit) * (100 - _discount_pct(volume, unit))
    pct = (num + 500000) // 1000000  # round half up, exact
    total = min(CAP_FEE, max(MIN_FEE, pct + FIXED_FEE[cur]))
    return pct, FIXED_FEE[cur], total


def fee_line(amount: int, currency: str, volume: int) -> str:
    parts = fee_parts(amount, currency, volume)
    return "unsupported" if parts is None else "%d %d %d" % parts


def settle(lines: list[str]) -> list[str]:
    """Group 'merchant,currency,amount_minor' lines and return the legacy output lines."""
    groups: dict[tuple[str, str], list[int]] = defaultdict(list)
    skipped = 0
    for raw in lines:
        line = raw.strip()
        if not line:
            continue
        fields = line.split(",")
        if len(fields) < 3 or fields[0] == "":
            skipped += 1
            continue
        merchant, cur, amount = fields[0], fields[1].upper(), fields[2]
        if cur not in EXPONENT or not (amount.isascii() and amount.isdigit()):
            skipped += 1
            continue
        groups[(merchant, cur)].append(int(amount))
    out = []
    for (merchant, cur) in sorted(groups):
        amounts = groups[(merchant, cur)]
        gross = sum(amounts)
        fees = sum(fee_parts(a, cur, gross)[2] for a in amounts)  # type: ignore[index]
        out.append(f"{merchant},{cur},{len(amounts)},{gross},{fees},{gross - fees}")
    out.append(f"skipped={skipped}")
    return out
