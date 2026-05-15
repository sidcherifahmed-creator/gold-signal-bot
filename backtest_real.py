"""
====================================================
BACKTEST حقيقي — يفحص TP vs SL على بيانات فعلية
====================================================
"""

import pandas as pd
import numpy as np
import sys
sys.path.insert(0, '.')
from strategy import generate_signals, filter_signals, SYMBOLS, CONFIG


def backtest_real(df: pd.DataFrame, symbol: str = "XAU/USD") -> dict:
    """
    باك تيست حقيقي:
    لكل إشارة، يفحص الشمعات التالية ويرى:
    - هل وصل السعر للـ TP أولاً؟ = ربح
    - هل وصل السعر للـ SL أولاً؟ = خسارة
    - هل انتهت 20 شمعة بدون نتيجة؟ = نتيجة بالسعر الأخير
    """
    sl_pips  = SYMBOLS.get(symbol, {}).get("sl_pips", 15)
    rr       = CONFIG["risk_reward"]

    df = generate_signals(df, symbol)
    df = filter_signals(df)

    signals = df[df["valid_signal"]].copy()

    if signals.empty:
        return _empty_result()

    results = []
    max_bars = 20  # أقصى عدد شمعات للانتظار

    for i, (idx, row) in enumerate(signals.iterrows()):
        signal_type = "BUY" if row["buy_signal"] else "SELL"
        entry = row["close"]

        if signal_type == "BUY":
            tp = entry + (sl_pips * rr)
            sl = entry - sl_pips
        else:
            tp = entry - (sl_pips * rr)
            sl = entry + sl_pips

        # ابحث عن موقع هذه الشمعة في الـ DataFrame الأصلي
        try:
            pos = df.index.get_loc(idx)
        except KeyError:
            continue

        # فحص الشمعات التالية
        outcome    = "timeout"
        pnl        = 0.0
        bars_taken = 0

        for bar in range(1, max_bars + 1):
            next_pos = pos + bar
            if next_pos >= len(df):
                break

            next_row   = df.iloc[next_pos]
            bars_taken = bar

            if signal_type == "BUY":
                if next_row["high"] >= tp:
                    outcome = "WIN"
                    pnl     = sl_pips * rr
                    break
                if next_row["low"] <= sl:
                    outcome = "LOSS"
                    pnl     = -sl_pips
                    break
            else:
                if next_row["low"] <= tp:
                    outcome = "WIN"
                    pnl     = sl_pips * rr
                    break
                if next_row["high"] >= sl:
                    outcome = "LOSS"
                    pnl     = -sl_pips
                    break

        # Timeout — نحسب بسعر الإغلاق الأخير
        if outcome == "timeout":
            last_pos   = min(pos + max_bars, len(df) - 1)
            last_close = df.iloc[last_pos]["close"]
            if signal_type == "BUY":
                pnl = last_close - entry
            else:
                pnl = entry - last_close
            outcome = "WIN" if pnl > 0 else "LOSS"

        results.append({
            "time":        idx,
            "symbol":      symbol,
            "type":        signal_type,
            "entry":       round(entry, 2),
            "tp":          round(tp, 2),
            "sl":          round(sl, 2),
            "outcome":     outcome,
            "pnl":         round(pnl, 2),
            "bars_taken":  bars_taken,
            "rsi":         round(row["rsi"], 1),
        })

    return _compute_stats(results, symbol)


def _empty_result():
    return {
        "total": 0, "wins": 0, "losses": 0,
        "win_rate": 0, "total_pnl": 0,
        "avg_win": 0, "avg_loss": 0,
        "profit_factor": 0, "details": []
    }


def _compute_stats(results: list, symbol: str) -> dict:
    if not results:
        return _empty_result()

    wins   = [r for r in results if r["outcome"] == "WIN"]
    losses = [r for r in results if r["outcome"] == "LOSS"]

    total      = len(results)
    win_count  = len(wins)
    loss_count = len(losses)
    win_rate   = round(win_count / total * 100, 1) if total > 0 else 0
    total_pnl  = round(sum(r["pnl"] for r in results), 2)

    avg_win  = round(sum(r["pnl"] for r in wins)   / win_count  if wins   else 0, 2)
    avg_loss = round(sum(r["pnl"] for r in losses) / loss_count if losses else 0, 2)

    gross_profit = sum(r["pnl"] for r in wins)
    gross_loss   = abs(sum(r["pnl"] for r in losses))
    profit_factor = round(gross_profit / gross_loss if gross_loss > 0 else 0, 2)

    return {
        "symbol":        symbol,
        "total":         total,
        "wins":          win_count,
        "losses":        loss_count,
        "win_rate":      win_rate,
        "total_pnl":     total_pnl,
        "avg_win":       avg_win,
        "avg_loss":      avg_loss,
        "profit_factor": profit_factor,
        "details":       results,
    }


def print_report(stats: dict):
    """طباعة تقرير مفصّل"""
    sym  = stats.get("symbol", "?")
    info = SYMBOLS.get(sym, {"name": sym, "emoji": "📊"})

    print(f"\n{info['emoji']} {info['name']} ({sym})")
    print("─" * 45)
    print(f"  إجمالي الإشارات:  {stats['total']}")
    print(f"  إشارات رابحة:     {stats['wins']}  ({stats['win_rate']}%)")
    print(f"  إشارات خاسرة:     {stats['losses']}")
    print(f"  صافي النقاط:      {stats['total_pnl']}")
    print(f"  متوسط الربح:      {stats['avg_win']}")
    print(f"  متوسط الخسارة:    {stats['avg_loss']}")
    print(f"  Profit Factor:    {stats['profit_factor']}")

    # آخر 5 إشارات
    if stats["details"]:
        print("\n  آخر 5 إشارات:")
        for r in stats["details"][-5:]:
            icon = "✅" if r["outcome"] == "WIN" else "❌"
            t    = pd.to_datetime(r["time"]).strftime("%d/%m %H:%M")
            print(f"  {icon} {r['type']:4} @ {r['entry']:>10} | PnL: {r['pnl']:>7} | {t}")


if __name__ == "__main__":
    # تشغيل مع بيانات تجريبية
    from data_fetcher import fetch_all_demo
    print("=" * 55)
    print("BACKTEST حقيقي — فحص TP vs SL على كل إشارة")
    print("=" * 55)

    all_data = fetch_all_demo()
    all_results = {}

    for symbol, df in all_data.items():
        stats = backtest_real(df, symbol)
        all_results[symbol] = stats
        print_report(stats)

    # ملخص إجمالي
    print("\n" + "=" * 55)
    print("ملخص إجمالي — جميع الازواج")
    print("=" * 55)
    total_signals = sum(r["total"]    for r in all_results.values())
    total_wins    = sum(r["wins"]     for r in all_results.values())
    total_pnl     = sum(r["total_pnl"] for r in all_results.values())
    overall_wr    = round(total_wins / total_signals * 100, 1) if total_signals > 0 else 0
    print(f"  الإشارات الكلية:  {total_signals}")
    print(f"  الرابحة:          {total_wins}  ({overall_wr}%)")
    print(f"  صافي النقاط:      {round(total_pnl, 2)}")
    print("=" * 55)
