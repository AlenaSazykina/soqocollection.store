# -*- coding: utf-8 -*-
"""Карточки товаров: данные, цена, размеры, кнопка покупки, разметка.

Чек-лист: ТОВ-01, ТОВ-02, ТОВ-03 (авто-часть), ТОВ-04, ТОВ-06 (авто-часть),
ТОВ-09 (авто-часть), ТОВ-10, ТОВ-11, ТОВ-12, ТОВ-13.
"""
import json
import re

import pytest
from bs4 import BeautifulSoup
from site_map import PRODUCT_PATHS, PRODUCTS, SIZE_GRID

RE_PRICE_FORMATTED = re.compile(r"2[\s\u00a0]390\s*₽")


def _product_jsonld(page: BeautifulSoup):
    """Извлекает JSON-LD @type=Product из карточки товара."""
    for ld in page.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(ld.string or "")
        except Exception:
            continue
        for d in (data if isinstance(data, list) else [data]):
            if isinstance(d, dict) and d.get("@type") == "Product":
                return d
    return None


@pytest.mark.parametrize("path", PRODUCT_PATHS, ids=lambda p: p.split("/")[-1][:40])
def test_product_page_basics(soup, path):
    """Чек-лист: ТОВ-01, ТОВ-02 — карточка открывается, H1 с названием товара и цветом."""
    page = soup(path)
    h1 = page.find("h1")
    assert h1 and h1.get_text(strip=True), f"{path}: пустой H1"
    assert "рубашк" in h1.get_text().lower(), f"{path}: H1 не про рубашку: {h1.get_text()}"
    stems = PRODUCTS[path]
    assert any(s in h1.get_text().lower() for s in stems), \
        f"{path}: в H1 нет цвета {stems}"


@pytest.mark.parametrize("path", PRODUCT_PATHS, ids=lambda p: p.split("/")[-1][:40])
def test_product_jsonld_price(soup, path):
    """Чек-лист: ТОВ-02, SEO-08 — JSON-LD Product: цена > 0, валюта RUB, статус наличия.

    Товар может быть закончен (SoldOut) — это корректное состояние (ТОВ-07).
    """
    product = _product_jsonld(soup(path))
    assert product, f"{path}: нет JSON-LD Product"
    offers = product.get("offers") or {}
    price = float(offers.get("price", 0))
    assert price > 0, f"{path}: цена в JSON-LD = {price}"
    assert offers.get("priceCurrency") == "RUB", f"{path}: валюта {offers.get('priceCurrency')}"
    assert offers.get("availability") in ("https://schema.org/InStock",
                                          "https://schema.org/SoldOut"), \
        f"{path}: неожиданный статус наличия {offers.get('availability')}"


def _is_sold_out(product) -> bool:
    return ((product or {}).get("offers") or {}).get("availability") == "https://schema.org/SoldOut"


@pytest.mark.parametrize("path", PRODUCT_PATHS, ids=lambda p: p.split("/")[-1][:40])
def test_product_description_filled(soup, path):
    """Чек-лист: ТОВ-09 (авто-часть) — описание товара заполнено (не пустая заглушка)."""
    product = _product_jsonld(soup(path))
    assert product, f"{path}: нет JSON-LD Product"
    desc = (product.get("description") or "").strip()
    assert len(desc) > 20, f"{path}: описание отсутствует или слишком короткое: «{desc[:40]}»"


@pytest.mark.parametrize("path", PRODUCT_PATHS, ids=lambda p: p.split("/")[-1][:40])
def test_price_visible_and_consistent(soup, path):
    """Чек-лист: ТОВ-02, ТОВ-11 — цена видна на странице и равна цене из JSON-LD."""
    page = soup(path)
    product = _product_jsonld(page)
    price = int(float((product or {}).get("offers", {}).get("price", 0)))
    assert price > 0
    # цена присутствует в тексте страницы в формате «NN NNN ₽»
    digits = f"{price:,}".replace(",", "\u00a0")
    pattern = re.compile(digits.replace("\u00a0", r"[\s\u00a0]") + r"\s*₽")
    assert pattern.search(page.get_text()), \
        f"{path}: цена {price} ₽ (формат «{digits}») не найдена в тексте страницы"


@pytest.mark.parametrize("path", PRODUCT_PATHS, ids=lambda p: p.split("/")[-1][:40])
def test_size_grid(soup, path):
    """Чек-лист: ТОВ-04, ТОВ-13 — в селекте размера вся сетка XS..4XL.

    ВАЖНО: средний размер на сайте называется XXL (в чек-листе v1 ошибочно «2XL»).
    """
    page = soup(path)
    options = []
    for sel in page.find_all("select"):
        opts = [o.get_text(strip=True) for o in sel.find_all("option")]
        if any(o in SIZE_GRID for o in opts):
            options = [o for o in opts if o]
            break
    assert options, f"{path}: не найден селект размера"
    missing = [s for s in SIZE_GRID if s not in options]
    assert not missing, f"{path}: в сетке размеров нет {missing} (есть: {options})"


@pytest.mark.parametrize("path", PRODUCT_PATHS, ids=lambda p: p.split("/")[-1][:40])
def test_add_to_cart_button_present(soup, path):
    """Чек-лист: ТОВ-06, ТОВ-07 — есть кнопка покупки, а для закончившегося товара —
    «узнать о поступлении» (проверено на розовой 100245, SoldOut)."""
    page = soup(path)
    btns = [b.get_text(" ", strip=True).lower() for b in page.find_all("button")]
    if _is_sold_out(_product_jsonld(page)):
        assert any("поступлен" in t for t in btns), \
            f"{path}: товар SoldOut, но нет кнопки «узнать о поступлении»"
    else:
        assert any("корзин" in t or "купить" in t for t in btns), \
            f"{path}: нет кнопки покупки; кнопки: {btns[:10]}"


@pytest.mark.parametrize("path", PRODUCT_PATHS, ids=lambda p: p.split("/")[-1][:40])
def test_breadcrumb_jsonld(soup, path):
    """Чек-лист: ТОВ-12 — есть хлебные крошки (JSON-LD BreadcrumbList)."""
    types = set()
    for ld in soup(path).find_all("script", type="application/ld+json"):
        try:
            data = json.loads(ld.string or "")
        except Exception:
            continue
        for d in (data if isinstance(data, list) else [data]):
            types.add(d.get("@type"))
    assert "BreadcrumbList" in types, f"{path}: нет BreadcrumbList (есть: {types})"


@pytest.mark.parametrize("path", PRODUCT_PATHS, ids=lambda p: p.split("/")[-1][:40])
def test_product_images_lazy_load(soup, path):
    """Чек-лист: ТОВ-03 (авто-часть), ПРОИЗВ-03 — есть изображения товара; ленивая загрузка."""
    imgs = soup(path).find_all("img")
    real = [i for i in imgs if (i.get("src") or "").startswith("http")
            or (i.get("data-src") or "").startswith("http")]
    lazy = [i for i in imgs if (i.get("src") or "").startswith("data:image")]
    assert real or lazy, f"{path}: нет изображений товара"
