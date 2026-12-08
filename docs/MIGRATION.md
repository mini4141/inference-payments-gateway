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
