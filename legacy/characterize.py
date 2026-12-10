"""Characterization test: run the legacy PHP and Perl code and the Python port on the same inputs.
Run inside the compare image: python3 legacy/characterize.py
Exit code 1 if any case differs. Every difference is printed with its inputs."""
import hashlib
import hmac
import random
import subprocess
import sys

sys.path.insert(0, "services/gateway")
from gateway.fees import fee_line, settle  # noqa: E402
from gateway.signature import verify  # noqa: E402

rng = random.Random(7)
CURRENCIES = ["USD", "EUR", "GBP", "IDR", "JPY", "usd", "XXX"]


def run(cmd, stdin=None):
    return subprocess.run(cmd, input=stdin, capture_output=True, text=True, check=True).stdout.strip()


def fee_cases():
    cases = []
    for cur, unit in (("USD", 100), ("EUR", 100), ("GBP", 100), ("IDR", 1), ("JPY", 1)):
        for major in (0, 1, 99, 100, 999, 1000, 5000):          # both sides of each tier edge
            for delta in (-1, 0, 1):
                amount = max(0, major * unit + delta)
                for vol in (0, 10000 * unit - 1, 10000 * unit, 100000 * unit - 1, 100000 * unit):
                    cases.append((amount, cur, vol))
    for _ in range(300):
        cur = rng.choice(CURRENCIES)
        cases.append((rng.randint(0, 3_000_000), cur, rng.choice([0, rng.randint(0, 30_000_000)])))
    cases += [(-5, "USD", 0), (100, "USD", -1)]
    return cases


def settle_batches():
    merchants = ["acme", "zeta", "Bravo", "m-9"]
    batches = []
    for _ in range(30):
        lines = []
        for _ in range(rng.randint(0, 25)):
            r = rng.random()
            if r < 0.08:
                lines.append(rng.choice(["", "   ", "acme,USD", ",USD,100", "acme,USD,12x", "acme,ZZZ,500", "acme,usd,-5"]))
            else:
                lines.append(f"{rng.choice(merchants)},{rng.choice(CURRENCIES[:5])},{rng.randint(0, 2_000_000)}")
        batches.append(lines)
    return batches


def sig_cases():
    secret, body, now = "whsec_test", '{"id":"evt_1","amount":1000}', 1_800_000_000

    def good(t, key=secret):
        return hmac.new(key.encode(), f"{t}.{body}".encode(), hashlib.sha256).hexdigest()
    return [
        (secret, f"t={now},v1={good(now)}", body, now),
        (secret, f"t={now - 300},v1={good(now - 300)}", body, now),
        (secret, f"t={now - 301},v1={good(now - 301)}", body, now),
        (secret, f"t={now + 301},v1={good(now + 301)}", body, now),
        (secret, f"t={now},v1={good(now, 'other')}", body, now),
        (secret, f"t={now},v1={good(now)}", body + " ", now),
        (secret, f"t={now},v1={'0' * 64},v1={good(now)}", body, now),
        (secret, f"v1={good(now)}", body, now),
        (secret, f"t=abc,v1={good(now)}", body, now),
        (secret, f"t=-5,v1={good(now)}", body, now),
        (secret, f"t={now}", body, now),
        (secret, "", body, now),
        (secret, f" t={now} , v1={good(now)} ", body, now),
        (secret, f"t={now},v1={good(now).upper()}", body, now),
        (secret, f"t={now},v1=short", body, now),
        (secret, f"t=0{now},v1={good('0' + str(now))}", body, now),
    ]


def main() -> int:
    diffs = 0
    total = 0
    cases = fee_cases()
    for amount, cur, vol in cases:
        total += 1
        php = run(["php", "legacy/fees.php", str(amount), cur, str(vol)])
        py = fee_line(amount, cur, vol)
        if php != py:
            diffs += 1
            print(f"FEE DIFF amount={amount} cur={cur} volume={vol} php='{php}' python='{py}'")
    print(f"fees.php vs fees.py: {len(cases)} cases")
    batches = settle_batches()
    for lines in batches:
        total += 1
        pl = run(["perl", "legacy/settle.pl"], stdin="\n".join(lines) + "\n").splitlines()
        py = settle(lines)
        if pl != py:
            diffs += 1
            print(f"SETTLE DIFF perl={pl} python={py}")
    print(f"settle.pl vs settle(): {len(batches)} batches")
    cases = sig_cases()
    for secret, header, body, now in cases:
        total += 1
        php = run(["php", "legacy/sig.php", secret, header, body, str(now)])
        py = verify(secret, header, body, now)
        if php != py:
            diffs += 1
            print(f"SIG DIFF header='{header[:40]}' php={php} python={py}")
    print(f"sig.php vs verify(): {len(cases)} cases")
    print("ALL MATCH" if not diffs else f"{diffs} DIFFERENCES out of {total}")
    return 1 if diffs else 0


if __name__ == "__main__":
    sys.exit(main())
