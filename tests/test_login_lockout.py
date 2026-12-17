import time

import pytest

import app as app_module
import database
from conftest import USER_EMAIL, USER_PASSWORD, create_user, login

MAX = app_module.MAX_LOGIN_ATTEMPTS


@pytest.fixture(autouse=True)
def user(client):
    create_user()


def login_ok(client, email=USER_EMAIL):
    password = database.SAMPLE_PASSWORD if email in database.DEMO_EMAILS else USER_PASSWORD
    return login(client, email=email, password=password)


def fail(client, email=USER_EMAIL, times=1):
    html = ""
    for _ in range(times):
        html = login(client, email=email, password="yanlis-sifre")
    return html


def is_logged_in(client):
    with client.session_transaction() as sess:
        return "user_id" in sess


def test_few_failures_still_allow_login(client):
    fail(client, times=MAX - 1)
    assert "Bağışlarım" in login_ok(client)


def test_remaining_attempts_are_shown_near_the_limit(client):
    assert "Kalan deneme" not in fail(client, times=MAX - 3)
    assert "Kalan deneme hakkı: 2" in fail(client)
    assert "Kalan deneme hakkı: 1" in fail(client)


def test_account_locks_after_max_failures(client):
    html = fail(client, times=MAX)
    assert "girişe kapatıldı" in html
    # Kilitliyken doğru şifre de kabul edilmez.
    response = client.post("/giris", data={"email": USER_EMAIL, "password": USER_PASSWORD})
    assert response.status_code == 429
    assert "dakika sonra tekrar deneyin" in response.get_data(as_text=True)
    assert not is_logged_in(client)


def test_lock_only_affects_that_email(client):
    fail(client, times=MAX)
    assert "Bağışlarım" in login_ok(client, email="can@fondeep.com")


def test_lock_expires(client, monkeypatch):
    fail(client, times=MAX)
    real_time = time.time
    monkeypatch.setattr(time, "time", lambda: real_time() + app_module.LOCK_MINUTES * 60 + 1)
    assert "Bağışlarım" in login_ok(client)


def test_success_resets_counter(client):
    fail(client, times=MAX - 1)
    login_ok(client)
    client.get("/cikis")
    # Sayım sıfırlandığı için yeniden MAX - 1 hata yapılabilir.
    assert "girişe kapatıldı" not in fail(client, times=MAX - 1)
    assert "Bağışlarım" in login_ok(client)


def test_old_failures_outside_window_are_forgotten(client, monkeypatch):
    fail(client, times=MAX - 1)
    real_time = time.time
    monkeypatch.setattr(time, "time", lambda: real_time() + app_module.ATTEMPT_WINDOW_MINUTES * 60 + 1)
    assert "girişe kapatıldı" not in fail(client)


def test_unknown_email_is_locked_the_same_way(client):
    # Kayıtlı olmayan bir adres de aynı şekilde kilitlenir; mesajlardan hesabın var olup
    # olmadığı anlaşılamaz.
    html = fail(client, email="olmayan@ornek.com", times=MAX)
    assert "girişe kapatıldı" in html
    response = client.post("/giris", data={"email": "olmayan@ornek.com", "password": "x"})
    assert response.status_code == 429


def test_email_case_does_not_bypass_lock(client):
    fail(client, times=MAX)
    response = client.post("/giris", data={"email": "TEST@Ornek.com", "password": USER_PASSWORD})
    assert response.status_code == 429


# --- Ortak demo hesapları ---------------------------------------------------
def test_demo_account_is_never_locked(client, count):
    html = fail(client, email="elif@fondeep.com", times=MAX + 2)
    assert "girişe kapatıldı" not in html
    assert "Kalan deneme" not in html
    assert "E-posta adresi veya şifre hatalı" in html
    assert count("login_attempts", "email = ?", ("elif@fondeep.com",)) == 0
    assert "Bağışlarım" in login_ok(client, email="elif@fondeep.com")


def test_demo_lock_exemption_ignores_email_case(client):
    fail(client, email="Elif@Fondeep.com", times=MAX)
    assert "Bağışlarım" in login_ok(client, email="elif@fondeep.com")
