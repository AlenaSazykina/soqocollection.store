# -*- coding: utf-8 -*-
"""Каталог, коллекции, главная страница: товары, цены, бестселлеры.

Чек-лист: ГЛВ-05, ГЛВ-06, ГЛВ-07 (частично), ГЛВ-11 (новое в v2), КАТ-01..КАТ-11
(автоматизируемая часть), КОНТ-02, КОНТ-04, КОНТ-05 (частично — цвета в названиях).
"""
import re

import pytest
from site_map import (BASE_PRICE, BESTSELLER_COLORS, COLLECTIONS, CATEGORIES,
                      PRODUCT_PATHS, PRODUCTS)

RE_PRICE = re.compile(r"2[\s\u00a0]390\s*₽")
RE_CURRENCY = re.compile(r"\d[\s\u00a0]\d{3}\s*₽")


def test_catalog_and_categories_open(soup):
    """Чек-лист: КАТ-01, КАТ-02, КАТ-05, КАТ-06 — /catalog, категории и все коллекции
    открываются; коллекции не пустые или показывают корректное пустое состояние."""
    for path in ["/catalog"] + CATEGORIES + COLLECTIONS:
        page = soup(path)
        assert page.find("h1"), f"{path}: нет H1"
    for path in COLLECTIONS:
        has_products = any(a["href"].startswith("/products/")
                           for a in soup(path).find_all("a", href=True))
        has_empty_state = "пуст" in soup(path).get_text().lower()
        assert has_products or has_empty_state, \
            f"{path}: нет товаров и нет корректного пустого состояния"


def test_catalog_contains_all_9_products(soup):
    """Чек-лист: КАТ-02, КАТ-11 — в разделе «Рубашки» есть ссылки на все 9 товаров."""
    hrefs = {a["href"].split("?")[0] for a in soup("/catalog/rubashki-1").find_all("a", href=True)}
    missing = [p for p in PRODUCT_PATHS if p not in hrefs]
    assert not missing, f"в каталоге отсутствуют товары: {missing}"


def test_bestsellers_collection(soup):
    """Чек-лист: КАТ-03 — в «Бестселлерах» товары всех 6 цветов блока на главной."""
    text = soup("/collections/bestsellery").get_text().lower()
    missing = [c for c in BESTSELLER_COLORS if not any(v in text for v in c)]
    assert not missing, f"в бестселлерах нет цветов: {missing}"


def test_sale_collection_has_products(soup):
    """Чек-лист: КАТ-04 — в распродаже есть товары и цены (старая/новая — ручная часть)."""
    page = soup("/collections/sale-leto")
    prods = {a["href"].split("?")[0] for a in page.find_all("a", href=True)
             if a["href"].startswith("/products/")}
    assert prods, "в распродаже нет товаров"
    assert RE_CURRENCY.search(page.get_text()), "в распродаже нет цен в ₽"


def test_main_bestsellers_block(soup, get):
    """Чек-лист: ГЛВ-05, ГЛВ-07 — на главной 6 бестселлеров с ценой 2 390 ₽ и кнопкой «В корзину».
    """
    page = soup("/")
    r = get("/")
    assert r.text.count("В корзину") == 6, \
        f"кнопок «В корзину» на главной: {r.text.count('В корзину')}, ожидалось 6"
    assert len(RE_PRICE.findall(r.text)) >= 6, "не найдено 6 цен «2 390 ₽»"
    low = page.get_text().lower()
    for variants in BESTSELLER_COLORS:
        assert any(v in low for v in variants), \
            f"на главной нет цвета {[v for v in variants][0]}"


def test_currency_format(soup):
    """Чек-лист: КОНТ-02, КАТ-07 — единый формат цены «N NNN ₽» с символом рубля
    на главной, в каталоге и на карточках."""
    for path in ["/", "/catalog/rubashki-1"] + PRODUCT_PATHS[:3]:
        assert RE_CURRENCY.search(soup(path).get_text()), f"{path}: нет цен формата «N NNN ₽»"


def test_product_titles_match_colors(soup):
    """Чек-лист: КОНТ-05 (частично) — цвет в названии товара соответствует ожидаемому
    (фото сверяются вручную по КОНТ-05)."""
    for path, stems in PRODUCTS.items():
        h1 = soup(path).find("h1")
        assert h1, f"{path}: нет H1"
        text = h1.get_text().lower()
        assert any(s in text for s in stems), \
            f"{path}: в H1 «{text}» нет цвета {stems}"


def test_no_placeholder_texts(soup):
    """Чек-лист: КОНТ-04 — нет шаблонных заглушек в текстах."""
    for path in ["/", "/catalog/rubashki-1", "/delivery", "/return"] + PRODUCT_PATHS[:1]:
        text = soup(path).get_text().lower()
        assert "lorem ipsum" not in text, f"{path}: найден lorem ipsum"


def test_product_images_not_broken(soup):
    """Чек-лист: ГЛВ-06 (авто-часть) — у изображений есть источник: src / srcset /
    data-responsive-image (картинки каталога подставляются JS-компонентом)."""
    page = soup("/catalog/rubashki-1")
    imgs = page.find_all("img")
    assert imgs, "в каталоге нет изображений"
    no_source = [i for i in imgs
                 if not (i.get("src") or i.get("data-src")
                         or i.get("srcset") or i.get("data-responsive-image"))]
    assert len(no_source) < len(imgs) // 2, \
        f"{len(no_source)} из {len(imgs)} изображений без src/srcset/data-responsive-image"
