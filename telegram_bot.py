"""
====================================================
بوت Telegram — نشر إشارات جميع الأزواج
====================================================
خطوات الإعداد:
1. ابحث عن @BotFather على Telegram
2. أرسل /newbot واتبع التعليمات
3. انسخ TOKEN وضعه هنا
4. أضف البوت لقناتك واجعله مشرفاً
5. احصل على CHAT_ID من @userinfobot
====================================================
"""

import requests
from datetime import datetime

TELEGRAM_TOKEN   = "8773330310:AAEhsw79IviiP1MZ6dnwlu4NrNu5GvaUMPU"
TELEGRAM_CHAT_ID = "-1003959930384"


def send_telegram_message(message):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {
        "chat_id":    TELEGRAM_CHAT_ID,
        "text":       message,
        "parse_mode": "HTML",
    }
    try:
        response = requests.post(url, json=payload, timeout=10)
        result = response.json()
        if result.get("ok"):
            print("✅ تم الإرسال على Telegram")
            return True
        else:
            print(f"❌ فشل: {result.get('description', 'خطأ')}")
            return False
    except Exception as e:
        print(f"❌ Telegram: {e}")
        return False


def send_daily_summary(all_stats):
    today = datetime.now().strftime("%d/%m/%Y")
    total = sum(s["total"] for s in all_stats.values())
    message = f"📊 <b>ملخص اليوم — {today}</b>\nإجمالي الإشارات: {total}"
    return send_telegram_message(message)


def send_startup_message():
    message = """🚀 <b>Multi-Asset Signal Bot — تم التشغيل</b>
━━━━━━━━━━━━━━━━━
🥇 XAU/USD — الذهب
🥈 XAG/USD — الفضة
📊 SPX     — S&P 500
💻 NDX     — Nasdaq 100
🏦 DJI     — Dow Jones US30
━━━━━━━━━━━━━━━━━
⏱ الفريم: 15 دقيقة | 6 إشارات/زوج/يوم
✅ النظام يعمل 24/7"""
    return send_telegram_message(message)


def test_connection():
    return send_telegram_message("🔧 اختبار الاتصال ✅")
