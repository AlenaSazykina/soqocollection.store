# -*- coding: utf-8 -*-
"""Доступность страниц и скорость ответа.

Чек-лист: ГЛВ-01, НАВ-01..07, НАВ-08, ИНФ-01..07, ИНФ-07, КАТ-01, КАТ-06,
ТОВ-10, ПРОИЗВ-01, ПРОИЗВ-06, SEO-03.
"""
import time

import pytest
from site_map import ALL_PAGES, CATEGORIES, COLLECTIONS, MAIN_PAGES


def test_all_26_sitemap_pages_return_200(get):
    """Чек-лист: ГЛВ-01, ТОВ-10, ИНФ-01..07, КАТ-01/06 — все 26 URL из sitemap отвечают 200."""
    bad = []
    for path in ALL_PAGES:
        try:
            r = get(path)
            if r.status_code != 200:
                bad.append(f"{path} -> {r.status_code}")
        except Exception as e:  # сеть/таймаут — тоже падение доступности
            bad.append(f"{path} -> {type(e).__name__}: {e}")
    assert not bad, "Недоступные страницы:\n" + "\n".join(bad)


@pytest.mark.parametrize("path", MAIN_PAGES + CATEGORIES + COLLECTIONS,
                         ids=lambda p: p.replace("/", "_"))
def test_html_content_type(get, path):
    """Основные страницы отдаются как text/html в utf-8 (ГЛВ-01)."""
    r = get(path)
    assert r.status_code == 200
    assert "text/html" in r.headers.get("Content-Type", "")
    assert "utf-8" in r.headers.get("Content-Type", "").lower()


def test_sitemap_is_valid_xml(get):
    """Чек-лист: SEO-03 — sitemap.xml валиден, содержит 26 URL, все совпадают с картой."""
    import xml.etree.ElementTree as ET

    r = get("/sitemap.xml")
    assert r.status_code == 200
    assert "xml" in r.headers.get("Content-Type", "")
    root = ET.fromstring(r.content)
    locs = [el.text.strip() for el in root.iter() if el.tag.endswith("loc")]
    assert len(locs) == 26, f"ожидалось 26 URL, получено {len(locs)}"
    got = {u.rstrip("/") for u in locs}
    expected = {(path if path != "/" else "") for path in ALL_PAGES}
    missing = {p for p in expected if f"https://soqocollection.store{p}" not in got and p}
    assert not missing, f"URL из тестовой карты отсутствуют в sitemap: {missing}"


def test_main_page_response_time(get):
    """Чек-лист: ПРОИЗВ-01 — главная загружается быстрее 5 с (2 замера без кэша сессии)."""
    times = []
    for _ in range(2):
        t0 = time.time()
        r = get("/")
        times.append(time.time() - t0)
        assert r.status_code == 200
    assert max(times) < 5.0, f"слишком долго: {[f'{t:.2f}' for t in times]}"


@pytest.mark.parametrize("path", ["/", "/catalog/rubashki-1", "/delivery"])
def test_internal_navigation_speed(get, path):
    """Чек-лист: ПРОИЗВ-06 — переходы по внутренним страницам быстрее 3 с."""
    t0 = time.time()
    r = get(path)
    elapsed = time.time() - t0
    assert r.status_code == 200
    assert elapsed < 3.0, f"{path}: {elapsed:.2f} c"
