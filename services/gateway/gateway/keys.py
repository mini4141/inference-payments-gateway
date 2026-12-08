"""Idempotency key rules (pure functions, unit tested)."""
import re

_VALID = re.compile(r"^[A-Za-z0-9._:-]{8,128}$")


def validate_key(key: str | None) -> str:
    if not key or not _VALID.match(key):
        raise ValueError("Idempotency-Key must be 8-128 chars of letters, digits . _ : -")
    return key


def redis_key(key: str) -> str:
    return f"idem:{key}"


def backoff_delays(attempts: int, base: float) -> list[float]:
    """Delay before each retry: base, 2*base, 4*base ... (attempts - 1 waits)."""
    return [base * (2 ** i) for i in range(max(attempts - 1, 0))]
