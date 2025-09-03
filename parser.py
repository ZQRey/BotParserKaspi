import json
import os
from pathlib import Path
from playwright.async_api import async_playwright

JSON_PATH = Path("products.json")

async def load_product_links():
    # Проверка на пустой файл
    if not JSON_PATH.exists() or os.path.getsize(JSON_PATH) == 0:
        return []

    with open(JSON_PATH, 'r', encoding='utf-8') as f:
        try:
            data = json.load(f)
            return data.get('products', [])
        except json.JSONDecodeError:
            return []

async def extract_prices_from_kaspi(page, url):
    await page.goto(url)
    await page.wait_for_timeout(3000)
    prices = []
    try:
        rows = await page.query_selector_all("table.sellers-table__self > tbody > tr")
        for row in rows:
            seller_el = await row.query_selector("td:nth-child(1) a")
            seller = await seller_el.inner_text() if seller_el else "Неизвестно"

            price_el = await row.query_selector("td:nth-child(4) .sellers-table__price-cell-text")
            price_text = await price_el.inner_text()
            price = float(price_text.replace("₸", "").replace("\xa0", "").replace(" ", "").strip())
            prices.append((price, seller))
    except Exception as e:
        print(f"Ошибка парсинга: {e}")
    return sorted(prices, key=lambda x: x[0])[:3]

async def get_prices_for_all():
    products = await load_product_links()
    results = {}
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        for product in products:
            name, url = product['name'], product['url']
            try:
                results[name] = await extract_prices_from_kaspi(page, url)
            except Exception as e:
                results[name] = f"Ошибка: {e}"
        await browser.close()
    return results

async def get_price_by_name(query_name):
    products = await load_product_links()
    product = next((p for p in products if query_name.lower() in p['name'].lower()), None)
    if not product:
        return None
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        prices = await extract_prices_from_kaspi(page, product['url'])
        await browser.close()
    return product['name'], prices

async def add_product(name, url):
    products = await load_product_links()
    products.append({"name": name, "url": url})
    with open(JSON_PATH, 'w', encoding='utf-8') as f:
        json.dump({"products": products}, f, indent=2, ensure_ascii=False)

async def delete_product_by_name(name_to_delete):
    products = await load_product_links()
    original_count = len(products)

    # Фильтруем по имени (без учёта регистра)
    products = [p for p in products if p["name"].lower() != name_to_delete.lower()]

    if len(products) == original_count:
        raise ValueError("Товар не найден.")

    with open(JSON_PATH, 'w', encoding='utf-8') as f:
        json.dump({"products": products}, f, indent=2, ensure_ascii=False)
