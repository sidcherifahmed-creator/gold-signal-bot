# 🚀 دليل التشغيل الكامل — Gold Signal Bot

---

## الخطوة 1 — تثبيت Python

1. اذهب إلى: https://python.org/downloads
2. حمّل Python 3.11
3. ثبّته (ضع علامة على "Add to PATH")

---

## الخطوة 2 — تثبيت المكتبات

افتح CMD أو Terminal واكتب:
```
pip install -r requirements.txt
```

---

## الخطوة 3 — إنشاء بوت Telegram

1. افتح Telegram وابحث عن **@BotFather**
2. أرسل: `/newbot`
3. اختر اسماً للبوت (مثلاً: Gold Signals Bot)
4. احفظ الـ **TOKEN** الذي يعطيك إياه
5. افتح **@userinfobot** واحصل على **CHAT_ID** الخاص بك

---

## الخطوة 4 — الحصول على API Key مجاني

1. اذهب إلى: https://twelvedata.com/register
2. سجّل حساباً مجانياً
3. احصل على API Key من لوحة التحكم

---

## الخطوة 5 — إعداد الملفات

افتح ملف **telegram_bot.py** وعدّل:
```python
TELEGRAM_TOKEN   = "ضع TOKEN هنا"
TELEGRAM_CHAT_ID = "ضع CHAT_ID هنا"
```

افتح ملف **data_fetcher.py** وعدّل:
```python
API_KEY = "ضع API Key هنا"
```

افتح ملف **main.py** وعدّل:
```python
DEMO_MODE = False  # غيّر من True إلى False
```

---

## الخطوة 6 — التشغيل المحلي (اختبار)

```
python main.py
```

---

## الخطوة 7 — التشغيل 24/7 على Railway (مجاني)

1. اذهب إلى: https://railway.app
2. سجّل بحساب GitHub
3. اضغط "New Project" → "Deploy from GitHub"
4. ارفع ملفات البوت
5. أضف متغيرات البيئة:
   - `TELEGRAM_TOKEN`
   - `TELEGRAM_CHAT_ID`
   - `API_KEY`

---

## هيكل الملفات

```
gold_bot/
├── main.py           # الملف الرئيسي — شغّله
├── strategy.py       # الاستراتيجية والإشارات
├── data_fetcher.py   # جلب بيانات الذهب
├── telegram_bot.py   # إرسال الإشارات
├── requirements.txt  # المكتبات المطلوبة
└── README.md         # هذا الملف
```

---

## استكشاف الأخطاء

**مشكلة API:** تأكد من أن مفتاحك صحيح وأن لديك اتصال إنترنت

**مشكلة Telegram:** تأكد من أن البوت مشرف في القناة

**لا توجد إشارات:** طبيعي — الاستراتيجية تنتظر الإعداد المثالي
