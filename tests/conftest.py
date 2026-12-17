import os
import tempfile

import pytest

# Testler gerçek fondeep.db dosyasına dokunmasın diye geçici bir veritabanı kullanılır.
# Bu satır app içe aktarılmadan önce çalışmalıdır.
os.environ["FONDEEP_DB"] = os.path.join(tempfile.mkdtemp(), "test.db")

import database  # noqa: E402
import mailer  # noqa: E402
from app import app  # noqa: E402


@pytest.fixture
def client(monkeypatch):
    """Her test örnek verilerle sıfırdan kurulmuş bir veritabanıyla başlar."""
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("MAIL_SERVER", raising=False)
    database.init_db(reset=True)
    app.config["TESTING"] = True
    app.config["WTF_CSRF_ENABLED"] = False
    with app.test_client() as client:
        yield client


@pytest.fixture
def outbox(monkeypatch):
    """Gönderilen e-postaları gerçekten göndermek yerine bir listede toplar."""
    sent = []

    def fake_send(to, subject, body):
        sent.append({"to": to, "subject": subject, "body": body})
        return True

    monkeypatch.setattr(mailer, "send_email", fake_send)
    return sent


def verify_link(mail):
    """E-postadaki doğrulama bağlantısının yolunu döndürür."""
    import re

    return re.search(r"http://localhost(/eposta-dogrula/\S+)", mail["body"]).group(1)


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
