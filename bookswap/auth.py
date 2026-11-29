"""Verified sign-in with Firebase Authentication (BS-40, story P04-US09 criteria 7 to 9).

7. Sign up with an @xime.org email and a password: a verification email is sent,
   and the student can't sign in until they open its link.
8. Once verified, sign in with email and password; a wrong password or an
   unverified email is refused with a clear message.
9. If the name (and roll number, where recorded) isn't on the approved Users list,
   sign-up is refused and the student is asked to contact the coordinator.

Switched on by one Streamlit secret, firebase_api_key (Firebase project settings,
Web API key), with Email/Password sign-in enabled in the Firebase console.
Without it the app keeps the Sprint 1 name-and-email sign-in.
Uses Firebase's REST API, so no extra Python package is needed.
"""

import json
import secrets
import re
import urllib.error
import urllib.parse
import urllib.request

import pandas as pd
import streamlit as st

COLLEGE_DOMAIN = "xime.org"
AUTO_VERIFIED_SUFFIX = "31blr@xime.org"  # our batch's college emails count as verified (team decision, 29 Nov)
BATCH_ROLL_PREFIX = "31"  # any student of the batch (roll 31xxx, email ...31blr@xime.org) may sign up
MIN_PASSWORD = 6  # Firebase's own minimum
_ENDPOINT = "https://identitytoolkit.googleapis.com/v1/accounts:{action}?key={key}"
_EMAIL = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")

MESSAGES = {
    "name": "Please enter your full name.",
    "roll": "Please enter your roll number.",
    "email": f"Please use your college email ending in @{COLLEGE_DOMAIN}.",
    "password": f"Use a password of at least {MIN_PASSWORD} characters.",
    "not_approved": "Please use your XIME roll number (it starts with 31) and your college email ending in 31blr@xime.org.",
    "email_taken": "This email already belongs to another student. Please sign in instead.",
    "check_inbox": "Account created. We sent a verification link to {email}. Open it, then sign in.",
    "unverified": "Your password is right, but {email} isn't verified yet. Open the link in the email from BookSwap (noreply@bookswap-p04.firebaseapp.com, check Spam), then tap Sign in again. No email? Tap Resend verification email below.",
    "resent": "We sent a new verification link to {email}.",
    "not_on_list": "This email isn't on the Users list. Please contact the literary club coordinator.",
    "no_password": "Please enter your password.",
    "reset_sent": "We've emailed a link to {email} to set your password. Open it (check Spam too), choose a password, then sign in here.",
    "created_signin": "Account created for {email}. You can sign in now.",
    "reset_email": "Type your college email above first, then tap Forgot password.",
    "sign_up_first": "There's no BookSwap account for {email} yet. Tap Create account below to make one.",
}

FIREBASE_ERRORS = {
    "EMAIL_EXISTS": "You already set a password for this email. Sign in with it, or tap Forgot password to choose a new one.",
    "WEAK_PASSWORD": f"Use a password of at least {MIN_PASSWORD} characters.",
    "INVALID_LOGIN_CREDENTIALS": "Wrong email or password. New since 29 Nov? Tap Create account first. Forgot it? Tap Forgot password.",
    "INVALID_PASSWORD": "Wrong password. Tap Forgot password to set a new one.",
    "EMAIL_NOT_FOUND": "No account for this email yet. Tap Create account first.",
    "USER_NOT_FOUND": "No account for this email yet. Tap Create account first.",
    "MISSING_PASSWORD": "Please enter your password.",
    "MISSING_EMAIL": f"Please enter your college email ending in @{COLLEGE_DOMAIN}.",
    "PASSWORD_LOGIN_DISABLED": "Email sign-in isn't switched on in Firebase yet. Please tell the team.",
    "CONFIGURATION_NOT_FOUND": "Sign-in isn't set up in Firebase yet. Please tell the team.",
    "API_KEY_INVALID": "The app's Firebase key isn't right. Please tell the team.",
    "INVALID_ID_TOKEN": "Your session expired. Please sign in again.",
    "TOKEN_EXPIRED": "Your session expired. Please sign in again.",
    "RESET_PASSWORD_EXCEED_LIMIT": "Too many reset emails. Please wait a few minutes.",
    "NETWORK": "Couldn't reach the sign-in service. Please try again in a minute.",
    "INVALID_EMAIL": f"Please use your college email ending in @{COLLEGE_DOMAIN}.",
    "TOO_MANY_ATTEMPTS_TRY_LATER": "Too many tries. Please wait a few minutes and try again.",
    "USER_DISABLED": "This account is turned off. Please contact the literary club coordinator.",
    "OPERATION_NOT_ALLOWED": "Email sign-in isn't switched on in Firebase yet. Please tell the team.",
}


def _secret(key: str):
    try:
        value = st.secrets[key]
    except Exception:
        return None
    # A key pasted with spaces, a line break or extra quotes breaks the request address
    return str(value).strip().strip('"').strip("'").strip() if value else None


def enabled() -> bool:
    """True when the Firebase key is in Streamlit Secrets."""
    return bool(_secret("firebase_api_key"))


def friendly_error(code: str) -> str:
    """Firebase error codes (e.g. 'WEAK_PASSWORD : Password should be...') in plain words."""
    text = str(code)
    key = text.split(":")[0].strip()
    if key == "NETWORK" and ":" in text:
        return f"{FIREBASE_ERRORS['NETWORK']} ({text.split(':', 1)[1].strip()})"
    if key in FIREBASE_ERRORS:
        return FIREBASE_ERRORS[key]
    if "API key" in text or "API_KEY" in text:
        return FIREBASE_ERRORS["API_KEY_INVALID"]
    print(f"[BookSwap] Unrecognised Firebase error: {text}", flush=True)  # shows in Streamlit's logs
    return f"Sign-in didn't work ({key[:40]}). Please try again, or tell the team this code."


