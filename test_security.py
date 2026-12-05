# -*- coding: utf-8 -*-
"""Безопасность: HTTPS, заголовки, cookies, XSS-рефлексия, смешанный контент.

Чек-лист: БЕЗ-01..БЕЗ-06, БЕЗ-08..БЕЗ-10, SEO-02.
"""
import re

import pytest
from site_map import PRODUCT_PATHS

KEY_PAGES = ["/", "/catalog/rubashki-1"] + PRODUCT_PATHS[:1]


def test_https_redirect_301(get, base_url):
    """Чек-лист: SEO-02, БЕЗ-01 (авто-часть) — HTTPS работает, HTTP -> HTTPS редирект 301."""
    host = base_url.split("://")[1]
    r = get("/robots.txt", allow_redirects=False)  # по https — должен быть 200
    assert r.status_code == 200
    # http-версия
    r_http = requests_http(host)
    assert r_http.status_code == 301, f"http:// вернул {r_http.status_code}"
    assert r_http.headers.get("Location", "").startswith("https://")


def requests_http(host):
    import requests
    return requests.get(f"http://{host}/", allow_redirects=False, timeout=30)


def test_hsts_header(get):
    """Чек-лист: БЕЗ-08 (новое, v2) — HSTS с max-age >= 1 год."""
    r = get("/")
    hsts = r.headers.get("Strict-Transport-Security", "")
    m = re.search(r"max-age=(\d+)", hsts)
    assert m, "нет заголовка Strict-Transport-Security"
    assert int(m.group(1)) >= 31536000, f"max-age слишком мал: {hsts}"


def test_csp_header(get):
    """Чек-лист: БЕЗ-09 — Content-Security-Policy присутствует."""
    r = get("/")
    csp = r.headers.get("Content-Security-Policy", "")
    assert csp, "нет Content-Security-Policy"
    assert "script-src" in csp, "в CSP нет script-src"


@pytest.mark.parametrize("path", KEY_PAGES)
def test_no_mixed_content(get, path):
    """Чек-лист: БЕЗ-02 — нет загрузки ресурсов по http:// на https-странице."""
    r = get(path)
    assert r.status_code == 200
    insecure = re.findall(r'(?:src|href)="http://[^"]+', r.text)
    # ссылки на namespace schema.org допустимы, но они не идут через src/href="http://
    assert not insecure, f"{path}: небезопасные ресурсы: {insecure[:5]}"


def test_session_cookie_flags(raw_cookie_headers):
    """Чек-лист: БЕЗ-04, БЕЗ-10 (новое, v2) — сессионная cookie yast_s: HttpOnly + Secure."""
    yast = [c for c in raw_cookie_headers if c.startswith("yast_s=")]
    assert yast, "не выдана сессионная cookie yast_s"
    flags = yast[0].lower()
    assert "httponly" in flags, f"yast_s без HttpOnly: {yast[0][:80]}"
    assert "secure" in flags, f"yast_s без Secure: {yast[0][:80]}"


@pytest.mark.known_issue
@pytest.mark.xfail(reason="Найденный дефект (БЕЗ-04/БЕЗ-10): трекинг-cookie y-kit-client-id "
                          "выдаётся без флагов Secure/HttpOnly", strict=False)
def test_tracking_cookie_flags(raw_cookie_headers):
    """Чек-лист: БЕЗ-04, БЕЗ-10 — все cookies сайта должны иметь Secure (+HttpOnly для сессий)."""
    ykit = [c for c in raw_cookie_headers if c.startswith("y-kit-client-id=")]
    assert ykit, "не выдана cookie y-kit-client-id"
    flags = ykit[0].lower()
    assert "secure" in flags, f"y-kit-client-id без Secure: {ykit[0][:80]}"
    assert "httponly" in flags, f"y-kit-client-id без HttpOnly: {ykit[0][:80]}"


def test_xss_param_not_reflected(get):
    """Чек-лист: БЕЗ-05, ФРМ-05 (авто-часть) — <script> в параметре не исполняется."""
    r = get("/?q=%3Cscript%3Ealert(1)%3C%2Fscript%3E")
    assert r.status_code == 200
    assert "<script>alert(1)</script>" not in r.text, "скрипт отразился без экранирования!"
    assert "&lt;script&gt;" in r.text or "alert(1)" not in r.text, \
        "параметр отражён без HTML-экранирования"


def test_no_path_traversal_echo(get):
    """Чек-лист: ФРМ-05 (авто-часть) — путь с инъекцией не отдаёт 500
    (429 = сработал rate-limit, тоже допустимо)."""
    r = get("/products/..%2f..%2fetc%2fpasswd")
    assert r.status_code in (200, 301, 400, 404, 429), \
        f"странный код на traversal-путь: {r.status_code}"


def test_uppercase_url_case_sensitive(get):
    """Чек-лист: ОШБ-06 — URL регистрозависимы: /CART даёт 404 (без редиректа)."""
    r = get("/CART", allow_redirects=False)
    assert r.status_code == 404, f"/CART -> {r.status_code} (ожидался 404)"
