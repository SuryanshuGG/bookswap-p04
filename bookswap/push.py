"""Phone notifications through the BookSwap Android app (feedback, 1 Dec).

How it works:
1. The Android app gets a notification address (an FCM token) for the phone and opens
   BookSwap with it in the link (?device=...).
2. When the student is signed in, BookSwap saves that address against their name in the
   "Devices" tab of the Google Sheet.
3. When something happens (a new request, accepted, declined), BookSwap asks Firebase Cloud
   Messaging to show a notification on every phone saved for that student.

Firebase accepts the message because BookSwap's service account (already in Streamlit
Secrets) has the "Firebase Cloud Messaging API Admin" role on the Firebase project.
No new password or key is needed. If anything is missing, nothing is sent.
"""
from __future__ import annotations

import json
import logging
import re
import threading
from datetime import datetime
from zoneinfo import ZoneInfo

import streamlit as st

from bookswap import sheet_tabs

DEVICES_TAB = "Devices"
DEVICE_COLUMNS = ["Token", "Student", "Updated"]
FCM_SCOPE = "https://www.googleapis.com/auth/firebase.messaging"
DEFAULT_PROJECT = "bookswap-p04"
_TOKEN_PATTERN = re.compile(r"^[A-Za-z0-9_:\-]{50,4096}$")
log = logging.getLogger("bookswap.push")


def _secret(key: str):
    try:
        return st.secrets[key]
    except Exception:
        return None


def valid_token(token) -> bool:
    """FCM tokens are long strings of letters, digits, ':' '_' and '-'."""
    return isinstance(token, str) and bool(_TOKEN_PATTERN.match(token))


# ---------- Which phones belong to which student ----------

def devices():
    return sheet_tabs.load(DEVICES_TAB, DEVICE_COLUMNS)


def register_plan(token: str, student: str, current) -> tuple[str, dict | list] | None:
    """What to save: ("update", changes) for a known phone, ("append", row) for a new one, None if nothing changes."""
    if not valid_token(token) or not student:
        return None
    now = datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%Y-%m-%d %H:%M")
    match = current[current["Token"] == token]
    if match.empty:
        return "append", [token, student, now]
    if match.iloc[0]["Student"] == student:
        return None
    return "update", {"Student": student, "Updated": now}     # the phone now belongs to someone else


def register_device(token: str, student: str) -> None:
    plan = register_plan(token, student, devices())
    if plan is None:
        return
    kind, value = plan
    if kind == "append":
        sheet_tabs.append(DEVICES_TAB, DEVICE_COLUMNS, value)
    else:
        sheet_tabs.update(DEVICES_TAB, DEVICE_COLUMNS, token, value)


def forget_device(token: str) -> None:
    """After sign out, that phone gets no more notifications for the student."""
    if valid_token(token) and not devices()[lambda d: d["Token"] == token].empty:
        sheet_tabs.update(DEVICES_TAB, DEVICE_COLUMNS, token, {"Student": ""})


def tokens_for(student: str, current=None) -> list[str]:
    current = devices() if current is None else current
    wanted = str(student).strip().lower()
    rows = current[current["Student"].str.strip().str.lower() == wanted]
    return [t for t in rows["Token"].tolist() if valid_token(t)]


# ---------- Sending ----------

def fcm_message(token: str, title: str, body: str) -> dict:
    return {"message": {
        "token": token,
        "notification": {"title": title, "body": body},
        "android": {"priority": "high",
                    "notification": {"channel_id": "requests", "icon": "ic_stat_book", "color": "#2FB487"}},
        "data": {"title": title, "body": body},
    }}


@st.cache_resource(show_spinner=False)
def _session():
    """An authorised connection to Firebase, using BookSwap's service account."""
    key_text = _secret("service_account_json")
    if not key_text:
        return None
    from google.auth.transport.requests import AuthorizedSession
    from google.oauth2 import service_account

    credentials = service_account.Credentials.from_service_account_info(json.loads(key_text), scopes=[FCM_SCOPE])
    return AuthorizedSession(credentials)


def _send_now(session, project: str, tokens: list[str], title: str, body: str) -> None:
    url = f"https://fcm.googleapis.com/v1/projects/{project}/messages:send"
    for token in tokens:
        try:
            reply = session.post(url, json=fcm_message(token, title, body), timeout=15)
            if reply.status_code == 404:          # app uninstalled: stop using that phone
                forget_device(token)
            elif reply.status_code >= 300:
                log.warning("Notification not sent (%s): %s", reply.status_code, reply.text[:200])
        except Exception as error:                # a notification problem must never break the app
            log.warning("Notification not sent: %s", type(error).__name__)


def send(student: str, title: str, body: str) -> bool:
    """Notify every phone saved for the student, in the background. False if nothing to send."""
    try:
        tokens = tokens_for(student)
        session = _session() if tokens else None
    except Exception as error:
        log.warning("Notifications unavailable: %s", type(error).__name__)
        return False
    if not tokens or session is None:
        return False
    project = _secret("firebase_project_id") or DEFAULT_PROJECT
    threading.Thread(target=_send_now, args=(session, project, tokens, title, body), daemon=True).start()
    return True
