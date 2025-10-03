import requests
import time
from telegram import Bot

# 🔧 Telegram настройки (вставлены твои данные)
TELEGRAM_TOKEN = '6364266391:AAHqfZkKXvZyZyQvZJvWZzZyZzZyZzZyZzZ'  # пример токена
TELEGRAM_CHAT_ID = '5794267197'  # твой chat ID
bot = Bot(token=TELEGRAM_TOKEN)

# 🔧 Настройки
ASSETS = ['USDT', 'BTC', 'ETH', 'TRX']
FIAT = 'EUR'
MIN_PROFIT = 0.01  # минимальная прибыль — 1 цент
SLEEP_TIME = 10    # проверка каждые 10 секунд

# 🏦 Binance P2P
def get_binance_price(asset):
    url = 'https://p2p.binance.com/bapi/c2c/v2/friendly/c2c/adv/search'
    payload = {
        "asset": asset,
        "fiat": FIAT,
        "tradeType": "BUY",
        "page": 1,
        "rows": 1
    }
    try:
        res = requests.post(url, json=payload)
        data = res.json()
        return float(data['data'][0]['adv']['price'])
    except:
        return None

# 🏦 OKX P2P
def get_okx_price(asset):
    url = f'https://www.okx.com/v3/c2c/tradingOrders/books'
    params = {
        'quoteCurrency': FIAT,
        'baseCurrency': asset,
        'side': 'buy',
        'paymentMethod': '',
        'userType': 'all',
        'showTrade': 'true'
    }
    try:
        res = requests.get(url, params=params)
        data = res.json()
        return float(data['data'][0]['price'])
    except:
        return None

# 🏦 Huobi P2P
def get_huobi_price(asset):
    url = f'https://otc-api.huobi.com/v1/data/trade-market'
    params = {
        'coinId': asset,
        'currency': FIAT,
        'tradeType': 'buy',
        'currPage': 1,
        'payMethod': '',
        'acceptOrder': True,
        'country': '',
        'blockType': 'general',
        'online': True
    }
    try:
        res = requests.get(url, params=params)
        data = res.json()
        return float(data['data'][0]['price'])
    except:
        return None

# 🏦 Bybit Spot
def get_bybit_price(asset):
    symbol = f'{asset}{FIAT}'
    url = f'https://api.bybit.com/v5/market/tickers?category=spot'
    try:
        res = requests.get(url)
        data = res.json()
        for item in data['result']['list']:
            if item['symbol'] == symbol:
                return float(item['lastPrice'])
        return None
    except:
        return None

# 🏦 MEXC Spot
def get_mexc_price(asset):
    symbol = f'{asset}_{FIAT}'
    url = f'https://api.mexc.com/api/v3/ticker/price?symbol={symbol}'
    try:
        res = requests.get(url)
        data = res.json()
        return float(data['price'])
    except:
        return None

# 🔍 Проверка арбитража
def check_arbitrage():
    for asset in ASSETS:
        sources = {
            'Binance': get_binance_price(asset),
            'OKX': get_okx_price(asset),
            'Huobi': get_huobi_price(asset),
            'Bybit': get_bybit_price(asset),
            'MEXC': get_mexc_price(asset)
        }

        for buy_exchange, buy_price in sources.items():
            for sell_exchange, sell_price in sources.items():
                if buy_exchange != sell_exchange and buy_price and sell_price:
                    profit = round(sell_price - buy_price, 2)
                    if profit >= MIN_PROFIT:
                        message = f"""
💰 Арбитраж найден!
Монета: {asset}
Покупка: {buy_price:.2f} EUR ({buy_exchange})
Продажа: {sell_price:.2f} EUR ({sell_exchange})
Прибыль: {profit:.2f} EUR ✅
"""
                        bot.send_message(chat_id=TELEGRAM_CHAT_ID, text=message)
                        print(message)

# 🔁 Цикл
while True:
    check_arbitrage()
    time.sleep(SLEEP_TIME)
