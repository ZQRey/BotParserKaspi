import asyncio
import logging
import time
from aiogram import Bot, Dispatcher, types
from aiogram.types import Message
from aiogram.filters import Command
from parser import get_prices_for_all, get_price_by_name, add_product, delete_product_by_name


TOKEN = "**************************************"

bot = Bot(token=TOKEN)
dp = Dispatcher()

@dp.message(Command("start"))
async def cmd_start(message: Message):
    await message.answer("👋 Привет! Я бот для мониторинга цен на Kaspi.\n"
                         "\n📌 Команды:\n/list — Показать все товары\n/search <название>\n"
                         "/add <название> | <ссылка>\n"
                         "/delete <название>\n"
                         "/help помощь")

@dp.message(Command("help"))
async def cmd_start(message: Message):
    await message.answer("Вот инструкция:\n"
                         "1. Добавить товар: /add <название> | <ссылка>. Пример: /add пижама | полная_ссылка_на_товар_взаместо_этого_текста\n"
                         "2. Парсинг по всем товарам в списке: /list\n"
                         "3. Поиск по определённому товару: /search <название>. Пример: /search пижама\n"
                         "4. Удаление товара из списка: /delete <название>. Пример: /delete пижама ")

@dp.message(Command("list"))
async def cmd_list(message: Message):
    await message.answer("🔎 Проверяю цены на все товары...")
    results = await get_prices_for_all()
    for name, prices in results.items():
        if isinstance(prices, list):
            if prices:
                text = f"<b>{name}</b>\n" + "\n".join([f"{s}: {p} ₸" for p, s in prices])
            else:
                text = f"<b>{name}</b>\n❌ Продавцы не найдены"
        else:
            text = f"<b>{name}</b>\n❌ Ошибка: {prices}"
        await message.answer(text, parse_mode="HTML")

@dp.message(Command("search"))
async def cmd_search(message: Message):
    query = message.text.replace("/search", "").strip()
    if not query:
        await message.answer("⚠️ Укажи название товара: /search кабель")
        return
    result = await get_price_by_name(query)
    if not result:
        await message.answer("❌ Товар не найден.")
        return
    name, prices = result
    if not prices:
        await message.answer(f"<b>{name}</b>\n❌ Продавцы не найдены.", parse_mode="HTML")
    else:
        text = f"<b>{name}</b>\n" + "\n".join([f"{s}: {p} ₸" for p, s in prices])
        await message.answer(text, parse_mode="HTML")

@dp.message(Command("add"))
async def cmd_add(message: Message):
    content = message.text.replace("/add", "").strip()
    if "|" not in content:
        await message.answer("⚠️ Формат неверный. Используй:\n/add Название | https://ссылка")
        return

    name, url = map(str.strip, content.split("|", 1))
    if not name or not url.startswith("http"):
        await message.answer("⚠️ Убедись, что ссылка начинается с http и есть название.")
        return

    try:
        await add_product(name, url)
        await message.answer(f"✅ Товар добавлен:\n<b>{name}</b>\n{url}", parse_mode="HTML")
    except Exception as e:
        await message.answer(f"❌ Ошибка при добавлении: {e}")

@dp.message(Command("delete"))
async def cmd_delete(message: Message):
    name = message.text.replace("/delete", "").strip()
    if not name:
        await message.answer("⚠️ Укажи название товара для удаления. Пример:\n/delete iPhone 15")
        return
    try:
        await delete_product_by_name(name)
        await message.answer(f"🗑️ Товар <b>{name}</b> удалён.", parse_mode="HTML")
    except ValueError:
        await message.answer(f"❌ Товар <b>{name}</b> не найден.", parse_mode="HTML")
    except Exception as e:
        await message.answer(f"❌ Ошибка при удалении: {e}")


if __name__ == "__main__":
    logging.basicConfig(filename="bot_log.txt", level=logging.ERROR,
                        format="%(asctime)s - %(levelname)s - %(message)s")

    while True:
        try:
            asyncio.run(dp.start_polling(bot))
        except Exception as e:
            logging.error("Ошибка при запуске polling", exc_info=True)
            print(f"[!] Ошибка polling: {e}. Перезапуск через 10 секунд...")
            time.sleep(10)
