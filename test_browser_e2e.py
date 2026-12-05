# -*- coding: utf-8 -*-
"""E2E-сценарии покупки в реальном браузере (Playwright, headless Chromium).

Чек-лист: ТОВ-05, ТОВ-06, ТОВ-11, КРЗ-01, КРЗ-05, КРЗ-08, ЗКЗ-01, ЗКЗ-06 (авто-часть),
ЗКЗ-07, БЕЗ-03, РЕГ-01 (smoke).

Запуск: pytest test_browser_e2e.py -m browser
Требуется установленный браузер: playwright install chromium.
Если браузер недоступен, тесты пропускаются (SKIP), HTTP-часть работает без него.
"""
import re

import pytest
from site_map import PRODUCT_PATHS, SIZE_GRID

pw = pytest.importorskip("playwright.sync_api")

pytestmark = pytest.mark.browser

PRODUCT = PRODUCT_PATHS[3]  # бордовая рубашка
RE_PRICE = re.compile(r"2[\s\u00a0]390[\s\u00a0]?₽")


@pytest.fixture(scope="module")
def pw_browser():
    try:
        with pw.sync_playwright() as p:
            browser = p.chromium.launch(
                headless=True,
                args=["--no-sandbox", "--disable-dev-shm-usage"],
            )
            yield browser
            browser.close()
    except Exception as e:  # браузер не установлен/не запускается
        pytest.skip(f"браузер недоступен, e2e пропущены: {type(e).__name__}: {e}", allow_module_level=True)


@pytest.fixture()
def page(pw_browser, base_url):
    context = pw_browser.new_context(
        user_agent="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/126 Safari/537.36",
        viewport={"width": 1366, "height": 900},
        locale="ru-RU",
    )
    pg = context.new_page()
    yield pg
    context.close()


def _select_size(pg):
    """Выбирает размер M в селекте размеров (если он найден); возвращает True/False."""
    selects = pg.locator("select")
    for i in range(selects.count()):
        sel = selects.nth(i)
        opts = sel.locator("option").all_inner_texts()
        if "XS" in opts and "4XL" in opts:
            try:
                sel.select_option(label="M")
                return True
            except Exception:
                try:
                    sel.select_option(index=3)
                    return True
                except Exception:
                    return False
    return False


def test_size_select_contains_full_grid(page, base_url):
    """Чек-лист: ТОВ-04, ТОВ-13 — селект размера содержит всю сетку XS..4XL (средний = XXL)."""
    page.goto(base_url + PRODUCT, wait_until="domcontentloaded", timeout=45000)
    page.wait_for_timeout(1500)
    selects = page.locator("select")
    size_opts = []
    for i in range(selects.count()):
        opts = selects.nth(i).locator("option").all_inner_texts()
        if "XS" in opts and "4XL" in opts:
            size_opts = [o for o in opts if o]
            break
    assert size_opts, "селект размера не найден"
    missing = [s for s in SIZE_GRID if s not in size_opts]
    assert not missing, f"в селекте нет размеров: {missing} (есть: {size_opts})"


def test_buy_flow_add_to_cart_and_checkout(page, base_url):
    """Чек-лист: ТОВ-05, ТОВ-06, ТОВ-11, КРЗ-01, КРЗ-05, ЗКЗ-01, ЗКЗ-06, ЗКЗ-07, БЕЗ-03, РЕГ-01.

    Сквозной smoke: товар -> «добавить в корзину» -> корзина -> «Перейти к оформлению»
    -> checkout на внешнем шлюзе Яндекс.Кит.
    """
    # 1. Карточка товара
    page.goto(base_url + PRODUCT, wait_until="domcontentloaded", timeout=45000)
    page.wait_for_timeout(1500)
    _select_size(pg=page)

    # 2. Добавить в корзину (без принудительного размера — сайт не блокирует: ТОВ-05)
    add_btn = page.get_by_role("button", name=re.compile("добавить в корзину", re.I)).first
    add_btn.click()

    # 3. Подтверждение добавления (попап «Перейти в корзину»)
    page.get_by_text("Перейти в корзину").first.wait_for(timeout=15000)

    # 4. Страница корзины
    page.goto(base_url + "/cart", wait_until="domcontentloaded", timeout=45000)
    page.wait_for_timeout(1500)
    h1 = page.locator("h1").first.inner_text().strip()
    assert h1 == "Корзина", f"H1 корзины: «{h1}»"
    body = page.locator("body").inner_text()
    assert "бордов" in body.lower(), "товар не отображается в корзине"
    assert RE_PRICE.search(body), f"цена {BASE_PRICE} ₽ не найдена в корзине"

    # 5. Переход к оформлению
    next_btn = page.get_by_role("button", name=re.compile("оформлен", re.I)).first
    next_btn.click()
    page.wait_for_url("**checkout.kit.yandex.ru/**", timeout=30000)
    assert "checkout.kit.yandex.ru" in page.url, \
        f"оформление не на шлюзе: {page.url}"
    assert page.url.startswith("https://"), "checkout без HTTPS"

    # 6. Checkout: товар, доставка, промо порога бесплатной доставки
    page.wait_for_timeout(3000)
    body = page.locator("body").inner_text()
    assert "Рубашка" in body, "товар не виден на checkout"
    assert RE_PRICE.search(body), "цена не видна на checkout"
    assert "Пункт выдачи" in body or "доставк" in body.lower(), \
        "не найдены варианты доставки на checkout"
    assert "Добавьте еще" in body or "бесплатно" in body.lower(), \
        "нет индикатора порога бесплатной доставки"

    # 7. БЕЗ-03: ввод данных карты происходит на шлюзе, не на сайте:
    # на странице checkout нет полей номера карты
    card_inputs = page.locator(
        "input[autocomplete*='cc-'], input[name*='card' i], input[id*='card' i]")
    assert card_inputs.count() == 0, \
        f"на checkout {card_inputs.count()} полей карты — данные карты должны вводиться на шлюзе"


def test_empty_cart_state(page, base_url):
    """Чек-лист: КРЗ-08 — пустая корзина: корректное пустое состояние."""
    page.goto(base_url + "/cart", wait_until="domcontentloaded", timeout=45000)
    page.wait_for_timeout(1000)
    h1 = page.locator("h1").first.inner_text().strip().lower()
    assert "пуст" in h1, f"пустая корзина: H1 «{h1}» без слова «пустая»"
