"""
====================================================
جلب بيانات جميع الأزواج — Twelve Data API (مجاني)
====================================================
الأزواج المدعومة:
  XAU/USD  — الذهب
  XAG/USD  — الفضة
  SPX      — S&P 500
  NDX      — Nasdaq 100
  DJI      — Dow Jones US30
====================================================
"""

import requests
import pandas as pd
import numpy as np
from datetime import datetime

API_KEY = "2ec5ba9f8e1043618917a7821de3ca56"

SYMBOL_MAP = {
    "XAU/USD": "XAU/USD",
    "XAG/USD": "XAG/USD",
    "SPX":     "SPX",
    "NDX":     "NDX",
    "DJI":     "DJI",
}

DEMO_BASE_PRICES = {
    "XAU/USD": 4650.0,
    "XAG/USD": 33.5,
    "SPX":     5250.0,
    "NDX":     18400.0,
    "DJI":     39800.0,
}

DEMO_VOLATILITY = {
    "XAU/USD": 3.0,
    "XAG/USD": 0.15,
    "SPX":     8.0,
    "NDX":     30.0,
    "DJI":     60.0,
}


def fetch_data(symbol="XAU/USD", interval="15min", outputsize=500):
    api_symbol = SYMBOL_MAP.get(symbol, symbol)
    url = "https://api.twelvedata.com/time_series"
    params = {
        "symbol": api_symbol,
        "interval": interval,
        "outputsize": outputsize,
        "apikey": API_KEY,
        "format": "JSON",
    }
    try:
        response = requests.get(url, params=params, timeout=10)
        data = response.json()
        if "values" not in data:
            print(f"❌ {symbol}: {data.get('message', 'خطأ')}")
            return pd.DataFrame()
        df = pd.DataFrame(data["values"])
        df["datetime"] = pd.to_datetime(df["datetime"])
        df = df.set_index("datetime").sort_index()
        for col in ["open", "high", "low", "close", "volume"]:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col])
        print(f"✅ {symbol}: تم جلب {len(df)} شمعة")
        return df
    except Exception as e:
        print(f"❌ {symbol}: {e}")
        return pd.DataFrame()


def fetch_all_symbols(interval="15min", outputsize=500):
    results = {}
    for symbol in SYMBOL_MAP:
        df = fetch_data(symbol, interval, outputsize)
        if not df.empty:
            results[symbol] = df
    return results


def fetch_demo_data(symbol="XAU/USD", periods=500):
    base_price = DEMO_BASE_PRICES.get(symbol, 1000.0)
    volatility = DEMO_VOLATILITY.get(symbol, 5.0)
    np.random.seed(abs(hash(symbol)) % 100)
    dates = pd.date_range(end=pd.Timestamp.now(), periods=periods, freq="15min")
    price = base_price
    prices = []
    for _ in range(periods):
        change = np.random.normal(0, volatility)
        price += change
        price = max(base_price * 0.85, min(base_price * 1.15, price))
        prices.append(price)
    df = pd.DataFrame(index=dates)
    df["close"]  = prices
    df["open"]   = [p + np.random.uniform(-volatility*0.3, volatility*0.3) for p in prices]
    df["high"]   = [max(o,c) + abs(np.random.normal(0, volatility*0.2)) for o,c in zip(df["open"], df["close"])]
    df["low"]    = [min(o,c) - abs(np.random.normal(0, volatility*0.2)) for o,c in zip(df["open"], df["close"])]
    df["volume"] = np.random.randint(100, 1000, periods)
    return df


def fetch_all_demo():
    return {symbol: fetch_demo_data(symbol) for symbol in SYMBOL_MAP}


def is_market_open(symbol="XAU/USD"):
    now     = datetime.utcnow()
    weekday = now.weekday()
    if symbol in ["XAU/USD", "XAG/USD"]:
        if weekday == 5: return False
        if weekday == 6 and now.hour < 22: return False
        if weekday == 4 and now.hour >= 21: return False
        return True
    if symbol in ["SPX", "NDX", "DJI"]:
        if weekday >= 5: return False
        if now.hour < 13 or (now.hour == 13 and now.minute < 30): return False
        if now.hour >= 20: return False
        return True
    return True
