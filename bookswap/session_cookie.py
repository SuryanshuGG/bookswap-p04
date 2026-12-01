"""Keep a student signed in after a page refresh (feedback, 1 Dec).

After sign-in the browser keeps a cookie holding the student's name, an expiry
date and a signature. On the next visit the app checks the signature and signs
the student back in. Nobody can make a cookie for someone else, because the
signature needs a secret key that only the server has. No password is stored.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets as _random
import time

import streamlit as st

COOKIE_NAME = "bookswap_session"
MAX_AGE_DAYS = 30

# Test mode (no secrets): a key that lasts until the app restarts
_FALLBACK_KEY = _random.token_bytes(32)


def _secret(key: str):
    try:
        return st.secrets[key]
    except Exception:
        return None


def signing_key() -> bytes:
    """A secret key from Streamlit Secrets: cookie_secret if set, else derived from the service account key."""
    for name in ("cookie_secret", "service_account_json"):
        value = _secret(name)
        if value:
            return hashlib.sha256(f"bookswap-session|{value}".encode()).digest()
    return _FALLBACK_KEY


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode().rstrip("=")


def _unb64(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def make_token(name: str, key: bytes, now: float | None = None, days: int = MAX_AGE_DAYS) -> str:
    """name + expiry, signed with HMAC-SHA256."""
    body = _b64(json.dumps({"n": name, "exp": int((time.time() if now is None else now) + days * 86400)}).encode())
    sig = _b64(hmac.new(key, body.encode(), hashlib.sha256).digest())
    return f"{body}.{sig}"


def read_token(token: str | None, key: bytes, now: float | None = None) -> str | None:
    """The signed-in name, or None if the cookie is missing, changed or expired."""
    if not token or token.count(".") != 1:
        return None
    body, sig = token.split(".")
    expected = _b64(hmac.new(key, body.encode(), hashlib.sha256).digest())
    if not hmac.compare_digest(sig, expected):
        return None
    try:
        data = json.loads(_unb64(body))
    except Exception:
        return None
    if not isinstance(data, dict) or data.get("exp", 0) < (time.time() if now is None else now):
        return None
    name = data.get("n")
    return name if isinstance(name, str) and name.strip() else None


def set_cookie_script(token: str) -> str:
    """JavaScript that saves the cookie on the app's own address."""
    return ("<script>document.cookie = '" + COOKIE_NAME + "=" + token + "; path=/; max-age="
            + str(MAX_AGE_DAYS * 86400) + "; SameSite=Lax; Secure';"
            "try { window.parent.document.cookie = '" + COOKIE_NAME + "=" + token + "; path=/; max-age="
            + str(MAX_AGE_DAYS * 86400) + "; SameSite=Lax; Secure'; } catch (e) {}</script>")


def clear_cookie_script() -> str:
    return ("<script>document.cookie = '" + COOKIE_NAME + "=; path=/; max-age=0; SameSite=Lax; Secure';"
            "try { window.parent.document.cookie = '" + COOKIE_NAME + "=; path=/; max-age=0; SameSite=Lax; Secure'; } catch (e) {}</script>")
