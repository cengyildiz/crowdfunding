import os
import tempfile

import pytest
from werkzeug.security import generate_password_hash

# Testler gerçek fondeep.db dosyasına dokunmasın diye geçici bir veritabanı kullanılır.
# Bu satır app içe aktarılmadan önce çalışmalıdır.
os.environ["FONDEEP_DB"] = os.path.join(tempfile.mkdtemp(), "test.db")

import database  # noqa: E402
from app import app  # noqa: E402


@pytest.fixture
def client(monkeypatch):
    """Her test örnek verilerle sıfırdan kurulmuş bir veritabanıyla başlar."""
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    database.init_db(reset=True)
    app.config["TESTING"] = True
    app.config["WTF_CSRF_ENABLED"] = False
    with app.test_client() as client:
        yield client


@pytest.fixture
def count():
    def _count(table, where="1=1", params=()):
        conn = database.connect()
        n = conn.execute(f"SELECT COUNT(*) FROM {table} WHERE {where}", params).fetchone()[0]
        conn.close()
        return n

    return _count


def login(client, email="elif@fondeep.com", password=database.SAMPLE_PASSWORD, panel="destekci"):
    return client.post(
        "/giris",
        data={"email": email, "password": password, "panel": panel},
        follow_redirects=True,
    ).get_data(as_text=True)


# Demo hesaplar korunduğu için (profil değiştirilemez, kilitlenmez) profil ve
# kilit testleri bu sıradan kullanıcıyla yapılır.
USER_EMAIL = "test@ornek.com"
USER_PASSWORD = "testsifre1"
USER_NAME = "Test Kullanıcı"


def create_user(email=USER_EMAIL, password=USER_PASSWORD, name=USER_NAME):
    conn = database.connect()
    try:
        cur = conn.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
            (name, email, generate_password_hash(password)),
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def login_user(client, password=USER_PASSWORD):
    return login(client, email=USER_EMAIL, password=password)
