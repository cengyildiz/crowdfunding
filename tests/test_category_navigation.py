# -*- coding: utf-8 -*-
"""Kategori filtresinin buton ve dropdown navigasyonu."""

def test_filter_buttons_stay_visible_when_category_is_selected(client):
    html = client.get('/projeler?kategori=E%C4%9Fitim').get_data(as_text=True)
    assert 'aria-label="Proje kategorileri"' in html
    assert 'aria-current="page">Eğitim</a>' in html
    assert 'Köy Okuluna Kütüphane' in html
    assert 'Akıllı Sulama Sistemi' not in html


def test_category_dropdown_submits_and_search_is_preserved(client):
    html = client.get('/projeler?q=robot&kategori=Teknoloji').get_data(as_text=True)
    assert 'onchange="this.form.requestSubmit()"' in html
    assert 'aria-current="page">Teknoloji</a>' in html
    assert 'q=robot' in html
