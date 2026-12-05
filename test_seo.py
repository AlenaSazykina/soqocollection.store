# -*- coding: utf-8 -*-
"""SEO и метаданные, обработка ошибок.

Чек-лист: SEO-01..SEO-07, SEO-08 (новое в v2), SEO-10 (новое в v2),
ОШБ-01, ОШБ-02, ОШБ-03, ГЛВ-02.
"""
import json

import pytest
from site_map import PRODUCT_PATHS

KEY_PAGES = ["/", "/catalog/rubashki-1", "/delivery", "/payment", "/return"]


@pytest.mark.parametrize("path", KEY_PAGES)
def test_title_and_description(soup, path):
    """Чек-лист: SEO-01, ГЛВ-02 — у каждого типа страниц есть title и description."""
    page = soup(path)
    title = page.title.string.strip() if page.title and page.title.string else ""
    assert title, f"{path}: пустой <title>"
    desc = page.find("meta", attrs={"name": "description"})
    assert desc and (desc.get("content") or "").strip(), f"{path}: нет meta description"


def test_titles_are_unique(soup):
    """Чек-лист: SEO-01 — title уникальны на ключевых страницах."""
    titles = {}
    for path in KEY_PAGES + PRODUCT_PATHS[:2]:
        page = soup(path)
        titles[path] = (page.title.string or "").strip()
    assert len(set(titles.values())) == len(titles), f"дубли title: {titles}"


@pytest.mark.parametrize("path,expected", [
    pytest.param("/", 1, id="main"),
    pytest.param("/catalog/rubashki-1", 1, id="catalog"),
    pytest.param("/delivery", 1, id="delivery",
                 marks=pytest.mark.xfail(reason="Найденный дефект (SEO-07): на /delivery нет H1",
                                        strict=False)),
    pytest.param("/payment", 1, id="payment",
                 marks=pytest.mark.xfail(reason="Найденный дефект (SEO-07): на /payment нет H1",
                                        strict=False)),
    pytest.param("/return", 1, id="return",
                 marks=pytest.mark.xfail(reason="Найденный дефект (SEO-07): на /return нет H1",
                                        strict=False)),
])
def test_h1_exists_and_single(soup, path, expected):
    """Чек-лист: SEO-07 — ровно один непустой H1 (на инфо-страницах H1 нет — дефект)."""
    page = soup(path)
    h1 = [h.get_text(strip=True) for h in page.find_all("h1") if h.get_text(strip=True)]
    assert len(h1) == expected, f"{path}: H1 {len(h1)} шт ({h1})"


@pytest.mark.known_issue
@pytest.mark.xfail(reason="Найденный дефект (SEO-07): H1 главной — «Подпишитесь на рассылку», "
                          "не отражает содержание магазина", strict=False)
def test_main_h1_refers_to_store(soup):
    """Чек-лист: SEO-07 — H1 главной отражает содержание (магазин/рубашки)."""
    page = soup("/")
    h1 = page.find("h1")
    text = (h1.get_text() or "").lower() if h1 else ""
    assert any(k in text for k in ("рубашк", "soqo", "магазин", "полоск")), \
        f"H1 главной: «{text}»"


def test_json_ld_markup(soup):
    """Чек-лист: SEO-08 (новое, v2) — schema.org разметка: OnlineStore/WebSite на главной,
    CollectionPage/OfferCatalog в каталоге, Product с ценой и валютой на карточке."""
    main = json.loads(soup("/").find("script", type="application/ld+json").string)
    types = {d.get("@type") for d in (main if isinstance(main, list) else [main])}
    assert "OnlineStore" in types, f"на главной нет OnlineStore, есть: {types}"

    cat = soup("/catalog/rubashki-1")
    cat_types = set()
    for ld in cat.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(ld.string or "")
        except Exception:
            continue
        for d in (data if isinstance(data, list) else [data]):
            cat_types.add(d.get("@type"))
    assert cat_types & {"CollectionPage", "OfferCatalog", "BreadcrumbList"}, \
        f"в каталоге нет разметки коллекции, есть: {cat_types}"

    prod = soup(PRODUCT_PATHS[3])  # бордовая
    product = None
    for ld in prod.find_all("script", type="application/ld+json"):
        data = json.loads(ld.string or "{}")
        for d in (data if isinstance(data, list) else [data]):
            if d.get("@type") == "Product":
                product = d
    assert product, "на карточке товара нет JSON-LD Product"
    offers = product.get("offers") or {}
    assert float(offers.get("price", 0)) > 0, "цена в JSON-LD Product отсутствует/нулевая"
    assert offers.get("priceCurrency") == "RUB"
    assert offers.get("availability") == "https://schema.org/InStock"


