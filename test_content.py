# -*- coding: utf-8 -*-
"""Контент, локализация, промо, инфо-страницы.

Чек-лист: ГЛВ-04, ИНФ-01/02/03/09, ИНФ-11, КОНТ-01 (авто-часть),
КОНТ-03 (авто-часть), КОНТ-06/07 , ПРОИЗВ-03, ГЛВ-11, АНАЛ-06.
"""
import pytest
from site_map import FREE_DELIVERY_THRESHOLD

INFO_PAGES = {
    "/delivery": "доставк",
    "/payment": "оплат",
    "/return": "возврат",
    "/oferta": "офер",
    "/privacy": "конфиденц",
    "/details": "реквизит",
}


@pytest.mark.parametrize("path,frag", INFO_PAGES.items(), ids=list(INFO_PAGES))
def test_info_pages_filled(soup, path, frag):
    """Чек-лист: ИНФ-01..ИНФ-06 — инфо-страницы открываются и содержат ожидаемую тему."""
    page = soup(path)
    title = ((page.title.string or "") if page.title else "").lower()
    body = page.get_text().lower()
    assert frag in title or frag in body, f"{path}: не похоже на страницу про «{frag}»"
    # контент не пустой и не заглушка
    assert len(body.strip()) > 200, f"{path}: слишком мало контента"


def test_delivery_page_promo_conditions(soup):
    """Чек-лист: ИНФ-01, ИНФ-09, ИНФ-11 (новое, v2) — на странице доставки указаны
    бесплатные условия, порог 4 000 ₽ согласован с промо."""
    page = soup("/delivery")
    text = (page.title.string or "") + " " + page.get_text()
    low = text.lower()
    assert "бесплатн" in low, "на /delivery нет условий бесплатной доставки"
    assert FREE_DELIVERY_THRESHOLD in text, \
        f"на /delivery не указан порог {FREE_DELIVERY_THRESHOLD} ₽"


def test_promo_banner_on_main(soup):
    """Чек-лист: ГЛВ-04, ИНФ-09, КОНТ-03 (авто-часть) — промо бесплатной доставки на главной;
    актуальность года — ручная проверка (в тексте указан только «31 декабря»)."""
    text = soup("/").get_text().lower()
    assert "бесплатн" in text, "на главной нет промо о бесплатной доставке"
    assert "31 декабря" in text, "на главной нет срока промо «до 31 декабря»"


def test_payment_page_matches_checkout_options(soup):
    """Чек-лист: ИНФ-02 — страница оплаты описывает способы (полное сравнение с checkout —
    браузерный тест test_browser_e2e)."""
    text = soup("/payment").get_text().lower()
    assert any(k in text for k in ("карт", "оплат", "онлайн", "при получении")), \
        "на /payment не описаны способы оплаты"


def test_html_lang_and_charset(soup, get):
    """Чек-лист: КОНТ-06 — lang=ru и кодировка utf-8."""
    page = soup("/")
    assert (page.find("html") or {}).get("lang") == "ru", "у <html> нет lang=ru"
    r = get("/")
    assert "utf-8" in (r.headers.get("Content-Type") or "").lower()
    assert (page.find("meta", attrs={"charset": True}) is not None
            or page.find("meta", attrs={"http-equiv": "Content-Type"}) is not None), \
        "нет объявления charset в HTML"


def test_viewport_meta(soup):
    """Чек-лист: АДАП-09 — meta viewport для мобильной адаптации."""
    vp = soup("/").find("meta", attrs={"name": "viewport"})
    assert vp and "width=device-width" in (vp.get("content") or ""), "нет корректного viewport"


def test_favicon_available(get):
    """Чек-лист: ГЛВ-11  — favicon доступен и является изображением."""
    r = get("/favicon.ico")
    assert r.status_code == 200, f"favicon.ico -> {r.status_code}"
    assert "image" in (r.headers.get("Content-Type") or ""), \
        f"favicon не изображение: {r.headers.get('Content-Type')}"


def test_images_lazy_loading(soup):
    """Чек-лист: ПРОИЗВ-03, ПРОИЗВ-07 (новое в v2) — изображения ленивые (data-URI заглушки) или сжатые."""
    imgs = soup("/").find_all("img")
    lazy = [i for i in imgs if (i.get("src") or "").startswith("data:image")
            or i.get("loading") == "lazy"]
    assert lazy, "нет признаков lazy loading изображений"


@pytest.mark.known_issue
@pytest.mark.xfail(reason="Найденный дефект (АНАЛ-06): Метрика/GA не найдены в статическом "
                          "HTML главной; возможна динамическая загрузка — проверить вручную",
                   strict=False)
def test_analytics_present(soup):
    """Чек-лист: АНАЛ-01, АНАЛ-06 — трекеры аналитики подключены."""
    html = str(soup("/"))
    assert any(k in html for k in ("mc.yandex", "ym(", "gtag(", "google-analytics", "googletagmanager")), \
        "аналитика не обнаружена в статическом HTML"
