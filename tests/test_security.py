import database
from app import app


def test_form_without_csrf_token_is_rejected(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    database.init_db(reset=True)
    app.config["TESTING"] = True
    app.config["WTF_CSRF_ENABLED"] = True
    try:
        with app.test_client() as client:
            before = database.connect().execute("SELECT COUNT(*) FROM donations").fetchone()[0]
            html = client.post(
                "/projeler/5/bagis", data={"amount": "100"}, follow_redirects=True
            ).get_data(as_text=True)
            after = database.connect().execute("SELECT COUNT(*) FROM donations").fetchone()[0]
    finally:
        app.config["WTF_CSRF_ENABLED"] = False
    assert after == before
    assert "Formun süresi doldu" in html
