import hashlib
import hmac

from gateway.signature import verify

SECRET, BODY, NOW = "whsec_test", '{"id":"evt_1"}', 1_800_000_000


def sign(t, secret=SECRET, body=BODY):
    return hmac.new(secret.encode(), f"{t}.{body}".encode(), hashlib.sha256).hexdigest()


def test_valid_and_rotated_secret():
    assert verify(SECRET, f"t={NOW},v1={sign(NOW)}", BODY, NOW) == "ok"
    assert verify(SECRET, f"t={NOW},v1={'0' * 64},v1={sign(NOW)}", BODY, NOW) == "ok"


def test_replay_window_is_300_seconds():
    assert verify(SECRET, f"t={NOW - 300},v1={sign(NOW - 300)}", BODY, NOW) == "ok"
    assert verify(SECRET, f"t={NOW - 301},v1={sign(NOW - 301)}", BODY, NOW) == "expired"


def test_bad_inputs():
    assert verify(SECRET, f"t={NOW},v1={sign(NOW, 'other')}", BODY, NOW) == "bad_signature"
    assert verify(SECRET, f"t={NOW},v1={sign(NOW)}", BODY + " ", NOW) == "bad_signature"
    assert verify(SECRET, f"v1={sign(NOW)}", BODY, NOW) == "malformed"
    assert verify(SECRET, f"t=abc,v1={sign(NOW)}", BODY, NOW) == "malformed"
    assert verify(SECRET, "", BODY, NOW) == "malformed"
