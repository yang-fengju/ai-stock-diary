"""策略信号生成"""

from src.analyzer.technical import calc_all_indicators, detect_signals


def generate_signals(market_analysis: dict, sentiment: dict,
                     sector_analysis: dict, portfolio_summary: dict = None) -> dict:
    """综合生成操作建议

    Args:
        market_analysis: 大盘分析结果
        sentiment: 市场情绪分析
        sector_analysis: 板块分析结果
        portfolio_summary: 当前持仓概览（可选）

    Returns:
        dict: {
            overall_view: "看多/看空/观望",
            confidence: 0-100,
            suggestions: [{action, target, reason, risk_level}],
            summary: str
        }
    """
    # 综合评分
    score = 50  # 中性起始

    # 大盘趋势权重最大
    trend = market_analysis.get("trend", "震荡")
    strength = market_analysis.get("strength", 50)
    if trend == "偏多":
        score += (strength - 50) * 0.4
    elif trend == "偏空":
        score -= (50 - strength) * 0.4

    # 市场情绪
    sentiment_score = sentiment.get("score", 50)
    score += (sentiment_score - 50) * 0.3

    # 技术信号
    signals = market_analysis.get("signals", [])
    for s in signals:
        if s["type"] in ["MACD金叉", "KDJ金叉", "站上20日线", "均线多头"]:
            score += 5
        elif s["type"] in ["MACD死叉", "KDJ死叉", "跌破20日线", "均线空头"]:
            score -= 5
        elif s["type"] in ["RSI超买", "突破布林上轨"]:
            score -= 3  # 超买反而要谨慎
        elif s["type"] in ["RSI超卖", "跌破布林下轨"]:
            score += 3  # 超卖可能反弹

    score = max(0, min(100, score))

    # 判断总体观点
    if score >= 65:
        overall_view = "偏多"
    elif score <= 35:
        overall_view = "偏空"
    else:
        overall_view = "观望"

    # 生成建议
    suggestions = []

    if portfolio_summary:
        positions = portfolio_summary.get("positions", [])
        cash_ratio = portfolio_summary.get("cash", 0) / max(portfolio_summary.get("total_assets", 1), 1)

        if overall_view == "偏多" and cash_ratio > 0.3:
            suggestions.append({
                "action": "可适当建仓",
                "reason": f"大盘{trend}，情绪{sentiment.get('level', '未知')}，仓位偏低",
                "risk_level": "中",
            })
        elif overall_view == "偏空" and cash_ratio < 0.5:
            suggestions.append({
                "action": "建议减仓",
                "reason": f"大盘{trend}，技术面偏弱，控制风险",
                "risk_level": "高",
            })

        # 检查持仓止盈止损
        for pos in positions:
            if pos.get("current_price") and pos.get("avg_cost"):
                profit_pct = (pos["current_price"] - pos["avg_cost"]) / pos["avg_cost"]
                if profit_pct <= -0.08:
                    suggestions.append({
                        "action": "止损",
                        "target": f"{pos['name']}({pos['code']})",
                        "reason": f"亏损{profit_pct*100:.1f}%，触及止损线",
                        "risk_level": "高",
                    })
                elif profit_pct >= 0.15:
                    suggestions.append({
                        "action": "止盈",
                        "target": f"{pos['name']}({pos['code']})",
                        "reason": f"盈利{profit_pct*100:.1f}%，达到止盈线",
                        "risk_level": "低",
                    })
    else:
        if overall_view == "偏多":
            suggestions.append({
                "action": "可关注低价可转债或宽基ETF",
                "reason": "市场环境偏暖，适合布局",
                "risk_level": "中",
            })
        elif overall_view == "偏空":
            suggestions.append({
                "action": "观望为主，控制仓位",
                "reason": "市场偏弱，等待企稳信号",
                "risk_level": "低",
            })
        else:
            suggestions.append({
                "action": "轻仓观望",
                "reason": "方向不明确，等待更清晰的信号",
                "risk_level": "低",
            })

    # 关注的热门板块
    top_sectors = sector_analysis.get("top_inflow", [])[:3]
    if top_sectors:
        sector_names = "、".join(s["name"] for s in top_sectors)
        suggestions.append({
            "action": "关注热门板块",
            "target": sector_names,
            "reason": "资金持续流入",
            "risk_level": "中",
        })

    # 总结
    signal_text = "、".join(s["type"] for s in signals[:3]) if signals else "无明显信号"
    summary = (
        f"综合评分{score:.0f}分，总体{overall_view}。"
        f"大盘{trend}（强度{strength}），"
        f"情绪{sentiment.get('level', '未知')}（{sentiment.get('score', '?')}分），"
        f"技术信号: {signal_text}。"
    )

    return {
        "overall_view": overall_view,
        "confidence": round(score),
        "suggestions": suggestions,
        "summary": summary,
    }
