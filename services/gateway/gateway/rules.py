"""Python port of the legacy risk rule (legacy/rule.php and legacy/rule.pl).

Rule extracted from the legacy scripts:
  fee_cents = round(amount_cents * rate), rate depends on the amount tier
  amount < 10000        -> 3.0 %
  amount < 100000       -> 2.5 %
  otherwise             -> 2.0 %
  flag "review" when amount >= 500000 or the currency is not in the allowed list
"""
ALLOWED_CURRENCIES = ("USD", "EUR", "GBP", "IDR")


def fee_cents(amount_cents: int) -> int:
    if amount_cents < 10000:
        rate = 0.030
    elif amount_cents < 100000:
        rate = 0.025
    else:
        rate = 0.020
    return int(amount_cents * rate + 0.5)


def decision(amount_cents: int, currency: str) -> str:
    if amount_cents >= 500000 or currency.upper() not in ALLOWED_CURRENCIES:
        return "review"
    return "approve"


def apply_rule(amount_cents: int, currency: str) -> str:
    return f"{fee_cents(amount_cents)} {decision(amount_cents, currency)}"
