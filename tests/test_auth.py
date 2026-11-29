"""Tests for verified sign-up and sign-in (BS-40, story P04-US09 criteria 7 to 9)."""

import pandas as pd

from bookswap import auth

USERS = pd.DataFrame([["Krishna", "Builder", "", "31106"], ["Riya", "Scrum Master", "riya31blr@xime.org", ""]],
                     columns=["Name", "Role", "College Email", "Roll Number"])


def test_sign_up_needs_xime_email_and_password():  # criterion 7
    assert auth.check_sign_up("Krishna", "31106", "k@gmail.com", "secret12", USERS) == auth.MESSAGES["email"]
    assert auth.check_sign_up("Krishna", "31106", "krishna@xime.org", "123", USERS) == auth.MESSAGES["password"]
    assert auth.check_sign_up("Krishna", "31106", "krishna@xime.org", "secret12", USERS) is None


def test_only_approved_name_and_roll_number():  # criterion 9
    assert auth.check_sign_up("Stranger", "99999", "s@xime.org", "secret12", USERS) == auth.MESSAGES["not_approved"]
    assert auth.check_sign_up("Krishna", "11111", "krishna@xime.org", "secret12", USERS) == auth.MESSAGES["not_approved"]
    assert auth.check_sign_up("Krishna", "31106", "riya31blr@xime.org", "secret12", USERS) == auth.MESSAGES["email_taken"]


def test_unverified_and_wrong_password(monkeypatch):  # criterion 8
    calls = {}

    def fake(action, body):
        calls[action] = body
        if action == "signInWithPassword":
            return ({}, "INVALID_LOGIN_CREDENTIALS") if body["password"] == "wrong" else ({"idToken": "t"}, None)
        if action == "lookup":
            return {"users": [{"emailVerified": False}]}, None
        return {}, None

    monkeypatch.setattr(auth, "_call", fake)
    assert auth.sign_in("krishna@xime.org", "wrong")[0].startswith("Wrong email or password.")
    error, verified, token = auth.sign_in("krishna@xime.org", "secret12")
    assert error is None and verified is False and token == "t"
    assert auth.sign_in("krishna@gmail.com", "secret12")[0] == auth.MESSAGES["email"]


def test_create_account_sends_verification(monkeypatch):  # criterion 7
    calls = []
    monkeypatch.setattr(auth, "_call", lambda action, body: (calls.append((action, body)) or ({"idToken": "t"}, None)))
    assert auth.create_account("krishna@xime.org", "secret12") is None
    assert [a for a, _ in calls] == ["signUp", "sendOobCode"]
    assert calls[1][1] == {"requestType": "VERIFY_EMAIL", "idToken": "t"}


def test_firebase_errors_in_plain_words():
    assert auth.friendly_error("WEAK_PASSWORD : Password should be at least 6 characters").startswith("Use a password")
    assert auth.friendly_error("EMAIL_EXISTS") == auth.FIREBASE_ERRORS["EMAIL_EXISTS"]


def test_empty_password_is_caught_before_firebase(monkeypatch):
    monkeypatch.setattr(auth, "_call", lambda *a, **k: (_ for _ in ()).throw(AssertionError("no call")))
    assert auth.sign_in("krishna@xime.org", "")[0] == auth.MESSAGES["no_password"]


def test_new_firebase_codes_have_plain_messages():
    for code in ("MISSING_PASSWORD", "PASSWORD_LOGIN_DISABLED", "CONFIGURATION_NOT_FOUND", "USER_NOT_FOUND", "NETWORK"):
        assert "Something went wrong" not in auth.friendly_error(code)
    assert "key" in auth.friendly_error("API key not valid. Please pass a valid API key.")


def test_unknown_code_is_shown_not_hidden():
    assert "SOME_NEW_CODE" in auth.friendly_error("SOME_NEW_CODE : details")


