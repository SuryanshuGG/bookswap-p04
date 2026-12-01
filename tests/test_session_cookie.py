from bookswap.session_cookie import make_token, read_token

KEY = b"k" * 32


def test_signed_in_name_comes_back_from_the_cookie():
    assert read_token(make_token("Krishna", KEY, now=1000), KEY, now=2000) == "Krishna"


def test_cookie_expires_after_30_days():
    token = make_token("Krishna", KEY, now=0)
    assert read_token(token, KEY, now=29 * 86400) == "Krishna"
    assert read_token(token, KEY, now=31 * 86400) is None


def test_a_changed_or_forged_cookie_is_refused():
    token = make_token("Krishna", KEY, now=1000)
    forged = make_token("Chandana", b"x" * 32, now=1000)
    assert read_token(forged, KEY, now=2000) is None
    body, sig = token.split(".")
    assert read_token(body + "." + sig[:-2] + "AA", KEY, now=2000) is None
    assert read_token("", KEY) is None and read_token("garbage", KEY) is None
