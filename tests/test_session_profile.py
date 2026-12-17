import time

import database
from app import app
from conftest import login


def fetch_one(sql, params=()):
    conn = database.connect()
    try:
        return conn.execute(sql, params).fetchone()
    finally:
        conn.close()


# --- Oturum zaman aşımı ----------------------------------------------------
def test_session_expires_after_inactivity(client):
    login(client)
    assert client.get("/panel").status_code == 200
    with client.session_transaction() as sess:
        sess["last_active"] = time.time() - 31 * 60
    response = client.get("/panel", follow_redirects=True)
    assert "oturumunuz kapatıldı" in response.get_data(as_text=True)
    with client.session_transaction() as sess:
        assert "user_id" not in sess


def test_active_session_is_kept(client):
    login(client)
    with client.session_transaction() as sess:
        sess["last_active"] = time.time() - 5 * 60
    assert client.get("/panel").status_code == 200


def test_session_cookie_settings():
    assert app.config["SESSION_COOKIE_HTTPONLY"] is True
    assert app.config["SESSION_COOKIE_SAMESITE"] == "Lax"


# --- Profil ve şifre güncelleme ---------------------------------------------
def test_profile_requires_login(client):
    assert client.get("/profil").status_code == 302


def test_update_profile(client):
    login(client)
    client.post("/profil", data={"action": "profile", "name": "Elif Y.", "email": "Yeni@Fondeep.com"})
    row = fetch_one("SELECT name, email FROM users WHERE id = 1")
    assert (row["name"], row["email"]) == ("Elif Y.", "yeni@fondeep.com")


def test_profile_rejects_taken_email(client):
    login(client)
    html = client.post(
        "/profil", data={"action": "profile", "name": "Elif", "email": "can@fondeep.com"}
    ).get_data(as_text=True)
    assert "kayıtlı bir hesap var" in html


def test_change_password(client):
    login(client)
    client.post("/profil", data={
        "action": "password", "current_password": database.SAMPLE_PASSWORD,
        "new_password": "yenisifre1", "confirm_password": "yenisifre1",
    })
    client.get("/cikis")
    assert "hatalı" in login(client, password=database.SAMPLE_PASSWORD)
    assert "hatalı" not in login(client, password="yenisifre1")


def test_change_password_errors(client):
    login(client)
    html = client.post("/profil", data={
        "action": "password", "current_password": "yanlis",
        "new_password": "abc", "confirm_password": "abd",
    }).get_data(as_text=True)
    assert "Mevcut şifreniz hatalı" in html
    assert "en az 6 karakter" in html
    html = client.post("/profil", data={
        "action": "password", "current_password": database.SAMPLE_PASSWORD,
        "new_password": "yenisifre1", "confirm_password": "baskasifre",
    }).get_data(as_text=True)
    assert "aynı değil" in html


# --- Üst menüdeki profil düğmesi --------------------------------------------
def test_header_shows_profile_chip_with_name(client):
    assert "profile-chip" not in client.get("/").get_data(as_text=True)
    login(client)
    html = client.get("/").get_data(as_text=True)
    assert 'class="profile-chip' in html
    assert 'href="/profil"' in html
    assert "Elif Yılmaz" in html
    assert ">EY<" in html  # ad ve soyadın baş harfleri