def test_password_reset_needs_an_email_and_hides_whether_account_exists(monkeypatch):
    assert auth.send_password_reset("") == auth.MESSAGES["reset_email"]
    sent = {}
    monkeypatch.setattr(auth, "_call", lambda action, body: (sent.update(body) or {}, "EMAIL_NOT_FOUND"))
    assert auth.send_password_reset("Krishna@XIME.org") is None
    assert sent == {"requestType": "PASSWORD_RESET", "email": "krishna@xime.org"}


def test_key_pasted_with_spaces_or_quotes_still_works(monkeypatch):
    monkeypatch.setattr(auth.st, "secrets", {"firebase_api_key": '  "AIzaKEY123"\n'})
    assert auth._secret("firebase_api_key") == "AIzaKEY123"


def test_network_failure_says_why():
    assert "(URLError)" in auth.friendly_error("NETWORK: URLError")


def test_batch_emails_count_as_verified(monkeypatch):
    def fake(action, body):
        if action == "signInWithPassword":
            return {"idToken": "t"}, None
        return {"users": [{"emailVerified": False}]}, None
    monkeypatch.setattr(auth, "_call", fake)
    assert auth.sign_in("krishnaa31blr@xime.org", "secret12")[1] is True
    assert auth.sign_in("someone@xime.org", "secret12")[1] is False


def test_batch_sign_up_sends_no_verification_email(monkeypatch):
    calls = []
    monkeypatch.setattr(auth, "_call", lambda action, body: (calls.append(action) or {"idToken": "t"}, None))
    assert auth.create_account("jupalle31blr@xime.org", "secret12") is None
    assert calls == ["signUp"]


OLD_USERS = pd.DataFrame({"Name": ["Krishna"], "College Email": ["krishnaa31blr@xime.org"]})


def test_forgot_password_creates_account_for_old_user_then_sends_link(monkeypatch):
    calls = []
    monkeypatch.setattr(auth, "_call", lambda action, body: (calls.append((action, body.get("requestType"))) or {}, None))
    assert auth.send_password_reset("KrishnaA31blr@xime.org", OLD_USERS) is None
    assert calls == [("signUp", None), ("sendOobCode", "PASSWORD_RESET")]


def test_forgot_password_for_existing_account_still_sends_link(monkeypatch):
    def fake(action, body):
        return ({}, "EMAIL_EXISTS") if action == "signUp" else ({}, None)
    monkeypatch.setattr(auth, "_call", fake)
    assert auth.send_password_reset("krishnaa31blr@xime.org", OLD_USERS) is None


def test_forgot_password_refuses_email_not_on_users_tab(monkeypatch):
    monkeypatch.setattr(auth, "_call", lambda *a: (_ for _ in ()).throw(AssertionError("no call")))
    assert auth.send_password_reset("stranger@xime.org", OLD_USERS) == auth.MESSAGES["not_on_list"]


def test_any_batch_student_can_sign_up():
    assert auth.check_sign_up("Bipasa Adhya", "31057", "bipasa31blr@xime.org", "secret12", USERS) is None


def test_outside_the_batch_is_refused():
    assert auth.check_sign_up("Someone", "29001", "someone31blr@xime.org", "secret12", USERS) == auth.MESSAGES["not_approved"]
    assert auth.check_sign_up("Someone", "31001", "someone@xime.org", "secret12", USERS) == auth.MESSAGES["not_approved"]


def test_email_already_used_by_someone_else_is_refused():
    assert auth.check_sign_up("Bipasa", "31057", "riya31blr@xime.org", "secret12", USERS) == auth.MESSAGES["email_taken"]


def test_forgot_password_for_new_batch_email_says_create_account(monkeypatch):
    monkeypatch.setattr(auth, "_call", lambda *a: (_ for _ in ()).throw(AssertionError("no call")))
    assert "Create account" in auth.send_password_reset("bipasa31blr@xime.org", OLD_USERS)
