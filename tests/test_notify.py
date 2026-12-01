import pandas as pd

from bookswap import notify

USERS = pd.DataFrame({"Name": ["Krishna", "Nandan Anish", "Riya"],
                      "College Email": ["krishnaa31blr@xime.org", "Nandan31blr@xime.org ", ""]})
BOOK = {"Title": "Contagious", "Owner Name": "Krishna", "Exchange Type": "Swap"}


def test_finds_the_owners_college_email():
    assert notify.email_for("Krishna", USERS) == "krishnaa31blr@xime.org"
    assert notify.email_for("nandan anish", USERS) == "nandan31blr@xime.org"
    assert notify.email_for("Riya", USERS) is None          # no email on the list yet
    assert notify.email_for("Someone", USERS) is None


def test_new_request_email_names_the_book_the_requester_and_the_offer():
    subject, body = notify.new_request_message(BOOK, "Nandan Anish", "Atomic Habits")
    assert subject == 'BookSwap: Nandan Anish requested "Contagious"'
    assert "Hi Krishna," in body and '"Atomic Habits" in return' in body and notify.APP_URL in body


def test_answer_email_says_accepted_or_declined():
    s1, b1 = notify.answer_message("Contagious", "Nandan Anish", "Krishna", True)
    s2, b2 = notify.answer_message("Contagious", "Nandan Anish", "Krishna", False)
    assert "accepted" in s1 and "plan the campus handover" in b1
    assert "declined" in s2 and "wishlist" in b2


def test_nothing_is_sent_without_the_gmail_secrets_or_an_address(monkeypatch):
    monkeypatch.setattr(notify, "_secret", lambda key: None)
    assert notify.send("a@xime.org", "s", "b") is False
    monkeypatch.setattr(notify, "_secret", lambda key: "x")
    assert notify.send(None, "s", "b") is False


def test_sends_through_gmail_when_set_up(monkeypatch):
    sent = []

    class FakeSMTP:
        def __init__(self, host, port, timeout): sent.append((host, port))
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def login(self, user, password): sent.append(("login", user, password))
        def send_message(self, m): sent.append(("to", m["To"], m["Subject"]))

    monkeypatch.setattr(notify.smtplib, "SMTP_SSL", FakeSMTP)
    notify._send_now("bookswap.team@gmail.com", "abcd efgh ijkl mnop", "krishnaa31blr@xime.org", "Hi", "Body")
    assert sent == [("smtp.gmail.com", 465), ("login", "bookswap.team@gmail.com", "abcdefghijklmnop"),
                    ("to", "krishnaa31blr@xime.org", "Hi")]
