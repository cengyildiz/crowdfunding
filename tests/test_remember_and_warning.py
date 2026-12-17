import time

import app as app_module
from conftest import login

IDLE = app_module.SESSION_IDLE_MINUTES * 60


def login_remember(client, email="elif@fondeep.com"):
    return client.post(
        "/giris",
        data={"email": email, "password": "fondeep123", "panel": "destekci", "remember": "1"},
        follow_redirects=True,
    )


def set_last_active(client, seconds_ago):
    with client.session_transaction() as sess:
        sess["last_active"] = time.time() - seconds_ago


def session_cookie(response):
    return next(h for h in response.headers.getlist("Set-Cookie") if h.startswith("session="))


# --- Beni hatırla -------------------------------------------------------------
def test_login_page_has_remember_checkbox(client):
    assert 'name="remember"' in client.get("/giris").get_data(as_text=True)


def test_normal_login_uses_browser_session_cookie(client):
    response = client.post("/giris", data={"email": "elif@fondeep.com", "password": "fondeep123"})
    assert "Expires=" not in session_cookie(response)


def test_remember_login_sets_long_lived_cookie(client):
    response = client.post(
        "/giris", data={"email": "elif@fondeep.com", "password": "fondeep123", "remember": "1"}
    )
    assert "Expires=" in session_cookie(response)


def test_remembered_session_survives_idle_timeout(client):
    login_remember(client)
    set_last_active(client, IDLE + 60 * 60)
    assert client.get("/panel").status_code == 200


def test_normal_session_still_times_out(client):
    login(client)
    set_last_active(client, IDLE + 60)
    assert client.get("/panel").status_code == 302


def test_password_change_keeps_remember_choice(client):
    login_remember(client)
    client.post("/profil", data={
        "action": "password", "current_password": "fondeep123",
        "new_password": "yenisifre1", "confirm_password": "yenisifre1",
    })
    with client.session_transaction() as sess:
        assert sess["remember"] is True


# --- Zaman aşımı uyarısı ------------------------------------------------------
def test_status_when_logged_out(client):
    assert client.get("/oturum/durum").get_json() == {"logged_in": False}


def test_status_reports_seconds_left(client):
    login(client)
    set_last_active(client, 100)
    left = client.get("/oturum/durum").get_json()["seconds_left"]
    assert IDLE - 105 <= left <= IDLE - 95


def test_status_does_not_extend_session(client):
    login(client)
    set_last_active(client, 100)
    client.get("/oturum/durum")
    with client.session_transaction() as sess:
        assert time.time() - sess["last_active"] >= 99


def test_status_after_timeout_logs_out(client):
    login(client)
    set_last_active(client, IDLE + 1)
    assert client.get("/oturum/durum").get_json() == {"logged_in": False}


def test_status_for_remembered_session_has_no_limit(client):
    login_remember(client)
    assert client.get("/oturum/durum").get_json() == {"logged_in": True, "seconds_left": None}


def test_extend_resets_timer(client):
    login(client)
    set_last_active(client, IDLE - 30)
    data = client.post("/oturum/uzat").get_json()
    assert data["seconds_left"] >= IDLE - 2


def test_extend_requires_login(client):
    assert client.post("/oturum/uzat").status_code == 401


def test_warning_dialog_only_for_normal_sessions(client):
    assert "session-warning" not in client.get("/").get_data(as_text=True)
    login(client)
    assert 'id="session-warning"' in client.get("/").get_data(as_text=True)
    client.get("/cikis")
    login_remember(client)
    assert 'id="session-warning"' not in client.get("/").get_data(as_text=True)


def test_extend_requires_csrf_token(client):
    login(client)
    app_module.app.config["WTF_CSRF_ENABLED"] = True
    try:
        response = client.post("/oturum/uzat")
    finally:
        app_module.app.config["WTF_CSRF_ENABLED"] = False
    assert response.status_code != 200