def _valid_email(email: str) -> bool:
    email = str(email or "").strip().lower()
    return bool(_EMAIL.match(email)) and email.endswith("@" + COLLEGE_DOMAIN)


# ---------- Rules (no network, unit tested) ----------

def check_sign_up(name: str, roll: str, email: str, password: str, users: pd.DataFrame) -> str | None:
    """Criteria 7 and 9: XIME email, a password, and a name (and roll number) on the approved list."""
    name, roll, email = str(name or "").strip(), str(roll or "").strip(), str(email or "").strip().lower()
    if not name:
        return MESSAGES["name"]
    if not roll:
        return MESSAGES["roll"]
    if not _valid_email(email):
        return MESSAGES["email"]
    if len(str(password or "")) < MIN_PASSWORD:
        return MESSAGES["password"]
    row = users[users["Name"].str.strip().str.lower() == name.lower()]
    if row.empty:
        if not batch_student(roll, email):
            return MESSAGES["not_approved"]
    else:
        recorded_roll = str(row.iloc[0].get("Roll Number", "")).strip()
        if recorded_roll and recorded_roll != roll:
            return MESSAGES["not_approved"]
    others = users[(users["Name"].str.strip().str.lower() != name.lower())
                   & (users["College Email"].str.strip().str.lower() == email)]
    if not others.empty:
        return MESSAGES["email_taken"]
    return None


def batch_student(roll: str, email: str) -> bool:
    """Roll number like 31057 and a college email ending in 31blr@xime.org."""
    roll = str(roll or "").strip()
    return roll.startswith(BATCH_ROLL_PREFIX) and roll.isdigit() and auto_verified(email)


def auto_verified(email: str) -> bool:
    return str(email or "").strip().lower().endswith(AUTO_VERIFIED_SUFFIX)


def name_for_email(email: str, users: pd.DataFrame) -> str | None:
    match = users[users["College Email"].str.strip().str.lower() == str(email or "").strip().lower()]
    return match.iloc[0]["Name"] if not match.empty else None


# ---------- Firebase calls ----------

def _call(action: str, body: dict) -> tuple[dict, str | None]:
    """POST to Firebase. Returns (data, error_code)."""
    key = urllib.parse.quote(_secret("firebase_api_key") or "", safe="")
    request = urllib.request.Request(_ENDPOINT.format(action=action, key=key),
                                     data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            return json.loads(response.read() or b"{}"), None
    except urllib.error.HTTPError as error:
        try:
            return {}, json.loads(error.read()).get("error", {}).get("message", "UNKNOWN")
        except Exception:
            return {}, "UNKNOWN"
    except Exception as error:  # no answer from Firebase at all
        print(f"[BookSwap] Firebase request failed: {type(error).__name__}: {error}", flush=True)
        return {}, f"NETWORK: {type(error).__name__}"


def create_account(email: str, password: str) -> str | None:
    """Creates the Firebase account and sends the verification email (criterion 7)."""
    data, error = _call("signUp", {"email": email.strip().lower(), "password": password, "returnSecureToken": True})
    if error:
        return friendly_error(error)
    if auto_verified(email):
        return None
    _, error = _call("sendOobCode", {"requestType": "VERIFY_EMAIL", "idToken": data.get("idToken")})
    return friendly_error(error) if error else None


def sign_in(email: str, password: str) -> tuple[str | None, bool, str | None]:
    """(error, verified, id_token). Unverified accounts are refused by the caller (criterion 8)."""
    if not _valid_email(email):
        return MESSAGES["email"], False, None
    if not str(password or ""):
        return MESSAGES["no_password"], False, None
    data, error = _call("signInWithPassword", {"email": email.strip().lower(), "password": password,
                                               "returnSecureToken": True})
    if error:
        return friendly_error(error), False, None
    token = data.get("idToken")
    info, error = _call("lookup", {"idToken": token})
    if error:
        return friendly_error(error), False, None
    users = info.get("users") or [{}]
    return None, bool(users[0].get("emailVerified")) or auto_verified(email), token


def send_password_reset(email: str, users: pd.DataFrame | None = None) -> str | None:
    """Emails a link to set a password.

    Students who used BookSwap before passwords (their email is on the Users tab but
    they have no Firebase account yet) get an account made for them first, with a
    random password nobody sees, so the link lets them choose their own.
    """
    if not _valid_email(email):
        return MESSAGES["reset_email"]
    email = email.strip().lower()
    if users is not None and not users.empty:
        if not name_for_email(email, users):
            if auto_verified(email):
                return MESSAGES["sign_up_first"].format(email=email)
            return MESSAGES["not_on_list"]
        _, error = _call("signUp", {"email": email, "password": secrets.token_urlsafe(24), "returnSecureToken": True})
        if error and error.split(":")[0].strip() != "EMAIL_EXISTS":
            return friendly_error(error)
    _, error = _call("sendOobCode", {"requestType": "PASSWORD_RESET", "email": email})
    if error and error.split(":")[0].strip() not in ("EMAIL_NOT_FOUND", "USER_NOT_FOUND"):
        return friendly_error(error)
    return None


def resend_verification(id_token: str) -> str | None:
    _, error = _call("sendOobCode", {"requestType": "VERIFY_EMAIL", "idToken": id_token})
    return friendly_error(error) if error else None
