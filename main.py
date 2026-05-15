"""
====================================================
SIGNAL BOT — الملف الرئيسي للتشغيل
الأزواج: XAU/USD | XAG/USD | SPX | NDX | DJI
====================================================
"""

import time
import threading
from datetime import datetime, date

from data_fetcher import fetch_all_demo, fetch_all_symbols, is_market_open, SYMBOL_MAP
from strategy import generate_signals, filter_signals, get_latest_signal, run_backtest, SYMBOLS
from telegram_bot import send_telegram_message, send_daily_summary, send_startup_message


# ==========================================
# الإعداد
# ==========================================
DEMO_MODE = False   # غيّر إلى False عندما تضع API keys

# تتبع الإشارات لكل زوج
last_signal_times = {s: None for s in SYMBOL_MAP}
daily_stats = {
    s: {"buy": 0, "sell": 0, "total": 0}
    for s in SYMBOL_MAP
}
last_reset_date = date.today()


def reset_daily_counters():
    global daily_stats, last_reset_date
    today = date.today()
    if today != last_reset_date:
        for s in daily_stats:
            daily_stats[s] = {"buy": 0, "sell": 0, "total": 0}
        last_reset_date = today
        print(f"🔄 تم تصفير العدادات اليومية — {today}")


def process_symbol(symbol, df):
    """معالجة زوج واحد وإرسال إشارته"""
    global last_signal_times, daily_stats

    sym_info = SYMBOLS.get(symbol, {"name": symbol, "emoji": "📊"})

    # التحقق من السوق
    if not DEMO_MODE and not is_market_open(symbol):
        return

    # توليد الإشارات
    df = generate_signals(df, symbol)
    df = filter_signals(df)
    signal = get_latest_signal(df, symbol)

    if signal is None:
        print(f"⏳ {sym_info['emoji']} {sym_info['name']}: لا توجد إشارة")
        return

    # تجنب التكرار
    if signal["time"] == last_signal_times[symbol]:
        print(f"⏭️ {sym_info['emoji']} {sym_info['name']}: مرسلة مسبقاً")
        return

    # الحد الأقصى اليومي
    if daily_stats[symbol]["total"] >= 6:
        print(f"🛑 {sym_info['name']}: وصل الحد الأقصى 6 إشارات")
        return

    # إرسال الإشارة
    sig_type = signal["type"]
    print(f"\n{'🟢' if sig_type == 'BUY' else '🔴'} {sym_info['name']} {sig_type} @ {signal['entry']}")

    if DEMO_MODE:
        print(signal["message"])
        print("-" * 40)
    else:
        send_telegram_message(signal["message"])

    # تحديث العدادات
    last_signal_times[symbol] = signal["time"]
    daily_stats[symbol]["total"] += 1
    if sig_type == "BUY":
        daily_stats[symbol]["buy"] += 1
    else:
        daily_stats[symbol]["sell"] += 1


def check_all_signals():
    """فحص جميع الأزواج دفعة واحدة"""
    reset_daily_counters()
    print(f"\n{'='*50}")
    print(f"⏰ فحص الإشارات — {datetime.now().strftime('%H:%M:%S')}")
    print(f"{'='*50}")

    if DEMO_MODE:
        all_data = fetch_all_demo()
    else:
        all_data = fetch_all_symbols()

    for symbol, df in all_data.items():
        if not df.empty:
            process_symbol(symbol, df)


def run_backtest_all():
    """باك تيست لجميع الأزواج"""
    print("\n" + "="*55)
    print("📊 تقرير الباك تيست — جميع الأزواج — H15")
    print("="*55)

    all_data = fetch_all_demo()

    for symbol, df in all_data.items():
        sym_info = SYMBOLS.get(symbol, {"name": symbol, "emoji": "📊"})
        df = generate_signals(df, symbol)
        df = filter_signals(df)
        results = run_backtest(df)

        print(f"\n{sym_info['emoji']} {sym_info['name']} ({symbol})")
        print(f"  الإشارات:  {results['total_signals']}  |  "
              f"شراء: {results['buy_signals']}  |  "
              f"بيع: {results['sell_signals']}")
        print(f"  الفوز:     {results['win_rate']}%  |  "
              f"النقاط: {results['total_pips']}")

    print("\n" + "="*55)


def send_daily_report():
    """ملخص يومي لجميع الأزواج"""
    today = datetime.now().strftime("%d/%m/%Y")
    lines = [f"📊 ملخص اليوم — {today}", "━"*30]
    for symbol, stats in daily_stats.items():
        sym_info = SYMBOLS.get(symbol, {"name": symbol, "emoji": "📊"})
        lines.append(
            f"{sym_info['emoji']} {sym_info['name']}: "
            f"✅{stats['buy']} 🔴{stats['sell']} | إجمالي: {stats['total']}"
        )
    lines.append("━"*30)
    message = "\n".join(lines)
    if DEMO_MODE:
        print("\n" + message)
    else:
        send_telegram_message(message)


def schedule_loop():
    """حلقة الجدولة اليدوية كل 15 دقيقة"""
    import time as t
    while True:
        check_all_signals()
        t.sleep(15 * 60)  # انتظر 15 دقيقة


def daily_report_loop():
    """إرسال ملخص يومي عند 23:55"""
    import time as t
    while True:
        now = datetime.now()
        if now.hour == 23 and now.minute == 55:
            send_daily_report()
            t.sleep(70)
        t.sleep(30)


def main():
    print("""
╔═══════════════════════════════════════════╗
║      MULTI-ASSET SIGNAL BOT — بدء التشغيل  ║
║  XAU | XAG | SPX | NDX | DJI              ║
╚═══════════════════════════════════════════╝
""")

    # باك تيست أولاً
    run_backtest_all()

    # رسالة البداية
    if not DEMO_MODE:
        send_startup_message()

    mode = "تجريبي" if DEMO_MODE else "حقيقي"
    print(f"\n✅ البوت يعمل الآن — وضع {mode}")
    print("⏰ يفحص الإشارات كل 15 دقيقة لجميع الأزواج\n")

    # تشغيل الفحص الأول فوراً
    check_all_signals()

    # تشغيل الخيوط المتوازية
    t1 = threading.Thread(target=schedule_loop, daemon=True)
    t2 = threading.Thread(target=daily_report_loop, daemon=True)
    t1.start()
    t2.start()

    # إبقاء البرنامج يعمل
    while True:
        time.sleep(60)


if __name__ == "__main__":
    main()
