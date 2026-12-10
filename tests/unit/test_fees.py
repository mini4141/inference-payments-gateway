from gateway.fees import fee_line, settle


def test_tiers_and_fixed_fee():
    assert fee_line(5000, "USD", 0) == "150 30 180"        # 50.00 USD, 3.0 %
    assert fee_line(50000, "usd", 0) == "1250 30 1280"      # 500.00 USD, 2.5 %
    assert fee_line(200000, "USD", 0) == "4000 30 4030"     # 2000.00 USD, 2.0 %


def test_tier_edges_use_the_currency_unit():
    assert fee_line(9999, "USD", 0).split()[0] == "300"     # 99.99 USD is still 3.0 %
    assert fee_line(10000, "USD", 0).split()[0] == "250"    # 100.00 USD moves to 2.5 %
    assert fee_line(99, "IDR", 0).split()[0] == "3"         # IDR has no minor unit: 99 IDR is 3.0 %
    assert fee_line(100, "IDR", 0).split()[0] == "3"        # 100 IDR is 2.5 %: 2.5 -> rounds half up to 3
    assert fee_line(100000, "IDR", 0).split()[0] == "2000"  # 100 000 IDR is 2.0 %


def test_volume_discount():
    assert fee_line(5000, "USD", 1_000_000) == "135 30 165"     # 10 000 USD month: 10 % off the rate part
    assert fee_line(5000, "USD", 10_000_000) == "120 30 150"    # 100 000 USD month: 20 % off


def test_minimum_cap_and_unsupported():
    assert fee_line(0, "USD", 0) == "0 30 50"
    assert fee_line(100_000_000, "IDR", 0) == "2000000 500 500000"
    assert fee_line(100, "XXX", 0) == "unsupported"
    assert fee_line(-1, "USD", 0) == "unsupported"


def test_settlement_groups_skips_bad_lines_and_sorts():
    out = settle(["zeta,idr,100000", "acme,USD,5000", "", "acme,USD,5000", "acme,USD,12x"])
    assert out == ["acme,USD,2,10000,360,9640", "zeta,IDR,1,100000,2100,97900", "skipped=1"]
