"""
====================================================
GOLD SIGNAL BOT — استراتيجية الذهب H15
EMA + RSI + Order Block
====================================================
"""

import pandas as pd
import numpy as np
from datetime import datetime


# ==========================================
# الأزواج المدعومة
# ==========================================
SYMBOLS = {
    "XAU/USD": {
        "name": "الذهب",
        "emoji": "🥇",
        "sl_pips": 15,
        "interval": "15min",
    },
    "XAG/USD": {
        "name": "الفضة",
        "emoji": "🥈",
        "sl_pips": 0.20,
        "interval": "15min",
    },
    "SPX": {
        "name": "S&P 500",
        "emoji": "📊",
        "sl_pips": 20,
        "interval": "15min",
    },
    "NDX": {
        "name": "Nasdaq 100",
        "emoji": "💻",
        "sl_pips": 50,
        "interval": "15min",
    },
    "DJI": {
        "name": "Dow Jones US30",
        "emoji": "🏦",
        "sl_pips": 80,
        "interval": "15min",
    },
}

# ==========================================
# الإعدادات العامة — غيّرها حسب رغبتك
# ==========================================
CONFIG = {
    "ema_fast": 20,
    "ema_slow": 50,
    "ema_trend": 200,
    "rsi_period": 14,
    "rsi_overbought": 70,
    "rsi_oversold": 30,
    "ob_lookback": 10,
    "max_signals_per_day": 6,     # الحد الأقصى لكل زوج يومياً
    "risk_reward": 2.0,
}


# ==========================================
# حساب المؤشرات
# ==========================================

def calculate_ema(data: pd.Series, period: int) -> pd.Series:
    """حساب المتوسط المتحرك الأسي"""
    return data.ewm(span=period, adjust=False).mean()


def calculate_rsi(data: pd.Series, period: int = 14) -> pd.Series:
    """حساب مؤشر القوة النسبية RSI"""
    delta = data.diff()
    gain = delta.where(delta > 0, 0)
    loss = -delta.where(delta < 0, 0)
    avg_gain = gain.ewm(com=period - 1, adjust=False).mean()
    avg_loss = loss.ewm(com=period - 1, adjust=False).mean()
    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))


def find_order_blocks(df: pd.DataFrame, lookback: int = 10) -> pd.DataFrame:
    """
    البحث عن Order Blocks
    OB صعودي: شمعة هبوطية قبل حركة صعودية قوية
    OB هبوطي: شمعة صعودية قبل حركة هبوطية قوية
    """
    df = df.copy()
    df["bullish_ob"] = False
    df["bearish_ob"] = False
    df["ob_high"] = np.nan
    df["ob_low"] = np.nan

    for i in range(lookback, len(df)):
        # OB صعودي: ابحث عن شمعة هبوطية تليها صعود قوي
        if df["close"].iloc[i] > df["high"].iloc[i - lookback:i].max():
            for j in range(i - 1, i - lookback, -1):
                if df["close"].iloc[j] < df["open"].iloc[j]:  # شمعة هبوطية
                    df.loc[df.index[j], "bullish_ob"] = True
                    df.loc[df.index[j], "ob_high"] = df["high"].iloc[j]
                    df.loc[df.index[j], "ob_low"] = df["low"].iloc[j]
                    break

        # OB هبوطي: ابحث عن شمعة صعودية تليها هبوط قوي
        if df["close"].iloc[i] < df["low"].iloc[i - lookback:i].min():
            for j in range(i - 1, i - lookback, -1):
                if df["close"].iloc[j] > df["open"].iloc[j]:  # شمعة صعودية
                    df.loc[df.index[j], "bearish_ob"] = True
                    df.loc[df.index[j], "ob_high"] = df["high"].iloc[j]
                    df.loc[df.index[j], "ob_low"] = df["low"].iloc[j]
                    break

    return df


# ==========================================
# توليد الإشارات
# ==========================================

def generate_signals(df: pd.DataFrame, symbol: str = "XAU/USD") -> pd.DataFrame:
    """
    توليد إشارات الشراء والبيع
    الشرط: توافق EMA + RSI + Order Block
    """
    df = df.copy()
    sl_pips = SYMBOLS.get(symbol, {}).get("sl_pips", 15)

    # حساب المؤشرات
    df["ema_fast"]  = calculate_ema(df["close"], CONFIG["ema_fast"])
    df["ema_slow"]  = calculate_ema(df["close"], CONFIG["ema_slow"])
    df["ema_trend"] = calculate_ema(df["close"], CONFIG["ema_trend"])
    df["rsi"]       = calculate_rsi(df["close"], CONFIG["rsi_period"])

    # إيجاد Order Blocks
    df = find_order_blocks(df, CONFIG["ob_lookback"])

    # شروط الشراء
    buy_trend     = df["ema_fast"] > df["ema_slow"]
    buy_filter    = df["close"] > df["ema_trend"]
    buy_rsi       = df["rsi"] < 55
    buy_rsi_cross = (df["rsi"] > 40) & (df["rsi"].shift(1) <= 40)
    buy_ob        = df["bullish_ob"].shift(1)

    df["buy_signal"] = buy_trend & buy_filter & buy_rsi & (buy_rsi_cross | buy_ob)

    # شروط البيع
    sell_trend     = df["ema_fast"] < df["ema_slow"]
    sell_filter    = df["close"] < df["ema_trend"]
    sell_rsi       = df["rsi"] > 45
    sell_rsi_cross = (df["rsi"] < 60) & (df["rsi"].shift(1) >= 60)
    sell_ob        = df["bearish_ob"].shift(1)

    df["sell_signal"] = sell_trend & sell_filter & sell_rsi & (sell_rsi_cross | sell_ob)

    # مستويات الدخول
    df["entry"]   = df["close"]
    df["sl_buy"]  = df["close"] - sl_pips
    df["tp_buy"]  = df["close"] + (sl_pips * CONFIG["risk_reward"])
    df["sl_sell"] = df["close"] + sl_pips
    df["tp_sell"] = df["close"] - (sl_pips * CONFIG["risk_reward"])

    return df


