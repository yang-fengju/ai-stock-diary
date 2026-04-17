"""大盘综合分析"""

import pandas as pd
from src.analyzer.technical import calc_all_indicators, detect_signals


def analyze_market_trend(index_data: pd.DataFrame) -> dict:
    """分析大盘趋势

    Args:
        index_data: 指数日线数据

    Returns:
        dict: {trend, strength, key_levels, signals, summary}
    """
    if index_data.empty or len(index_data) < 5:
        return {"trend": "数据不足", "strength": 0, "signals": [], "summary": "数据不足，无法分析"}

    df = calc_all_indicators(index_data)
    latest = df.iloc[-1]
    prev = df.iloc[-2]

    # 判断趋势
    change = (latest["close"] - prev["close"]) / prev["close"] * 100

    # 综合多个指标判断趋势
    bullish_score = 0
    total_checks = 0

    # 均线判断
    for ma in ["ma5", "ma10", "ma20"]:
        if ma in df.columns and not pd.isna(latest[ma]):
            total_checks += 1
            if latest["close"] > latest[ma]:
                bullish_score += 1

    # MACD判断
    if "dif" in df.columns:
        total_checks += 1
        if latest["dif"] > latest["dea"]:
            bullish_score += 1

    # RSI判断
    if "rsi12" in df.columns and not pd.isna(latest["rsi12"]):
        total_checks += 1
        if latest["rsi12"] > 50:
            bullish_score += 1

    strength = int(bullish_score / max(total_checks, 1) * 100)

    if strength >= 70:
        trend = "偏多"
    elif strength <= 30:
        trend = "偏空"
    else:
        trend = "震荡"

    # 关键价位
    key_levels = {}
    if "ma20" in df.columns and not pd.isna(latest["ma20"]):
        key_levels["ma20"] = round(latest["ma20"], 2)
    if "boll_upper" in df.columns and not pd.isna(latest["boll_upper"]):
        key_levels["upper_resistance"] = round(latest["boll_upper"], 2)
        key_levels["lower_support"] = round(latest["boll_lower"], 2)

    # 近期高低点
    recent_5 = df.tail(5)
    key_levels["recent_high"] = round(recent_5["high"].max(), 2)
    key_levels["recent_low"] = round(recent_5["low"].min(), 2)

    # 技术信号
    signals = detect_signals(df)

    # 生成文字总结
    signal_text = "、".join(s["type"] for s in signals) if signals else "无明显信号"
    summary = (
        f"收于{latest['close']:.2f}，涨跌幅{change:+.2f}%。"
        f"趋势{trend}（强度{strength}分），{signal_text}。"
    )

    return {
        "trend": trend,
        "strength": strength,
        "change_pct": round(change, 2),
        "close": round(latest["close"], 2),
        "key_levels": key_levels,
        "signals": signals,
        "summary": summary,
        "indicators": {
            "ma5": round(latest.get("ma5", 0), 2) if not pd.isna(latest.get("ma5")) else None,
            "ma10": round(latest.get("ma10", 0), 2) if not pd.isna(latest.get("ma10")) else None,
            "ma20": round(latest.get("ma20", 0), 2) if not pd.isna(latest.get("ma20")) else None,
            "rsi12": round(latest.get("rsi12", 0), 2) if not pd.isna(latest.get("rsi12")) else None,
            "macd": round(latest.get("macd", 0), 4) if not pd.isna(latest.get("macd")) else None,
        }
    }


def analyze_market_sentiment(sentiment_data: dict) -> dict:
    """分析市场情绪

    Args:
        sentiment_data: fetch_market_sentiment()的返回值

    Returns:
        dict: {level, score, description}
    """
    if not sentiment_data:
        return {"level": "未知", "score": 50, "description": "无数据"}

    score = 50  # 中性起始

    # 涨跌家数
    up = sentiment_data.get("up_count", 0)
    down = sentiment_data.get("down_count", 0)
    total = up + down
    if total > 0:
        up_ratio = up / total
        score += (up_ratio - 0.5) * 40  # ±20分

    # 涨停跌停
    limit_up = sentiment_data.get("limit_up", 0)
    limit_down = sentiment_data.get("limit_down", 0)
    if limit_up > 30:
        score += 10
    elif limit_up > 15:
        score += 5
    if limit_down > 20:
        score -= 10
    elif limit_down > 10:
        score -= 5

    # 北向资金
    import math
    north_flow = sentiment_data.get("north_flow", 0)
    if north_flow is None or (isinstance(north_flow, float) and math.isnan(north_flow)):
        north_flow = 0
    if north_flow > 50e4:  # 50亿以上
        score += 10
    elif north_flow > 0:
        score += 5
    elif north_flow < -50e4:
        score -= 10
    elif north_flow < 0:
        score -= 5

    score = max(0, min(100, score))

    if score >= 75:
        level = "极度乐观"
    elif score >= 60:
        level = "偏乐观"
    elif score >= 40:
        level = "中性"
    elif score >= 25:
        level = "偏悲观"
    else:
        level = "极度悲观"

    desc_parts = []
    if total > 0:
        desc_parts.append(f"涨跌比{up}:{down}")
    if limit_up:
        desc_parts.append(f"涨停{limit_up}家")
    if limit_down:
        desc_parts.append(f"跌停{limit_down}家")
    if north_flow and north_flow != 0:
        direction = "流入" if north_flow > 0 else "流出"
        desc_parts.append(f"北向净{direction}{abs(north_flow)/1e4:.1f}亿")

    return {
        "level": level,
        "score": round(score),
        "description": "，".join(desc_parts) if desc_parts else "数据不足",
    }
