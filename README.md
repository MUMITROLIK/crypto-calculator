# 📊 Crypto Calculator — Telegram калькулятор крипто прибыли

## Описание

Telegram-бот для расчёта прибыли/убытка от криптовалютных сделок.
Показывает прибыль в USD, процентах и ROI. Текущие цены берёт с CoinGecko API (бесплатно).

## Технологии

- **Python 3.11+**
- `python-telegram-bot 20.x`
- `httpx` — HTTP-запросы
- **CoinGecko API** — бесплатный, без ключа
- `python-dotenv`

## Установка

```bash
cd crypto_calculator
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

## Настройка

```env
TELEGRAM_TOKEN=123456789:ABCdef...
```

## Запуск

```bash
python bot.py
```

## Примеры использования

```
/calc BTC 1000 45000 52000

🟢 Результат сделки: ПРИБЫЛЬ

💎 Монета: BTC
━━━━━━━━━━━━━━━━━━
💵 Инвестировано: $1,000.00
🪙 Куплено монет: 0.02222222 BTC
📉 Цена входа: $45,000.00
📈 Цена выхода: $52,000.00
━━━━━━━━━━━━━━━━━━
💰 Стоимость при продаже: $1,155.56
💸 Прибыль/убыток: +$155.56
📊 Прибыль/убыток %: +15.56%
🎯 ROI: +15.56%

/price ETH

📈 ETH / USD

💰 Цена: $3,245.00
📊 За 24ч: +2.34%
```

> **Скриншот:** `[screenshot placeholder]`
