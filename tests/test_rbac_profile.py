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


# --- Rol tabanlı erişim -----------------------------------------------------
def test_admin_account_exists(count):
    assert count("users", "role = 'admin'") == 1


def test_guest_cannot_open_admin_panel(client):
    response = client.get("/yonetim")
    assert response.status_code == 302
    assert "/giris" in response.headers["Location"]


def test_normal_user_gets_403_on_admin_pages(client, count):
    login(client)
    assert client.get("/yonetim").status_code == 403
    before = count("projects")
    assert client.post("/yonetim/proje/1/sil").status_code == 403
    assert client.post("/yonetim/kullanici/1/rol", data={"role": "admin"}).status_code == 403
    assert count("projects") == before
    assert count("users", "role = 'admin'") == 1


def test_admin_can_open_panel_and_delete_project(client, count):
    login(client, email=database.ADMIN_EMAIL)
    html = client.get("/yonetim").get_data(as_text=True)
    assert "Yönetim paneli" in html
    before = count("projects")
    client.post("/yonetim/proje/1/sil", follow_redirects=True)
    assert count("projects") == before - 1
    assert count("donations", "project_id = 1") == 0


def test_admin_can_promote_user_but_not_remove_last_admin(client, count):
    login(client, email=database.ADMIN_EMAIL)
    admin_id = fetch_one("SELECT id FROM users WHERE email = ?", (database.ADMIN_EMAIL,))[0]
    html = client.post(
        f"/yonetim/kullanici/{admin_id}/rol", data={"role": "user"}, follow_redirects=True
    ).get_data(as_text=True)
    assert "en az bir yönetici" in html
    assert count("users", "role = 'admin'") == 1

    client.post("/yonetim/kullanici/1/rol", data={"role": "admin"})
    assert count("users", "role = 'admin'") == 2


def test_admin_can_edit_other_users_project(client):
    login(client, email=database.ADMIN_EMAIL)
    assert client.get("/projeler/1/duzenle").status_code == 200


def test_user_still_cannot_edit_other_users_project(client):
    login(client, email="burak@fondeep.com")
    assert client.get("/projeler/1/duzenle").status_code == 403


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
