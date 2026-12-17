from conftest import login


def test_project_list_shows_all_projects(client):
    html = client.get("/projeler").get_data(as_text=True)
    assert "15 proje" in html


def test_search_returns_only_matching_project(client):
    html = client.get("/projeler?q=Sulama").get_data(as_text=True)
    assert "Akıllı Sulama Sistemi" in html
    assert "Köy Okuluna Kütüphane" not in html


def test_category_filter(client):
    html = client.get("/projeler?kategori=Sanat").get_data(as_text=True)
    assert "Sessiz Liman" in html
    assert "Akıllı Sulama Sistemi" not in html


def test_unknown_project_returns_404(client):
    assert client.get("/projeler/999").status_code == 404


def test_create_project(client, count):
    login(client)
    before = count("projects")
    client.post(
        "/proje-olustur",
        data={
            "title": "Test Projesi",
            "short_desc": "Test için oluşturulan proje.",
            "description": "Bu proje test sırasında oluşturuldu.",
            "category": "Teknoloji",
            "goal_amount": "1000",
            "deadline": "2099-01-01",
            "funding_type": "flexible",
        },
        follow_redirects=True,
    )
    assert count("projects") == before + 1
    assert "Test Projesi" in client.get("/panel/girisimci", follow_redirects=True).get_data(as_text=True)


def test_invalid_project_is_not_saved(client, count):
    login(client)
    before = count("projects")
    client.post(
        "/proje-olustur",
        data={"title": "Eksik", "goal_amount": "-5", "deadline": "2000-01-01"},
        follow_redirects=True,
    )
    assert count("projects") == before


def test_owner_can_edit_project(client):
    login(client)  # Elif, 1 numaralı projenin sahibi
    client.post(
        "/projeler/1/duzenle",
        data={
            "title": "Akıllı Sulama Sistemi v2",
            "short_desc": "Yeni kısa açıklama.",
            "description": "Yeni açıklama.",
            "category": "Teknoloji",
        },
        follow_redirects=True,
    )
    assert "Akıllı Sulama Sistemi v2" in client.get("/projeler/1").get_data(as_text=True)


def test_other_user_cannot_edit_project(client):
    login(client, email="can@fondeep.com")
    assert client.get("/projeler/1/duzenle").status_code == 403


def test_cover_image_must_be_an_image(client, count):
    from io import BytesIO

    login(client)
    before = count("projects")
    client.post(
        "/proje-olustur",
        data={
            "title": "Fotoğraflı",
            "short_desc": "Kısa.",
            "description": "Uzun.",
            "category": "Sanat",
            "goal_amount": "500",
            "deadline": "2099-01-01",
            "funding_type": "fixed",
            "cover_image": (BytesIO(b"not an image"), "dosya.exe"),
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert count("projects") == before