@pytest.mark.known_issue
@pytest.mark.xfail(reason="Найденный дефект (SEO-05): og:title/og:image не найдены в HTML "
                          "главной и карточки товара", strict=False)
@pytest.mark.parametrize("path", ["/"] + PRODUCT_PATHS[:1])
def test_open_graph_tags(soup, path):
    """Чек-лист: SEO-05 — og:title и og:image заполнены для превью в соцсетях."""
    page = soup(path)
    og_title = page.find("meta", attrs={"property": "og:title"})
    og_image = page.find("meta", attrs={"property": "og:image"})
    assert og_title and (og_title.get("content") or "").strip(), f"{path}: нет og:title"
    assert og_image and (og_image.get("content") or "").strip(), f"{path}: нет og:image"


@pytest.mark.parametrize("path", ["/", "/catalog/rubashki-1"] + PRODUCT_PATHS[:1])
def test_canonical_is_self(soup, path):
    """Чек-лист: SEO-06 — canonical указывает на канонический адрес страницы."""
    page = soup(path)
    can = page.find("link", rel="canonical")
    assert can and can.get("href"), f"{path}: нет canonical"
    assert can["href"].rstrip("/") == ("https://soqocollection.store" + path).rstrip("/")


def test_trailing_slash_canonicalized(get):
    """Чек-лист: SEO-10 (новое, v2) — дубли со слэшем редиректят на адрес без слэша."""
    r = get("/catalog/", allow_redirects=False)
    assert r.status_code == 301, f"/catalog/: ожидался 301, получен {r.status_code}"
    assert r.headers.get("Location", "").endswith("/catalog")


def test_robots_txt_rules(get):
    """Чек-лист: SEO-04 — robots.txt закрывает корзину и содержит Sitemap."""
    r = get("/robots.txt")
    assert r.status_code == 200
    text = r.text
    assert "Disallow: /cart" in text, "корзина не закрыта от индексации"
    assert "Sitemap:" in text and "sitemap.xml" in text, "нет ссылки на sitemap.xml"
    assert "/account/orders" in text, "личные заказы не закрыты от индексации"


def test_https_redirect(get, base_url):
    """Чек-лист: SEO-02 — HTTP редиректит на HTTPS."""
    r = get("/", allow_redirects=False)
    # запрос по https уже; проверяем явно http-версию
    import requests
    r_http = requests.get("http://" + base_url.split("://")[1] + "/", allow_redirects=False,
                          timeout=30)
    assert r_http.status_code == 301
    assert r_http.headers.get("Location", "").startswith("https://")


def test_404_page(get, base_url):
    """Чек-лист: ОШБ-01, ОШБ-02, ОШБ-03 — 404-страница со статусом 404 и путём назад."""
    r = get("/catalog123")
    assert r.status_code == 404, f"несуществующая страница вернула {r.status_code}"
    page = __import__("bs4").BeautifulSoup(r.text, "html.parser")
    assert "404" in ((page.title.string or "") if page.title else ""), \
        "в title 404-страницы нет упоминания 404"
    home = [a for a in page.find_all("a", href=True)
            if a["href"] in ("/", base_url, base_url + "/")]
    assert home, "на 404-странице нет ссылки на главную"
    # путь в каталог тоже должен быть
    cat = [a for a in page.find_all("a", href=True) if a["href"].startswith("/catalog")]
    assert cat, "на 404-странице нет ссылки в каталог"
