"""
Telegram бот-калькулятор крипто прибыли.
Рассчитывает прибыль, убыток и ROI от криптовалютных сделок.
Текущие цены получает с CoinGecko API (бесплатный, без ключа).

Команды:
    /start  — приветственное сообщение
    /calc [монета] [инвестиция $] [цена входа] [цена выхода]
    /price [монета]  — текущая цена с CoinGecko
    /help   — справка
"""

import os
import logging
from datetime import datetime

import httpx
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

# Загружаем переменные окружения
load_dotenv()

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")

# CoinGecko API — бесплатный, без ключа
COINGECKO_PRICE_URL = "https://api.coingecko.com/api/v3/simple/price"
COINGECKO_LIST_URL = "https://api.coingecko.com/api/v3/coins/list"

# Настройка логирования
logging.basicConfig(
    format="%(asctime)s [%(levelname)s] %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

# Таблица соответствия тикеров монет к ID в CoinGecko
# CoinGecko использует текстовые ID вместо тикеров
COIN_IDS = {
    "BTC": "bitcoin",
    "ETH": "ethereum",
    "BNB": "binancecoin",
    "SOL": "solana",
    "ADA": "cardano",
    "DOT": "polkadot",
    "AVAX": "avalanche-2",
    "MATIC": "matic-network",
    "LINK": "chainlink",
    "UNI": "uniswap",
    "XRP": "ripple",
    "LTC": "litecoin",
    "DOGE": "dogecoin",
    "SHIB": "shiba-inu",
    "TON": "the-open-network",
    "TRX": "tron",
    "ATOM": "cosmos",
    "NEAR": "near",
    "FTM": "fantom",
    "ALGO": "algorand",
    "VET": "vechain",
    "ICP": "internet-computer",
    "ETC": "ethereum-classic",
    "XLM": "stellar",
    "HBAR": "hedera-hashgraph",
}


def get_coin_id(symbol: str) -> str | None:
    """
    Возвращает CoinGecko ID по тикеру монеты.
    Например: BTC -> bitcoin, ETH -> ethereum
    """
    return COIN_IDS.get(symbol.upper())


async def fetch_price(coin_id: str) -> float | None:
    """
    Получает текущую цену монеты в USD с CoinGecko API.
    Возвращает цену или None при ошибке.
    """
    params = {
        "ids": coin_id,
        "vs_currencies": "usd",
        "include_24hr_change": "true",
    }

    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(COINGECKO_PRICE_URL, params=params)
            data = resp.json()

        if coin_id in data:
            return data[coin_id]
        return None

    except httpx.RequestError as e:
        logger.error(f"Ошибка запроса к CoinGecko: {e}")
        return None


def calculate_profit(
    investment_usd: float,
    buy_price: float,
    sell_price: float,
) -> dict:
    """
    Рассчитывает прибыль/убыток от крипто-сделки.

    Аргументы:
        investment_usd: сумма инвестиции в USD
        buy_price: цена покупки в USD
        sell_price: цена продажи в USD

    Возвращает словарь с результатами расчёта.
    """
    # Количество купленных монет
    coins_bought = investment_usd / buy_price

    # Стоимость на момент продажи
    sell_value = coins_bought * sell_price

    # Прибыль/убыток в USD
    profit_usd = sell_value - investment_usd

    # Процент прибыли/убытка
    profit_pct = (profit_usd / investment_usd) * 100

    # ROI (Return on Investment) = (итоговая стоимость / инвестиция - 1) * 100
    roi = ((sell_value / investment_usd) - 1) * 100

    return {
        "coins_bought": coins_bought,
        "sell_value": sell_value,
        "profit_usd": profit_usd,
        "profit_pct": profit_pct,
        "roi": roi,
        "is_profit": profit_usd >= 0,
    }


async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обработчик /start."""
    text = (
        "📊 *Крипто-калькулятор прибыли*\n\n"
        "📋 *Команды:*\n"
        "/calc \\[монета\\] \\[инвестиция\\] \\[цена входа\\] \\[цена выхода\\]\n"
        "/price \\[монета\\] — текущая цена\n"
        "/help — справка с примерами\n\n"
        "📌 *Пример:*\n"
        "`/calc BTC 1000 45000 52000`\n"
        "Значит: вложил $1000, купил BTC по $45000, продал по $52000"
    )
    await update.message.reply_text(text, parse_mode="MarkdownV2")


async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обработчик /help."""
    # Список доступных монет
    coins_list = ", ".join(sorted(COIN_IDS.keys())[:20])

    text = (
        "📊 *Справка по калькулятору*\n\n"
        "*Расчёт прибыли:*\n"
        "`/calc BTC 1000 45000 52000`\n"
        "→ Вложил: $1000\n"
        "→ Купил BTC по: $45,000\n"
        "→ Продал по: $52,000\n\n"
        "*Текущая цена:*\n"
        "`/price ETH`\n"
        "`/price SOL`\n\n"
        f"*Поддерживаемые монеты:*\n"
        f"`{coins_list}`\n"
        f"...и другие"
    )
    await update.message.reply_text(text, parse_mode="Markdown")


async def cmd_price(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Обработчик /price [монета].
    Показывает текущую цену и изменение за 24 часа.
    """
    if not context.args:
        await update.message.reply_text(
            "❌ Укажите монету. Пример: /price BTC"
        )
        return

    symbol = context.args[0].upper()
    coin_id = get_coin_id(symbol)

    if not coin_id:
        await update.message.reply_text(
            f"❌ Монета *{symbol}* не найдена.\n"
            "Используйте /help для списка поддерживаемых монет.",
            parse_mode="Markdown",
        )
        return

    # Получаем цену
    data = await fetch_price(coin_id)

    if not data:
        await update.message.reply_text(
            "❌ Не удалось получить цену. Попробуйте позже."
        )
        return

    price = data.get("usd", 0)
    change_24h = data.get("usd_24h_change", 0)

    # Эмодзи для направления движения цены
    trend_emoji = "📈" if change_24h >= 0 else "📉"
    change_sign = "+" if change_24h >= 0 else ""

    # Форматируем цену
    if price >= 1:
        price_str = f"${price:,.2f}"
    elif price >= 0.01:
        price_str = f"${price:.4f}"
    else:
        price_str = f"${price:.8f}"

    msg = (
        f"{trend_emoji} *{symbol} / USD*\n\n"
        f"💰 Цена: *{price_str}*\n"
        f"📊 За 24ч: {change_sign}{change_24h:.2f}%\n\n"
        f"_Данные: CoinGecko_"
    )

    await update.message.reply_text(msg, parse_mode="Markdown")


async def cmd_calc(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Обработчик /calc [монета] [инвестиция] [цена входа] [цена выхода].
    Рассчитывает прибыль/убыток от крипто-сделки.
    """
    if len(context.args) != 4:
        await update.message.reply_text(
            "❌ Неверный формат.\n\n"
            "Использование:\n"
            "`/calc [монета] [инвестиция $] [цена входа] [цена выхода]`\n\n"
            "Пример:\n"
            "`/calc BTC 1000 45000 52000`",
            parse_mode="Markdown",
        )
        return

    symbol = context.args[0].upper()

    # Парсим числовые аргументы
    try:
        investment = float(context.args[1].replace(",", ""))
        buy_price = float(context.args[2].replace(",", ""))
        sell_price = float(context.args[3].replace(",", ""))
    except ValueError:
        await update.message.reply_text(
            "❌ Неверные числовые значения.\n"
            "Используйте числа без символов валют.\n"
            "Пример: `/calc BTC 1000 45000 52000`",
            parse_mode="Markdown",
        )
        return

    # Проверяем корректность значений
    if investment <= 0 or buy_price <= 0 or sell_price <= 0:
        await update.message.reply_text("❌ Все значения должны быть больше нуля.")
        return

    # Рассчитываем прибыль
    result = calculate_profit(investment, buy_price, sell_price)

    # Определяем эмодзи результата
    if result["is_profit"]:
        result_emoji = "🟢"
        result_label = "ПРИБЫЛЬ"
    else:
        result_emoji = "🔴"
        result_label = "УБЫТОК"

    profit_sign = "+" if result["profit_usd"] >= 0 else ""

    msg = (
        f"{result_emoji} *Результат сделки: {result_label}*\n\n"
        f"💎 Монета: *{symbol}*\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"💵 Инвестировано: *${investment:,.2f}*\n"
        f"🪙 Куплено монет: `{result['coins_bought']:.8f} {symbol}`\n"
        f"📉 Цена входа: ${buy_price:,.2f}\n"
        f"📈 Цена выхода: ${sell_price:,.2f}\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"💰 Стоимость при продаже: *${result['sell_value']:,.2f}*\n"
        f"💸 Прибыль/убыток: *{profit_sign}${result['profit_usd']:,.2f}*\n"
        f"📊 Прибыль/убыток %: *{profit_sign}{result['profit_pct']:.2f}%*\n"
        f"🎯 ROI: *{profit_sign}{result['roi']:.2f}%*\n"
    )

    await update.message.reply_text(msg, parse_mode="Markdown")


def main() -> None:
    """Точка входа — запускает бота."""
    if not TELEGRAM_TOKEN:
        raise ValueError("Не задан TELEGRAM_TOKEN в .env файле")

    app = Application.builder().token(TELEGRAM_TOKEN).build()

    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(CommandHandler("price", cmd_price))
    app.add_handler(CommandHandler("calc", cmd_calc))

    print("📊 Крипто-калькулятор запущен. Ctrl+C для остановки.")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
