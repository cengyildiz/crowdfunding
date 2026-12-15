import app as app_module


def test_page_works_without_api_key(client):
    html = client.get("/projeler/1").get_data(as_text=True)
    assert "Akıllı Sulama Sistemi" in html


def test_summary_is_saved_and_api_called_once(client, monkeypatch):
    calls = []

    def fake_analyze(title, goal, description):
        calls.append(title)
        return {"ozet": "Kısa test özeti.", "amac": "acik", "butce": "eksik",
                "takvim": "acik", "yorum": "Bütçe dağılımını ekleyin."}

    monkeypatch.setattr(app_module, "analyze_project", fake_analyze)
    html = client.get("/projeler/1").get_data(as_text=True)
    assert "Kısa test özeti." in html
    assert "Bütçe dağılımını ekleyin." in html
    client.get("/projeler/1")
    assert len(calls) == 1


def test_fallback_model_is_used_when_first_fails(monkeypatch):
    import ai
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.delenv("GEMINI_MODEL", raising=False)
    asked = []

    def fake_ask(model, prompt, api_key):
        asked.append(model)
        return None if model == ai.DEFAULT_MODEL else {"ozet": "Yedek modelden özet."}

    monkeypatch.setattr(ai, "ask_model", fake_ask)
    assert ai.analyze_project("Test", 1000, "Açıklama")["ozet"] == "Yedek modelden özet."
    assert asked == [ai.DEFAULT_MODEL, ai.FALLBACK_MODEL]


def test_wrong_key_does_not_try_fallback(monkeypatch):
    import ai
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    asked = []

    def fake_ask(model, prompt, api_key):
        asked.append(model)
        return "stop"

    monkeypatch.setattr(ai, "ask_model", fake_ask)
    assert ai.analyze_project("Test", 1000, "Açıklama") is None
    assert len(asked) == 1
