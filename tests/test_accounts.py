from conftest import login, verify_link


def test_wrong_password(client):
    html = login(client, password="yanlis", panel="girisimci")
    assert "E-posta adresi veya şifre hatalı." in html
    assert "Girişimci Girişi" in html


def test_same_account_both_panels(client):
    assert "Projelerim" in login(client, panel="girisimci")
    assert "Bağışlarım" in client.get("/panel/destekci", follow_redirects=True).get_data(as_text=True)
    assert "Projelerim" in client.get("/panel/girisimci", follow_redirects=True).get_data(as_text=True)


def test_dashboard_requires_login(client):
    html = client.get("/panel", follow_redirects=True).get_data(as_text=True)
    assert "Bu sayfayı görmek için giriş yapmalısınız." in html


def test_register_creates_account_and_logs_in_after_verification(client, count, outbox):
    before = count("users")
    html = client.post(
        "/kayit",
        data={"name": "Yeni Kullanıcı", "email": "Yeni@Fondeep.com", "password": "123456"},
        follow_redirects=True,
    ).get_data(as_text=True)
    assert count("users") == before + 1
    assert "Hesabınız oluşturuldu." in html
    assert outbox[0]["to"] == "yeni@fondeep.com"
    client.get(verify_link(outbox[0]))
    assert "Bağışlarım" in login(client, email="yeni@fondeep.com", password="123456")


def test_register_validation(client, count):
    before = count("users")
    html = client.post("/kayit", data={"name": "", "email": "abc", "password": "12"}).get_data(as_text=True)
    assert "Ad soyad alanı boş bırakılamaz." in html
    assert "Geçerli bir e-posta adresi girin." in html
    assert "Şifre en az 6 karakter olmalıdır." in html
    html = client.post(
        "/kayit", data={"name": "Elif", "email": "elif@fondeep.com", "password": "123456"}
    ).get_data(as_text=True)
    assert "Bu e-posta adresiyle kayıtlı bir hesap var." in html
    assert count("users") == before


def test_backer_sees_donation_status(client):
    login(client)  # Elif, Mahalle Bostanı'na bağış yapmış
    html = client.get("/panel", follow_redirects=True).get_data(as_text=True)
    assert "İade edildi" in html
