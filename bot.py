import os
import json
import asyncio
from aiogram import Bot, Dispatcher, executor, types
import requests
from bs4 import BeautifulSoup

API_TOKEN = os.environ.get("TELEGRAM_TOKEN")
USER_ID = int(os.environ.get("USER_ID"))

bot = Bot(token=API_TOKEN)
dp = Dispatcher(bot)
headers = {"User-Agent": "Mozilla/5.0"}

PRODUCTS_FILE = "products.json"

def get_pitergsm_price(product_name):
    search_url = f"https://pitergsm.ru/catalog/phones/?search={product_name}"
    r = requests.get(search_url, headers=headers)
    soup = BeautifulSoup(r.text, "html.parser")
    first_item = soup.find("div", {"class": "product-card__price"})
    if not first_item:
        return None
    price_text = first_item.text.strip()
    price = float(price_text.replace(' ', '').replace('₽', ''))
    return price

def load_products():
    try:
        with open(PRODUCTS_FILE, "r") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}

def save_products(products):
    with open(PRODUCTS_FILE, "w") as f:
        json.dump(products, f)

async def price_check_loop():
    await bot.wait_until_ready()
    while True:
        products = load_products()
        for name, last_price in products.items():
            current_price = get_pitergsm_price(name)
            if current_price is None:
                continue
            if current_price < last_price:
                await bot.send_message(USER_ID, f"💰 Цена на {name} упала!\nСтарая: {last_price} ₽\nНовая: {current_price} ₽")
                products[name] = current_price
        save_products(products)
        await asyncio.sleep(3600)

@dp.message_handler(commands=['price'])
async def send_price(message: types.Message):
    product_name = message.get_args()
    if not product_name:
        await message.reply("Напишите название товара после команды, например: /price iPhone")
        return
    price = get_pitergsm_price(product_name)
    if price is None:
        await message.reply(f"{product_name} не найден на PiterGSM")
        return
    products = load_products()
    products[product_name] = price
    save_products(products)
    await message.reply(f"Цена {product_name} на PiterGSM: {price} ₽\nТеперь бот будет отслеживать изменения цены.")

if __name__ == '__main__':
    loop = asyncio.get_event_loop()
    loop.create_task(price_check_loop())
    executor.start_polling(dp, skip_updates=True)
