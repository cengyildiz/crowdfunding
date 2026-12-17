import time

from itsdangerous import URLSafeTimedSerializer

import app as app_module
import database
from conftest import login, verify_link


def register(client, email="yeni@ornek.com", password="123456"):
    return client.post(
        "/kayit", data={"name": "Yeni Kişi", "email": email, "password": password},
        follow_redirects=True,
    ).get_data(as_text=True)


def is_verified(email):
    conn = database.connect()
    try:
        return conn.execute("SELECT email_verified FROM users WHERE email = ?", (email,)).fetchone()[0]
    finally:
        conn.close()


def test_sample_users_are_verified(count):
    database.init_db(reset=True)
    assert count("users", "email_verified = 0") == 0


def test_register_sends_mail_and_does_not_log_in(client, outbox):
    html = register(client)
    assert "E-postanızı kontrol edin" in html
    assert len(outbox) == 1 and outbox[0]["to"] == "yeni@ornek.com"
    assert "/eposta-dogrula/" in outbox[0]["body"]
    assert is_verified("yeni@ornek.com") == 0
    with client.session_transaction() as sess:
        assert "user_id" not in sess


def test_unverified_user_cannot_log_in(client, outbox):
    register(client)
    html = login(client, email="yeni@ornek.com", password="123456")
    assert "E-posta adresinizi doğrulayın" in html
    with client.session_transaction() as sess:
        assert "user_id" not in sess


def test_wrong_password_does_not_reveal_unverified_account(client, outbox):
    register(client)
    html = login(client, email="yeni@ornek.com", password="yanlis1")
    assert "E-posta adresi veya şifre hatalı." in html


def test_verification_link_activates_account(client, outbox):
    register(client)
    html = client.get(verify_link(outbox[0]), follow_redirects=True).get_data(as_text=True)
    assert "E-posta adresiniz doğrulandı." in html
    assert is_verified("yeni@ornek.com") == 1
    assert "Bağışlarım" in login(client, email="yeni@ornek.com", password="123456")


def test_tampered_link_is_rejected(client, outbox):
    register(client)
    html = client.get(verify_link(outbox[0]) + "x", follow_redirects=True).get_data(as_text=True)
    assert "geçersiz" in html
    assert is_verified("yeni@ornek.com") == 0


def test_expired_link_is_rejected(client, outbox, monkeypatch):
    register(client)
    link = verify_link(outbox[0])
    real_time = time.time
    monkeypatch.setattr(time, "time", lambda: real_time() + app_module.VERIFY_MAX_AGE + 60)
    html = client.get(link, follow_redirects=True).get_data(as_text=True)
    monkeypatch.setattr(time, "time", real_time)
    assert "süresi dolmuş" in html
    assert is_verified("yeni@ornek.com") == 0


def test_old_email_change_link_is_invalid_after_another_change(client, outbox):
    login(client)
    client.post("/profil", data={"action": "profile", "name": "Elif", "email": "ilk@ornek.com"})
    client.post("/profil", data={"action": "profile", "name": "Elif", "email": "ikinci@ornek.com"})
    client.get(verify_link(outbox[1]))
    html = client.get(verify_link(outbox[0]), follow_redirects=True).get_data(as_text=True)
    assert "artık geçerli değil" in html
    conn = database.connect()
    try:
        assert conn.execute("SELECT email FROM users WHERE id = 1").fetchone()[0] == "ikinci@ornek.com"
    finally:
        conn.close()


def test_resend_gives_same_answer_for_any_address(client, outbox):
    register(client)
    outbox.clear()
    for email in ("yeni@ornek.com", "olmayan@ornek.com", "elif@fondeep.com"):
        html = client.post("/dogrulama-tekrar", data={"email": email}, follow_redirects=True).get_data(as_text=True)
        assert "doğrulanmamış bir hesap varsa" in html
    # Yalnızca doğrulanmamış hesaba e-posta gider.
    assert [mail["to"] for mail in outbox] == ["yeni@ornek.com"]


def test_existing_database_marks_old_users_verified(tmp_path, monkeypatch):
    import sqlite3

    old_db = tmp_path / "eski.db"
    conn = sqlite3.connect(old_db)
    conn.execute(
        "CREATE TABLE users (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,"
        " email TEXT NOT NULL UNIQUE, password_hash TEXT NOT NULL,"
        " created_at TEXT NOT NULL DEFAULT (datetime('now')))"
    )
    conn.execute("INSERT INTO users (name, email, password_hash) VALUES ('Eski', 'eski@ornek.com', 'x')")
    conn.commit()
    conn.close()

    monkeypatch.setattr(database, "DB_PATH", str(old_db))
    database.init_db()
    conn = sqlite3.connect(old_db)
    try:
        assert conn.execute("SELECT email_verified FROM users WHERE email = 'eski@ornek.com'").fetchone()[0] == 1
    finally:
        conn.close()
