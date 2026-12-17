"""Sunucu tarafı girdi denetimi: tutarlar ve metin uzunlukları."""
import pytest

from app import parse_amount
from conftest import login

PROJECT = 5  # süresi devam eden bir proje


def donate(client, **data):
    return client.post(f"/projeler/{PROJECT}/bagis", data=data, follow_redirects=True)


def last_amount(count):
    return count("donations", "project_id = ?", (PROJECT,))


# --- parse_amount ---------------------------------------------------------
@pytest.mark.parametrize("text, expected", [
    ("250", 250), ("99,50", 99.5), ("99.5", 99.5), (" 1000 ", 1000), ("1", 1),
])
def test_parse_amount_accepts_plain_numbers(text, expected):
    assert parse_amount(text, 1, 1_000_000, "Tutar") == (expected, None)


@pytest.mark.parametrize("text", [
    "inf", "-inf", "Infinity", "nan", "NaN", "1e300", "1e3", "-5", "0x10", "", "abc",
    "1.000,50", "10.123", "١٢٣",
])
def test_parse_amount_rejects_bad_input(text):
    amount, error = parse_amount(text, 1, 1_000_000, "Tutar")
    assert amount is None and error


def test_parse_amount_limits():
    assert parse_amount("0,99", 1, 100, "Tutar")[0] is None
    assert parse_amount("101", 1, 100, "Tutar")[0] is None
    assert parse_amount("100", 1, 100, "Tutar")[0] == 100


# --- Bağışlar -------------------------------------------------------------
@pytest.mark.parametrize("amount", ["inf", "nan", "1e300", "-100", "0,5", "1000001"])
def test_bad_donation_amount_is_rejected(client, count, amount):
    before = last_amount(count)
    html = donate(client, amount=amount).get_data(as_text=True)
    assert last_amount(count) == before
    assert "Bağış tutarı" in html


def test_site_still_works_after_inf_attempt(client):
    donate(client, amount="inf")
    for path in ("/", "/projeler", f"/projeler/{PROJECT}"):
        assert client.get(path).status_code == 200


def test_valid_donation_with_decimal_comma(client, count):
    before = last_amount(count)
    html = donate(client, amount="99,50").get_data(as_text=True)
    assert last_amount(count) == before + 1
    assert "99,50 ₺" in html


def test_long_message_and_name_are_rejected(client, count):
    before = last_amount(count)
    html = donate(client, amount="100", message="x" * 201).get_data(as_text=True)
    assert "Mesaj en fazla 200 karakter" in html
    html = donate(client, amount="100", donor_name="y" * 81).get_data(as_text=True)
    assert "Ad en fazla 80 karakter" in html
    assert last_amount(count) == before


def test_message_at_limit_is_accepted(client, count):
    before = last_amount(count)
    donate(client, amount="100", message="x" * 200, donor_name="y" * 80)
    assert last_amount(count) == before + 1


# --- Projeler -------------------------------------------------------------
def new_project(client, **overrides):
    data = {
        "title": "Deneme", "short_desc": "Kısa", "description": "Uzun açıklama",
        "category": "Teknoloji", "goal_amount": "5000", "deadline": "2099-01-01",
        "funding_type": "fixed",
    }
    data.update(overrides)
    return client.post("/proje-olustur", data=data, follow_redirects=True)


@pytest.mark.parametrize("goal", ["nan", "inf", "1e300", "-5", "99", "100000001"])
def test_bad_goal_is_rejected(client, count, goal):
    login(client)
    before = count("projects")
    response = new_project(client, goal_amount=goal)
    assert response.status_code == 200
    assert "Hedef tutar" in response.get_data(as_text=True)
    assert count("projects") == before


def test_valid_goal_is_accepted(client, count):
    login(client)
    before = count("projects")
    new_project(client, goal_amount="2500,75")
    assert count("projects") == before + 1


@pytest.mark.parametrize("field, limit", [("title", 120), ("short_desc", 160), ("description", 5000)])
def test_long_project_text_is_rejected(client, count, field, limit):
    login(client)
    before = count("projects")
    html = new_project(client, **{field: "a" * (limit + 1)}).get_data(as_text=True)
    assert f"en fazla {limit} karakter" in html
    assert count("projects") == before


def test_long_text_rejected_on_edit(client):
    login(client)  # Elif, 1 numaralı projenin sahibi
    html = client.post("/projeler/1/duzenle", data={
        "title": "a" * 121, "short_desc": "Kısa", "description": "Açıklama", "category": "Teknoloji",
    }, follow_redirects=True).get_data(as_text=True)
    assert "en fazla 120 karakter" in html
