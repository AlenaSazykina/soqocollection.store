# -*- coding: utf-8 -*-
"""Карта сайта soqocollection.store — константы для автотестов.
Источник: sitemap.xml (26 URL, lastmod 2026-11-29) и зондирование разметки.
"""

BASE_URL = "https://soqocollection.store"

# Основные страницы (9)
MAIN_PAGES = [
    "/", "/catalog", "/delivery", "/details", "/oferta",
    "/payment", "/privacy", "/return", "/subscribe",
]

# Категории каталога (2)
CATEGORIES = ["/catalog/odejda-1", "/catalog/rubashki-1"]

# Коллекции (5)
COLLECTIONS = [
    "/collections/bestsellery",
    "/collections/good-price",
    "/collections/sale-leto",
    "/collections/priority",
    "/collections/rubashki-1-3xl",
]

# Карточки товаров (9): путь -> допустимые варианты корня цвета в H1
# (на сайте встречаются написания и с «ё», и без: «чёрная»/«черный»)
PRODUCTS = {
    "/products/golubaya-rubashka-oversaiyz-v-polosku-goluboiy-100240": ("голуб",),
    "/products/rozovaya-rubashka-oversaiyz-v-polosku-rozovyiy-100238": ("розов",),
    "/products/rubashka-belaya-oversaiyz-v-polosku-belyiy-100237": ("бел",),
    "/products/rubashka-bordovaya-oversayz-v-polosku-100191": ("бордов",),
    "/products/rubashka-chyernaya-oversaiyz-v-polosku-chernyiy-100242": ("черн", "чёрн"),
    "/products/rubashka-jyeltaya-oversaiyz-v-tonkuy-polosku-jeltyiy-100244": ("жёлт", "желт"),
    "/products/rubashka-korichnevaya-oversaiyz-v-polosku-korichnevyiy-shokoladnyiy-temnyiy-gorkiiy-shokolad-kofeiynyiy-kapuchino-100193": ("коричнев",),
    "/products/rubashka-rozovaya-oversaiyz-v-tonkuy-polosku-rozovyiy-100245": ("розов",),
    "/products/rubashka-seraya-oversaiyz-v-polosku-seryiy-100239": ("сер",),
}
PRODUCT_PATHS = list(PRODUCTS)

# Все 26 URL из sitemap
ALL_PAGES = MAIN_PAGES + CATEGORIES + COLLECTIONS + PRODUCT_PATHS

# Главное меню (НАВ-01..НАВ-07)
MENU = {
    "ВСЕ РУБАШКИ": "/catalog/rubashki-1",
    "Распродажа": "/collections/sale-leto",
    "Бестселлеры": "/collections/bestsellery",
    "Доставка": "/delivery",
    "Оплата": "/payment",
    "Способы возврата": "/return",
    "Публичная оферта": "/oferta",
}

# Футер (НАВ-08)
FOOTER = {
    "Оплата": "/payment",
    "Доставка": "/delivery",
    "Правила возврата": "/return",
    "Реквизиты": "/details",
    "Оферта": "/oferta",
    "Политика конфиденциальности": "/privacy",
}

# Размерная сетка на карточке товара (зонд: <select><option>).
# ВАЖНО: средний размер на сайте называется XXL (не «2XL», как в чек-листе v1).
SIZE_GRID = ["XS", "S", "M", "L", "XL", "XXL", "3XL", "4XL"]

# Цвета бестселлеров на главной (ГЛВ-05): варианты написания на сайте (ё/е)
BESTSELLER_COLORS = [
    ("бордов",),
    ("тёмно-син", "темно-син"),
    ("коричнев",),
    ("бел",),
    ("сер",),
    ("голуб",),
]

# Базовая цена, ₽ (без НБСП: в тексте «2 390 ₽» с неразрывным пробелом)
BASE_PRICE = 2390

# Порог бесплатной доставки (title /delivery: «бесплатно при заказе от 4 000 ₽»)
FREE_DELIVERY_THRESHOLD = "4 000"

# Фрагменты title по типам страниц (SEO-01)
TITLE_FRAGMENTS = {
    "/": "Soqo collection",
    "/catalog/rubashki-1": "Рубашки",
    "/delivery": "Доставка",
    "/payment": "Оплата",
    "/return": "возврат",
}
