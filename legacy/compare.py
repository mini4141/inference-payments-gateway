"""Run the PHP, Perl and Python rule on sample inputs and compare outputs.
Run inside the compare image: python legacy/compare.py"""
import subprocess
import sys

sys.path.insert(0, "services/gateway")
from gateway.rules import apply_rule  # noqa: E402

SAMPLES = [(500, "USD"), (9999, "EUR"), (10000, "GBP"), (45000, "IDR"), (99999, "USD"), (100000, "USD"), (250000, "EUR"), (500000, "USD"), (1200, "XXX"), (750000, "GBP")]


def run(cmd: list[str]) -> str:
    return subprocess.run(cmd, capture_output=True, text=True, check=True).stdout.strip()


def main() -> int:
    bad = 0
    print(f"{'amount':>8} {'cur':<4} {'php':<14} {'perl':<14} {'python':<14} match")
    for amount, cur in SAMPLES:
        php = run(["php", "legacy/rule.php", str(amount), cur])
        perl = run(["perl", "legacy/rule.pl", str(amount), cur])
        py = apply_rule(amount, cur)
        ok = php == perl == py
        bad += not ok
        print(f"{amount:>8} {cur:<4} {php:<14} {perl:<14} {py:<14} {'OK' if ok else 'MISMATCH'}")
    print("ALL MATCH" if not bad else f"{bad} MISMATCHES")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