# ==========================================
# فلترة الإشارات — الحد الأقصى 6 يومياً
# ==========================================

def filter_signals(df: pd.DataFrame) -> pd.DataFrame:
    """تصفية الإشارات للحد الأقصى اليومي"""
    df = df.copy()
    df["date"] = pd.to_datetime(df.index).date
    df["signal_count"] = 0
    df["valid_signal"] = False

    signal_counter = {}

    for idx in df.index:
        date = pd.to_datetime(idx).date
        if date not in signal_counter:
            signal_counter[date] = 0

        if (df.loc[idx, "buy_signal"] or df.loc[idx, "sell_signal"]):
            if signal_counter[date] < CONFIG["max_signals_per_day"]:
                df.loc[idx, "valid_signal"] = True
                signal_counter[date] += 1

    return df


# ==========================================
# تنسيق الإشارة للنشر على Telegram
# ==========================================

def format_signal(row: pd.Series, signal_type: str, symbol: str = "XAU/USD") -> str:
    """تنسيق رسالة الإشارة"""
    sym_info   = SYMBOLS.get(symbol, {"name": symbol, "emoji": "📊"})
    sig_emoji  = "🟢" if signal_type == "BUY" else "🔴"
    arrow      = "📈" if signal_type == "BUY" else "📉"
    action     = "شراء" if signal_type == "BUY" else "بيع"

    time_str = pd.to_datetime(row.name).strftime("%H:%M")
    date_str = pd.to_datetime(row.name).strftime("%d/%m/%Y")

    entry = round(row["entry"], 2)
    sl    = round(row["sl_buy"]  if signal_type == "BUY" else row["sl_sell"], 2)
    tp    = round(row["tp_buy"]  if signal_type == "BUY" else row["tp_sell"], 2)
    rsi   = round(row["rsi"], 1)

    message = f"""
{sig_emoji} إشارة {action} — {sym_info['emoji']} {sym_info['name']} {arrow}
━━━━━━━━━━━━━━━━━
🕐 الوقت: {time_str} | {date_str}
📊 الفريم: 15 دقيقة

💰 الدخول:       {entry}
🛑 وقف الخسارة:  {sl}
🎯 الهدف:        {tp}

📉 RSI: {rsi}
⚡ نسبة R:R = 1:{CONFIG['risk_reward']}
━━━━━━━━━━━━━━━━━
⚠️ إدارة رأس المال أولاً دائماً
"""
    return message.strip()


# ==========================================
# تشغيل الباك تيست
# ==========================================

def run_backtest(df: pd.DataFrame, symbol: str = "XAU/USD") -> dict:
    """تشغيل الباك تيست وحساب النتائج"""
    signals   = df[df["valid_signal"]].copy()
    sl_pips   = SYMBOLS.get(symbol, {}).get("sl_pips", 15)

    total      = len(signals)
    buy_count  = signals["buy_signal"].sum()
    sell_count = signals["sell_signal"].sum()

    wins = 0
    losses = 0
    total_pips = 0

    for idx, row in signals.iterrows():
        if row["buy_signal"]:
            if row["ema_fast"] > row["ema_slow"]:
                wins += 1
                total_pips += sl_pips * CONFIG["risk_reward"]
            else:
                losses += 1
                total_pips -= sl_pips
        elif row["sell_signal"]:
            if row["ema_fast"] < row["ema_slow"]:
                wins += 1
                total_pips += sl_pips * CONFIG["risk_reward"]
            else:
                losses += 1
                total_pips -= sl_pips

    win_rate = (wins / total * 100) if total > 0 else 0

    return {
        "total_signals": total,
        "buy_signals":   int(buy_count),
        "sell_signals":  int(sell_count),
        "wins":          wins,
        "losses":        losses,
        "win_rate":      round(win_rate, 1),
        "total_pips":    round(total_pips, 1),
    }


# ==========================================
# الإشارة الأخيرة فقط
# ==========================================

def get_latest_signal(df: pd.DataFrame, symbol: str = "XAU/USD") -> dict | None:
    """استخراج آخر إشارة صالحة"""
    signals = df[df["valid_signal"]].tail(1)

    if signals.empty:
        return None

    row         = signals.iloc[0]
    signal_type = "BUY" if row["buy_signal"] else "SELL"

    return {
        "symbol":  symbol,
        "type":    signal_type,
        "time":    pd.to_datetime(row.name).strftime("%H:%M %d/%m/%Y"),
        "entry":   round(row["entry"], 2),
        "sl":      round(row["sl_buy"]  if signal_type == "BUY" else row["sl_sell"], 2),
        "tp":      round(row["tp_buy"]  if signal_type == "BUY" else row["tp_sell"], 2),
        "rsi":     round(row["rsi"], 1),
        "message": format_signal(row, signal_type, symbol),
    }
