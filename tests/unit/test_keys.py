import pytest

from gateway.keys import backoff_delays, redis_key, validate_key


def test_valid_key_and_redis_key():
    assert validate_key("order-1234:abc") == "order-1234:abc"
    assert redis_key("k1234567") == "idem:k1234567"


@pytest.mark.parametrize("bad", [None, "", "short", "has space in it", "x" * 129])
def test_invalid_key(bad):
    with pytest.raises(ValueError):
        validate_key(bad)


def test_backoff_is_exponential():
    assert backoff_delays(4, 0.2) == [0.2, 0.4, 0.8]
    assert backoff_delays(1, 0.2) == []
