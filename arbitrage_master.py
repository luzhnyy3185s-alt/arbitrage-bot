import requests, time, datetime, pandas as pd, traceback

# Telegram
TELEGRAM_TOKEN = "8354876947:AAFYCv22IkE_35y1fAo39osmKkTXVczSLy4"
TELEGRAM_CHAT_ID = "2029062309"

# Настройки
BASE_CURRENCY = "EUR"
FIAT_CURRENCIES = ["EUR", "USD", "PLN", "CZK"]
EURO_AMOUNT = 100
ALLOWED_METHODS = ["SEPA", "Revolut", "Wise"]
DAILY_REPORT_HOUR = 23
DAILY_REPORT_MINUTE = 59
STATUS_INTERVAL_MINUTES = 15

FEES = {"USDT": 1.0, "TRX": 1.0, "BTC": 0.0005, "ETH": 0.005}
daily_deals = []
last_status_time = time.time()

def send_telegram(msg):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    requests.post(url, data={"chat_id": TELEGRAM_CHAT_ID, "text": msg})

def get_exchange_rate(from_currency, to_currency):
    try:
        r = requests.get(f"https://api.exchangerate.host/latest?base={from_currency}&symbols={to_currency}")
        return float(r.json()["rates"][to_currency])
    except:
        return None

def get_binance_p2p(asset, fiat):
    try:
        url = "https://p2p.binance.com/bapi/c2c/v2/friendly/c2c/adv/search"
        payload = {
            "asset": asset,
            "fiat": fiat,
            "tradeType": "BUY",
            "page": 1,
            "rows": 5,
            "payTypes": ALLOWED_METHODS
        }
        r = requests.post(url, json=payload)
        return float(r.json()["data"][0]["adv"]["price"])
    except:
        return None

def get_okx_p2p(asset, fiat):
    try:
        r = requests.get(f"https://www.okx.com/v3/c2c/trading/otc-ticker?quoteCurrency={fiat}&baseCurrency={asset}&side=buy")
        return float(r.json()["data"]["price"])
    except:
        return None

def get_huobi_p2p(asset, fiat):
    try:
        r = requests.get(f"https://otc-api.huobi.com/v1/data/market/detail?coin={asset}&currency={fiat}&side=buy")
        offers = r.json()["data"]
        for offer in offers:
            if offer["payMethodName"] in ALLOWED_METHODS:
                return float(offer["price"])
    except:
        return None

def get_bybit_spot(symbol):
    try:
        r = requests.get(f"https://api.bybit.com/v2/public/tickers?symbol={symbol}")
        return float(r.json()["result"][0]["last_price"])
    except:
        return None

def get_mexc_spot(symbol):
    try:
        r = requests.get(f"https://api.mexc.com/api/v3/ticker/price?symbol={symbol}")
        return float(r.json()["price"])
    except:
        return None

def check_arbitrage(asset, symbols):
    fee = FEES.get(asset, 0)
    for fiat in FIAT_CURRENCIES:
        rate = get_exchange_rate(fiat, BASE_CURRENCY)
        if not rate: continue

        print(f"Проверяю {asset} в {fiat}")

        sources = {
            f"Binance P2P ({fiat})": get_binance_p2p(asset, fiat),
            f"OKX P2P ({fiat})": get_okx_p2p(asset, fiat),
            f"Huobi P2P ({fiat})": get_huobi_p2p(asset, fiat),
            f"Bybit Spot (USDT)": get_bybit_spot(symbols["bybit"]),
            f"MEXC Spot (USDT)": get_mexc_spot(symbols["mexc"])
        }

        for buy_name, buy_price in sources.items():
            for sell_name, sell_price in sources.items():
                if buy_name != sell_name and buy_price and sell_price:
                    amount = EURO_AMOUNT / (buy_price * rate)
                    after_fee = amount - fee
                    euro_back = after_fee * sell_price * rate
                    profit = euro_back - EURO_AMOUNT

                    log = {
                        "Time": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
                        "Asset": asset,
                        "Fiat": fiat,
                        "Buy": buy_name,
                        "Sell": sell_name,
                        "BuyPrice": buy_price,
                        "SellPrice": sell_price,
                        "Rate": rate,
                        "ProfitEUR": round(profit, 2)
                    }
                    daily_deals.append(log)
                    pd.DataFrame([log]).to_csv("arbitrage_log.csv", mode="a", header=False, index=False)

                    print(f"{asset} | {fiat} | {buy_name} → {sell_name} | Profit: {profit:.2f} EUR")

                    if True:
                        msg = (
                            f"💰 Арбитраж на {asset} в {fiat}!\n"
                            f"🔄 {buy_name} → {sell_name}\n"
                            f"📉 Купить: {buy_price:.4f} {fiat}\n"
                            f"📈 Продать: {sell_price:.4f} {fiat}\n"
                            f"💱 Курс {fiat} → EUR: {rate:.4f}\n"
                            f"💸 Комиссия TRC20: {fee} {asset}\n"
                            f"📊 Прибыль: {profit:.2f} EUR"
                        )
                        send_telegram(msg)

def send_daily_report():
    if not daily_deals: return
    top = sorted(daily_deals, key=lambda x: x["ProfitEUR"], reverse=True)[:5]
    msg = "📊 Топ-5 арбитражных сделок за день:\n"
    for d in top:
        msg += f"{d['Asset']} | {d['Fiat']} | {d['Buy']} → {d['Sell']} | 💰 {d['ProfitEUR']} EUR\n"
    send_telegram(msg)

def main_loop():
    global last_status_time
    send_telegram("🤖 Скрипт arbitrage_master запущен и готов к работе!")

    while True:
        now = datetime.datetime.now()
        print(f"[{now.strftime('%H:%M:%S')}] Запускаю проверку монет...")

        if now.hour == DAILY_REPORT_HOUR and now.minute == DAILY_REPORT_MINUTE:
            send_daily_report()
            daily_deals.clear()

        if time.time() - last_status_time >= STATUS_INTERVAL_MINUTES * 60:
            send_telegram(f"✅ Скрипт работает: {now.strftime('%H:%M:%S')}")
            last_status_time = time.time()

        coins = {
            "USDT": {"bybit": "USDTUSDT", "mexc": "USDT_USDT"},
            "TRX": {"bybit": "TRXUSDT", "mexc": "TRX_USDT"},
            "BTC": {"bybit": "BTCUSDT", "mexc": "BTC_USDT"},
            "ETH": {"bybit": "ETHUSDT", "mexc": "ETH_USDT"}
        }

        for asset, symbols in coins.items():
            check_arbitrage(asset, symbols)

        time.sleep(60)

# Авто-перезапуск при ошибке
while True:
    try:
        main_loop()
    except Exception as e:
        error_text = traceback.format_exc()
        print("❌ Ошибка:", error_text)
        send_telegram(f"⚠️ Скрипт упал с ошибкой:\n{error_text[:400]}")
        time.sleep(10)
        send_telegram("🔁 Перезапуск скрипта после сбоя...")
