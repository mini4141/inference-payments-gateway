from gateway.rules import apply_rule, decision, fee_cents


def test_fee_tiers():
    assert fee_cents(5000) == 150
    assert fee_cents(50000) == 1250
    assert fee_cents(200000) == 4000


def test_decision_and_output_format():
    assert decision(1000, "usd") == "approve"
    assert decision(500000, "USD") == "review"
    assert decision(1000, "XXX") == "review"
    assert apply_rule(10000, "GBP") == "250 approve"
