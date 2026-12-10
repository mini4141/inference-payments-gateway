# Legacy migration

`legacy/rule.php` and `legacy/rule.pl` are the old fee and review rule, one script in each language, called by the old billing job.

## Logic extracted

| Input | Rule |
|---|---|
| amount under 10 000 cents | fee rate 3.0 % |
| 10 000 to 99 999 cents | fee rate 2.5 % |
| 100 000 cents and above | fee rate 2.0 % |
| fee | `amount * rate`, rounded half up, in cents |
| decision | `review` when amount is 500 000 or more, or the currency is not USD, EUR, GBP or IDR. Otherwise `approve` |

Output format of both scripts: `<fee> <decision>`, for example `250 approve`.

## Python port

`services/gateway/gateway/rules.py` implements the same rule (`fee_cents`, `decision`, `apply_rule`). The gateway attaches the result to every webhook event.

## How the port is checked

`legacy/compare.py` runs the PHP script, the Perl script and the Python function on ten sample inputs (all three tiers, both boundaries of each tier, an unknown currency, a large amount) and fails if any output differs. `scripts/legacy-compare.sh` runs it in a throwaway container, and the output is saved to `proof/phase1-local/logs/legacy-compare.txt`.

## Second round: fee engine, settlement batch, signature check (added 2026-12-10)

The first rule is small, so three larger legacy pieces were added to practise the same migration on more realistic code. They are written the way old billing code usually looks: floats, duplicated rules in two languages, loose input handling.

| Legacy file | What it does | Python port |
|---|---|---|
| `legacy/fees.php` | Fee engine: tier rate by amount in major units (so IDR and JPY, with no minor unit, are handled), fixed fee per currency, volume discount, minimum and cap | `gateway/fees.py` (`fee_parts`, `fee_line`) |
| `legacy/settle.pl` | Nightly settlement: reads `merchant,currency,amount` CSV, skips bad lines, groups, applies the same fee rule, prints sorted totals | `gateway/fees.py` (`settle`) |
| `legacy/sig.php` | Webhook signature check: `t=` timestamp plus one or more `v1=` HMAC-SHA256 values (secret rotation), 300 second replay window, checks in the order malformed, expired, bad signature | `gateway/signature.py` (`verify`) |

### Logic extracted

- Tier rate: under 100 major units 3.0 %, under 1000 2.5 %, else 2.0 %. The edge is in major units, so 100 IDR and 100.00 USD are both on the second tier.
- Volume discount on the rate part only: 10 % from 10 000 major units of monthly volume, 20 % from 100 000.
- Total = rate part + fixed fee (USD 30, EUR 25, GBP 20, IDR 500, JPY 40), never below 50 and never above 500 000 minor units.
- In the settlement batch the volume is the group's own gross, so the answer does not depend on line order.
- The signature value is compared in constant time (`hash_equals`, `hmac.compare_digest`).

### Changes in the port

- The legacy code multiplies floats (`amount * rate * (1 - discount) + 0.5`). The port uses integers in basis points and rounds half up exactly, so no result can depend on float noise.
- Python is stricter on input where PHP and Perl are loose, for example a non-ASCII digit string is rejected.
- The new modules are not wired into the webhook endpoint. The gateway still uses the first rule (`rules.py`). They are tested libraries, not deployed behaviour, and no cloud run was repeated for them.

### How the port is checked

1. `tests/unit/test_fees.py` and `test_signature.py`: 8 pytest cases with values worked out by hand (tier edges, discounts, minimum, cap, unsupported input, grouping, replay window, rotated secrets).
2. `legacy/characterize.py` runs the PHP and Perl code and the Python port on the same inputs and fails on any difference: 827 fee cases (both sides of every tier and discount edge in all five currencies, plus 300 seeded random cases), 30 random settlement batches including malformed lines, and 16 signature cases. Result: all match, no differences found, saved to `proof/phase1-local/logs/legacy-compare.txt`.

A clean result does not prove equivalence outside the tested inputs. The float versus integer rounding difference is the main place a mismatch could still hide.
