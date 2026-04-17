"""盘前分析 — 生成今日操盘计划"""

import sys
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from config import get_day_number


def generate_morning_plan(market_data: dict, analysis: dict,
                          stock_data: dict, portfolio: dict) -> str:
    """生成盘前操盘计划（终端输出文本）

    Args:
        market_data: 上一交易日的市场数据
        analysis: 分析结果
        stock_data: 标的数据（ETF、可转债）
        portfolio: 账户持仓

    Returns:
        格式化的终端输出文本
    """
    day = get_day_number()
    date_str = datetime.now().strftime("%Y-%m-%d")
    weekdays = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
    weekday = weekdays[datetime.now().weekday()]

    market_trend = analysis.get("market_trend", {})
    sentiment = analysis.get("sentiment", {})
    strategy = analysis.get("strategy", {})
    sector = analysis.get("sector_industry", {})
    real = portfolio.get("real", {})

    lines = []
    lines.append("═" * 50)
    lines.append(f"  AI操盘手 · 盘前计划 · Day {day}")
    lines.append(f"  {date_str} {weekday}")
    lines.append("═" * 50)

    # 昨日回顾
    lines.append("\n【昨日回顾】")
    index_realtime = market_data.get("index_realtime", {})
    for code, info in list(index_realtime.items())[:3]:
        change = info.get("change_pct", 0)
        arrow = "▲" if change > 0 else "▼" if change < 0 else "─"
        lines.append(f"  {info['name']} {info['close']:.2f} {arrow}{change:+.2f}%")
    lines.append(f"  情绪: {sentiment.get('level', '未知')}({sentiment.get('score', '?')}分)"
                 f"  趋势: {market_trend.get('trend', '未知')}")

    # 今日关注板块
    lines.append("\n【今日关注】")
    top_inflow = sector.get("top_inflow", [])[:3]
    if top_inflow:
        hot_names = "、".join(s["name"] for s in top_inflow)
        lines.append(f"  热门板块: {hot_names}")
    top_outflow = sector.get("top_outflow", [])[:3]
    if top_outflow:
        cold_names = "、".join(s["name"] for s in top_outflow)
        lines.append(f"  回避板块: {cold_names}")

    # 操盘计划
    lines.append("\n【操盘计划】")
    suggestions = strategy.get("suggestions", [])
    if suggestions:
        for i, s in enumerate(suggestions, 1):
            icon = "⏳" if "观望" in s.get("action", "") else "🎯" if "建仓" in s.get("action", "") else "⚠️"
            text = s["action"]
            if "target" in s:
                text += f" → {s['target']}"
            lines.append(f"  {i}. {icon} {text}")
            lines.append(f"     {s.get('reason', '')}")
    else:
        lines.append("  1. ⏳ 观望为主，等待信号")

    # 低价可转债参考
    cheap_bonds = stock_data.get("cheap_bonds")
    if cheap_bonds is not None and not cheap_bonds.empty and len(cheap_bonds) > 0:
        lines.append("\n【低价可转债参考】(100元以内可买)")
        price_col = None
        name_col = None
        code_col = None
        for col in cheap_bonds.columns:
            if "价格" in col or "现价" in col or "收盘" in col:
                price_col = col
            if "转债名称" in col or "债券名称" in col:
                name_col = col
            if "转债代码" in col or "债券代码" in col:
                code_col = col
        if price_col and name_col:
            for _, row in cheap_bonds.head(5).iterrows():
                code = row[code_col] if code_col else "?"
                name = row[name_col]
                price = row[price_col]
                lines.append(f"  {code} {name}  ¥{price:.2f}")

    # 账户状态
    lines.append("\n【账户状态】")
    lines.append(f"  实盘: {real.get('total_assets', 100):.2f}元"
                 f" (收益{real.get('total_return_pct', 0):+.2f}%)")
    positions = real.get("positions", [])
    if positions:
        for p in positions:
            pnl = (p["current_price"] - p["avg_cost"]) / p["avg_cost"] * 100
            lines.append(f"    {p['name']} {p['quantity']}张 {pnl:+.1f}%")
    else:
        lines.append("  持仓: 空仓")

    lines.append("\n" + "═" * 50)

    return "\n".join(lines)
