# -*- coding: utf-8 -*-
"""Общие фикстуры pytest-проекта"""
import os

import pytest
import requests
from bs4 import BeautifulSoup

from site_map import BASE_URL

UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0 Safari/537.36")
TIMEOUT = 30


@pytest.fixture(scope="session")
def base_url() -> str:
    """Базовый адрес (можно переопределить: SOQO_BASE_URL=https://...)."""
    return os.environ.get("SOQO_BASE_URL", BASE_URL).rstrip("/")


@pytest.fixture(scope="session")
def api() -> requests.Session:
    """HTTP-сессия с браузерным User-Agent."""
    s = requests.Session()
    s.headers.update({"User-Agent": UA})
    yield s
    s.close()


@pytest.fixture(scope="session")
def get(api, base_url):
    """GET по пути с таймаутом и одним повтором при 429 (rate limit)."""
    import time

    def _get(path: str, **kw) -> requests.Response:
        kw.setdefault("timeout", TIMEOUT)
        r = api.get(base_url + path, **kw)
        if r.status_code == 429:  # ограничение частоты: подождать и повторить один раз
            time.sleep(4)
            r = api.get(base_url + path, **kw)
        return r
    return _get


@pytest.fixture(scope="session")
def soup(get):
    """Кэширующий парсер страниц: soup('/delivery') -> BeautifulSoup."""
    cache: dict = {}

    def _soup(path: str) -> BeautifulSoup:
        if path not in cache:
            r = get(path)
            assert r.status_code == 200, f"{path}: HTTP {r.status_code}"
            cache[path] = BeautifulSoup(r.text, "html.parser")
        return cache[path]
    return _soup


@pytest.fixture(scope="session")
def raw_cookie_headers(base_url):
    """Сырые заголовки Set-Cookie главной страницы (списком, с флагами).

    Используется отдельная сессия без cookies: сервер выдаёт Set-Cookie только
    при первом обращении клиента.
    """
    r = requests.get(base_url + "/", headers={"User-Agent": UA}, timeout=TIMEOUT)
    return r.raw.headers.getlist("Set-Cookie")
