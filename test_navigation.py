# -*- coding: utf-8 -*-
"""Навигация: главное меню, футер, логотип, контакты.

Чек-лист: ГЛВ-03, НАВ-01..НАВ-08, ИНФ-10, ИНФ-07.
"""
import pytest

from site_map import FOOTER, MENU


def _links_of(page):
    return [a for a in page.find_all("a", href=True)]


@pytest.mark.parametrize("label,path", MENU.items(), ids=list(MENU))
def test_menu_link_present_and_target_works(soup, get, label, path):
    """Чек-лист: НАВ-01..НАВ-07 — пункт меню присутствует, его цель отвечает 200."""
    hrefs = [a["href"] for a in _links_of(soup("/"))]
    assert path in hrefs, f"меню «{label}»: нет ссылки на {path}"
    r = get(path)
    assert r.status_code == 200, f"меню «{label}»: цель {path} -> {r.status_code}"


@pytest.mark.parametrize("label,path", FOOTER.items(), ids=list(FOOTER))
def test_footer_link_present_and_target_works(soup, get, label, path):
    """Чек-лист: НАВ-08 — ссылка футера присутствует, цель отвечает 200."""
    hrefs = [a["href"] for a in _links_of(soup("/"))]
    assert path in hrefs, f"футер «{label}»: нет ссылки на {path}"
    r = get(path)
    assert r.status_code == 200


def test_footer_links_on_delivery_page_too(soup):
    """Чек-лист: НАВ-08 — футер с ссылками есть и на внутренних страницах."""
    hrefs = {a["href"] for a in _links_of(soup("/delivery"))}
    for path in FOOTER.values():
        assert path in hrefs, f"на /delivery в футере нет {path}"


def test_logo_link_to_home(soup):
    """Чек-лист: ГЛВ-03 — есть ссылка на главную (логотип/шапка)."""
    hrefs = [a["href"] for a in _links_of(soup("/delivery"))]
    assert "/" in hrefs, "нет ссылки на главную (логотип) в шапке/футере"


def test_email_contact_clickable(soup):
    """Чек-лист: ИНФ-10 — email оформлен как mailto-ссылка."""
    mailto = [a["href"] for a in _links_of(soup("/")) if a["href"].startswith("mailto:")]
    assert mailto, "на главной нет mailto-ссылки"


def test_subscribe_page_linked(soup, get):
    """Чек-лист: ИНФ-07 — страница подписки доступна (ссылка или прямая)."""
    r = get("/subscribe")
    assert r.status_code == 200, "/subscribe недоступна"
