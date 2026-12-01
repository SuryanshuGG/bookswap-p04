"""Email alerts so a request isn't missed until someone opens the app (feedback, 1 Dec).

- The owner gets an email the moment someone requests their book.
- The requester gets an email when the owner accepts or declines.

Emails go out from the team's Gmail account. Its address and Gmail app password
live only in Streamlit Secrets (smtp_user, smtp_password). Without them the app
works exactly as before and simply sends nothing.
"""
from __future__ import annotations

import logging
import smtplib
import threading
from email.message import EmailMessage

import streamlit as st

APP_URL = "https://bookswap-p04-atuq2z9hmqnqmnc3rvgxzt.streamlit.app/"
log = logging.getLogger("bookswap.notify")


def _secret(key: str) -> str | None:
    try:
        value = st.secrets[key]
    except Exception:
        return None
    return str(value).strip() if value else None


def enabled() -> bool:
    return bool(_secret("smtp_user") and _secret("smtp_password"))


def email_for(name: str, users) -> str | None:
    """The student's college email from the Users list, or None if it isn't there."""
    if users is None or users.empty or "College Email" not in users:
        return None
    match = users[users["Name"].astype(str).str.strip().str.lower() == str(name).strip().lower()]
    if match.empty:
        return None
    email = str(match.iloc[0]["College Email"]).strip().lower()
    return email if "@" in email else None


def new_request_message(book, requester: str, offered_title: str | None = None) -> tuple[str, str]:
    subject = f"BookSwap: {requester} requested \"{book['Title']}\""
    lines = [f"Hi {book['Owner Name']},", "",
             f"{requester} has requested your book \"{book['Title']}\" ({book['Exchange Type']})."]
    if offered_title:
        lines.append(f"They offer \"{offered_title}\" in return.")
    lines += ["", "Open BookSwap, go to My Listings, and tap Accept or Decline:", APP_URL, "",
              "BookSwap, XIME Bangalore"]
    return subject, "\n".join(lines)


def answer_message(book_title: str, requester: str, owner: str, accepted: bool) -> tuple[str, str]:
    word = "accepted" if accepted else "declined"
    subject = f"BookSwap: your request for \"{book_title}\" was {word}"
    if accepted:
        next_step = "Open BookSwap, go to My Requests, and plan the campus handover with them:"
    else:
        next_step = "Other copies may be available. Search BookSwap or add it to your wishlist:"
    body = "\n".join([f"Hi {requester},", "", f"{owner} has {word} your request for \"{book_title}\".", "",
                      next_step, APP_URL, "", "BookSwap, XIME Bangalore"])
    return subject, body


def _send_now(sender: str, password: str, to: str, subject: str, body: str) -> None:
    message = EmailMessage()
    message["From"] = f"BookSwap <{sender}>"
    message["To"] = to
    message["Subject"] = subject
    message.set_content(body)
    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=20) as server:
            server.login(sender, password.replace(" ", ""))
            server.send_message(message)
    except Exception as error:      # an email problem must never break the app
        log.warning("Email to %s not sent: %s", to, type(error).__name__)


def send(to: str | None, subject: str, body: str) -> bool:
    """Sends in the background so the screen doesn't wait. Returns False if not set up or no address."""
    sender, password = _secret("smtp_user"), _secret("smtp_password")
    if not (to and sender and password):
        return False
    threading.Thread(target=_send_now, args=(sender, password, to, subject, body), daemon=True).start()
    return True
