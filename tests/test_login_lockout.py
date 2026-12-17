import time

import app as app_module
from conftest import login

MAX = app_module.MAX_LOGIN_ATTEMPTS


def fail(client, email="elif@fondeep.com", times=1):
    html = ""
    for _ in range(times):
        html = login(client, email=email, password="yanlis-sifre")
    return html


def is_logged_in(client):
    with client.session_transaction() as sess:
        return "user_id" in sess


def test_few_failures_still_allow_login(client):
    fail(client, times=MAX - 1)
    assert "Bağışlarım" in login(client)


def test_remaining_attempts_are_shown_near_the_limit(client):
    assert "Kalan deneme" not in fail(client, times=MAX - 3)
    assert "Kalan deneme hakkı: 2" in fail(client)
    assert "Kalan deneme hakkı: 1" in fail(client)


def test_account_locks_after_max_failures(client):
    html = fail(client, times=MAX)
    assert "girişe kapatıldı" in html
    # Kilitliyken doğru şifre de kabul edilmez.
    response = client.post("/giris", data={"email": "elif@fondeep.com", "password": "fondeep123"})
    assert response.status_code == 429
    assert "dakika sonra tekrar deneyin" in response.get_data(as_text=True)
    assert not is_logged_in(client)


def test_lock_only_affects_that_email(client):
    fail(client, times=MAX)
    assert "Bağışlarım" in login(client, email="can@fondeep.com")


def test_lock_expires(client, monkeypatch):
    fail(client, times=MAX)
    real_time = time.time
    monkeypatch.setattr(time, "time", lambda: real_time() + app_module.LOCK_MINUTES * 60 + 1)
    assert "Bağışlarım" in login(client)


def test_success_resets_counter(client):
    fail(client, times=MAX - 1)
    login(client)
    client.get("/cikis")
    # Sayım sıfırlandığı için yeniden MAX - 1 hata yapılabilir.
    assert "girişe kapatıldı" not in fail(client, times=MAX - 1)
    assert "Bağışlarım" in login(client)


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
    response = client.post("/giris", data={"email": "ELIF@Fondeep.com", "password": "fondeep123"})
    assert response.status_code == 429
