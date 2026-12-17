# -*- coding: utf-8 -*-
"""Ana sayfada kategori degistirme / secili kategori durumu."""


def test_home_filter_category_remains_on_homepage(client):
    response = client.get('/?kategori=Teknoloji')
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert 'Destek bekleyen projeler' in html
    assert 'aria-current="page">Teknoloji</a>' in html
    assert 'href="/projeler?kategori=' not in html


def test_home_filter_all_resets_selection(client):
    response = client.get('/')
    assert response.status_code == 200
    assert 'aria-current="page">Tümü</a>' in response.get_data(as_text=True)


def test_home_filter_invalid_category_uses_all(client):
    response = client.get('/?kategori=YanlisKategori')
    assert response.status_code == 200
    assert 'aria-current="page">Tümü</a>' in response.get_data(as_text=True)
