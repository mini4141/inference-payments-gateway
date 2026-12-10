"""Python port of legacy/sig.php: webhook signature check with a replay window."""
import hashlib
import hmac

TOLERANCE_SECONDS = 300


def verify(secret: str, header: str, body: str, now: int) -> str:
    """Return ok, malformed, expired or bad_signature (checked in that order)."""
    t = None
    sigs: list[str] = []
    for part in header.split(","):
        kv = part.strip().split("=", 1)
        if len(kv) != 2:
            continue
        if kv[0] == "t":
            t = kv[1]
        if kv[0] == "v1":
            sigs.append(kv[1])
    if t is None or not (t.isascii() and t.isdigit()) or not sigs:
        return "malformed"
    if abs(now - int(t)) > TOLERANCE_SECONDS:
        return "expired"
    expected = hmac.new(secret.encode(), f"{t}.{body}".encode(), hashlib.sha256).hexdigest()
    if any(hmac.compare_digest(expected.encode(), s.encode()) for s in sigs):
        return "ok"
    return "bad_signature"
