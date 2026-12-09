def test_donation_updates_total_and_percentage(client):
    html = client.get("/projeler/5").get_data(as_text=True)
    assert "6.500 ₺" in html and "%43" in html

    html = client.post(
        "/projeler/5/bagis",
        data={"amount": "500", "donor_name": "Test Destekçi"},
        follow_redirects=True,
    ).get_data(as_text=True)
    assert "7.000 ₺" in html and "%47" in html
    assert "500 ₺ tutarındaki bağışınız için teşekkür ederiz." in html


def test_zero_donation_is_rejected(client, count):
    before = count("donations")
    client.post("/projeler/5/bagis", data={"amount": "0"}, follow_redirects=True)
    assert count("donations") == before


def test_finished_project_does_not_accept_donations(client, count):
    before = count("donations")
    client.post("/projeler/7/bagis", data={"amount": "100"}, follow_redirects=True)
    assert count("donations") == before


def test_failed_fixed_project_is_refunded(client, count):
    client.get("/")  # her istekte bitmiş projeler sonuçlandırılır
    # Mahalle Bostanı: hedef bazlı, süresi dolmuş, 25.000 ₺ hedefin 10.000 ₺'si toplanmış
    assert count("donations", "project_id = 7 AND status = 'refunded'") == 2
    html = client.get("/projeler/7").get_data(as_text=True)
    assert "Hedefe Ulaşılamadı - İade Sürecinde" in html


def test_finished_flexible_project_is_transferred(client, count):
    client.get("/")
    # Kodlama Atölyesi: esnek, süresi dolmuş, hedefe ulaşmamış ama fon aktarılır
    assert count("donations", "project_id = 8 AND status = 'transferred'") == 2


def test_active_project_donations_stay_pending(client, count):
    client.get("/")
    assert count("donations", "project_id <= 6 AND status != 'pending'") == 0
