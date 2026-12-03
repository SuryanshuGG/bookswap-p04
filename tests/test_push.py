import pandas as pd

from bookswap import push

TOKEN = "dGVzdDp0b2tlbl9mb3Jfa3Jpc2huYV9waG9uZV8x" + "A" * 60
OTHER = "b3RoZXI6cGhvbmVfdG9rZW5fZm9yX25hbmRhbl8x" + "B" * 60
DEVICES = pd.DataFrame({"Token": [TOKEN, OTHER], "Student": ["Krishna", "Nandan Anish"], "Updated": ["", ""]})


def test_only_real_looking_phone_addresses_are_accepted():
    assert push.valid_token(TOKEN)
    assert not push.valid_token("") and not push.valid_token(None)
    assert not push.valid_token("short") and not push.valid_token("<script>" + "a" * 80)


def test_a_new_phone_is_added_and_a_known_one_is_left_alone():
    new = "bmV3OnBob25l" + "C" * 80
    kind, row = push.register_plan(new, "Riya", DEVICES)
    assert kind == "append" and row[:2] == [new, "Riya"]
    assert push.register_plan(TOKEN, "Krishna", DEVICES) is None


def test_a_phone_that_changes_hands_moves_to_the_new_student():
    kind, changes = push.register_plan(TOKEN, "Suryanshu", DEVICES)
    assert kind == "update" and changes["Student"] == "Suryanshu"


def test_finds_the_phones_for_a_student():
    assert push.tokens_for("krishna", DEVICES) == [TOKEN]
    assert push.tokens_for("Riya", DEVICES) == []


def test_notification_uses_the_book_requests_channel():
    msg = push.fcm_message(TOKEN, "New request", "Nandan requested Contagious")["message"]
    assert msg["token"] == TOKEN and msg["notification"]["title"] == "New request"
    assert msg["android"]["notification"]["channel_id"] == "requests" and msg["android"]["priority"] == "high"


def test_sends_to_firebase_and_forgets_uninstalled_phones(monkeypatch):
    calls, forgotten = [], []

    class Reply:
        def __init__(self, code): self.status_code, self.text = code, ""

    class Session:
        def post(self, url, json, timeout):
            calls.append((url, json["message"]["token"]))
            return Reply(404 if json["message"]["token"] == OTHER else 200)

    monkeypatch.setattr(push, "forget_device", forgotten.append)
    push._send_now(Session(), "bookswap-p04", [TOKEN, OTHER], "t", "b")
    assert calls[0][0] == "https://fcm.googleapis.com/v1/projects/bookswap-p04/messages:send"
    assert forgotten == [OTHER]
