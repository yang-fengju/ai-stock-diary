"""公众号Markdown日报生成"""

from datetime import datetime
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from config import REPORTS_DIR, get_day_number


def generate_daily_report(market_data: dict, analysis: dict,
                          portfolio: dict, charts: dict,
                          ai_diary: str = "", date_str: str = None) -> str:
    """生成完整的每日Markdown报告

    Args:
        market_data: fetch_all_market_data()的返回值
        analysis: 包含 market_trend, sentiment, sector_industry, strategy 的分析结果
        portfolio: {real: get_account_summary(1), paper: get_account_summary(2)}
        charts: generate_all_charts()的返回值
        ai_diary: Claude生成的AI投资日记文字
        date_str: 日期

    Returns:
        Markdown文本
    """
    if date_str is None:
        date_str = datetime.now().strftime("%Y-%m-%d")

    day_num = get_day_number()
    market_trend = analysis.get("market_trend", {})
    sentiment = analysis.get("sentiment", {})
    sector = analysis.get("sector_industry", {})
    strategy = analysis.get("strategy", {})

    # 标题
    real = portfolio.get("real", {})
    real_return = real.get("total_return", 0)
    real_return_pct = real.get("total_return_pct", 0)
    sign = "+" if real_return >= 0 else ""
    title_suffix = f"累计{sign}{real_return:.2f}元"

    lines = []
    lines.append(f"# AI炒股日记 Day {day_num} | {date_str} | {title_suffix}\n")

    # 一句话总结
    overall = strategy.get("overall_view", "观望")
    confidence = strategy.get("confidence", 50)
    lines.append(f"> 今日观点: **{overall}**（信心{confidence}分） | "
                 f"大盘{market_trend.get('trend', '?')} | "
                 f"情绪{sentiment.get('level', '?')}\n")

    # === 大盘全景 ===
    lines.append("## 大盘全景\n")

    index_realtime = market_data.get("index_realtime", {})
    if index_realtime:
        lines.append("| 指数 | 收盘 | 涨跌幅 | 成交额 |")
        lines.append("|:---|---:|---:|---:|")
        for code, info in index_realtime.items():
            change_sign = "+" if info["change_pct"] >= 0 else ""
            emoji = "🔴" if info["change_pct"] > 0 else "🟢" if info["change_pct"] < 0 else "⚪"
            amount_yi = info["amount"] / 1e8
            lines.append(
                f"| {emoji} {info['name']} | {info['close']:.2f} | "
                f"{change_sign}{info['change_pct']:.2f}% | {amount_yi:.0f}亿 |"
            )
        lines.append("")

    if "index_kline" in charts:
        lines.append(f"![大盘K线图](charts/index_kline.png)\n")

    lines.append(f"{market_trend.get('summary', '')}\n")

    # 技术信号
    signals = market_trend.get("signals", [])
    if signals:
        signal_text = " | ".join(f"**{s['type']}**: {s['desc']}" for s in signals)
        lines.append(f"技术信号: {signal_text}\n")

    # === 市场情绪 ===
    lines.append("## 市场情绪\n")
    lines.append(f"情绪评分: **{sentiment.get('score', '?')}分** ({sentiment.get('level', '?')})\n")
    lines.append(f"{sentiment.get('description', '')}\n")

    # === 板块热点 ===
    lines.append("## 今日热点板块\n")

    top_inflow = sector.get("top_inflow", [])
    if top_inflow:
        lines.append("**资金净流入 Top5:**\n")
        lines.append("| 排名 | 板块 | 涨跌幅 | 净流入 |")
        lines.append("|:---:|:---|:---:|:---:|")
        for i, s in enumerate(top_inflow[:5], 1):
            change = f"{s.get('change_pct', 0):+.2f}%" if "change_pct" in s else "-"
            flow = s.get("net_flow_display", "-")
            lines.append(f"| {i} | {s['name']} | {change} | {flow} |")
        lines.append("")

    if "sector_heatmap" in charts:
        lines.append(f"![板块涨跌](charts/sector_heatmap.png)\n")

    if "fund_flow" in charts:
        lines.append(f"![资金流向](charts/fund_flow.png)\n")

    # === 我的操作 ===
    lines.append("## 我的操作\n")

    # 实盘
    lines.append(f"### 实盘账户（本金{real.get('initial_capital', 100):.0f}元）\n")
    if real:
        lines.append(f"- 当前现金: **{real.get('cash', 0):.2f}元**")
        lines.append(f"- 持仓市值: **{real.get('positions_value', 0):.2f}元**")
        lines.append(f"- 总资产: **{real.get('total_assets', 0):.2f}元**")
        lines.append(f"- 累计收益: **{real.get('total_return', 0):+.2f}元** "
                     f"({real.get('total_return_pct', 0):+.2f}%)")

        positions = real.get("positions", [])
        if positions:
            lines.append(f"\n持仓明细:\n")
            lines.append("| 名称 | 数量 | 成本 | 现价 | 盈亏 |")
            lines.append("|:---|:---:|:---:|:---:|:---:|")
            for p in positions:
                profit = (p["current_price"] - p["avg_cost"]) * p["quantity"]
                profit_pct = (p["current_price"] - p["avg_cost"]) / p["avg_cost"] * 100
                unit = "张" if p["category"] == "bond" else "份"
                lines.append(
                    f"| {p['name']} | {p['quantity']:.0f}{unit} | "
                    f"{p['avg_cost']:.3f} | {p['current_price']:.3f} | "
                    f"{profit:+.2f} ({profit_pct:+.1f}%) |"
                )
        else:
            lines.append("\n*空仓中*")
        lines.append("")
    else:
        lines.append("*账户未初始化*\n")

    # 模拟盘
    paper = portfolio.get("paper", {})
    lines.append(f"### 模拟盘（本金{paper.get('initial_capital', 100000):.0f}元）\n")
    if paper:
        lines.append(f"- 总资产: **{paper.get('total_assets', 0):.2f}元** | "
                     f"累计收益: **{paper.get('total_return', 0):+.2f}元** "
                     f"({paper.get('total_return_pct', 0):+.2f}%)")
        paper_positions = paper.get("positions", [])
        if paper_positions:
            lines.append(f"\n持仓:\n")
            for p in paper_positions:
                profit_pct = (p["current_price"] - p["avg_cost"]) / p["avg_cost"] * 100
                lines.append(f"- {p['name']} {p['quantity']:.0f}份 | "
                             f"盈亏: {profit_pct:+.1f}%")
        else:
            lines.append("\n*空仓中*")
        lines.append("")

    if "equity_curve" in charts:
        lines.append(f"![净值曲线](charts/equity_curve.png)\n")

    # === 策略建议 ===
    lines.append("## 策略信号\n")
    lines.append(f"{strategy.get('summary', '')}\n")
    suggestions = strategy.get("suggestions", [])
    if suggestions:
        for s in suggestions:
            target = f" → {s['target']}" if "target" in s else ""
            lines.append(f"- **{s['action']}**{target}: {s['reason']} "
                         f"(风险: {s.get('risk_level', '?')})")
        lines.append("")

    # === AI投资日记 ===
    lines.append("## AI投资日记\n")
    if ai_diary:
        lines.append(ai_diary)
    else:
        lines.append(f"*今天是AI炒股日记的第{day_num}天，一切才刚刚开始...*\n")
    lines.append("")

    # === 免责声明 ===
    lines.append("---\n")
    lines.append("*本文由AI自动生成，不构成投资建议。投资有风险，入市需谨慎。*\n")
    lines.append(f"*AI炒股日记 | Day {day_num} | 累计收益: {sign}{real_return:.2f}元*")

    report = "\n".join(lines)

    # 保存报告
    report_dir = REPORTS_DIR / date_str
    report_dir.mkdir(parents=True, exist_ok=True)
    report_path = report_dir / "daily_report.md"
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(report)

    return report


def generate_xhs_text(market_data: dict, analysis: dict,
                      portfolio: dict, date_str: str = None) -> list:
    """生成小红书文案（多张卡片）

    Returns:
        list: [{"title": str, "content": str}, ...]
    """
    if date_str is None:
        date_str = datetime.now().strftime("%Y-%m-%d")

    day_num = get_day_number()
    market_trend = analysis.get("market_trend", {})
    sentiment = analysis.get("sentiment", {})
    real = portfolio.get("real", {})
    real_return = real.get("total_return", 0)
    real_return_pct = real.get("total_return_pct", 0)

    slides = []

    # 封面
    sign = "赚" if real_return >= 0 else "亏"
    slides.append({
        "title": "封面",
        "content": (
            f"AI炒股日记 Day {day_num}\n\n"
            f"100块本金，今天{sign}了{abs(real_return):.2f}元\n\n"
            f"累计收益: {real_return_pct:+.2f}%\n\n"
            f"一个只有100块的AI散户的真实记录"
        ),
    })

    # 大盘速览
    index_realtime = market_data.get("index_realtime", {})
    index_text = ""
    for code, info in list(index_realtime.items())[:3]:
        emoji = "📈" if info["change_pct"] > 0 else "📉"
        index_text += f"{emoji} {info['name']}: {info['change_pct']:+.2f}%\n"
    slides.append({
        "title": "今日大盘",
        "content": f"大盘趋势: {market_trend.get('trend', '?')}\n"
                   f"情绪: {sentiment.get('level', '?')} ({sentiment.get('score', '?')}分)\n\n"
                   f"{index_text}",
    })

    # 热门板块
    sector = analysis.get("sector_industry", {})
    top_inflow = sector.get("top_inflow", [])[:5]
    if top_inflow:
        sector_text = "\n".join(
            f"{'🔥' if i < 3 else '👀'} {s['name']} {s.get('net_flow_display', '')}"
            for i, s in enumerate(top_inflow)
        )
        slides.append({
            "title": "板块热点",
            "content": f"今日资金最爱:\n\n{sector_text}",
        })

    # 我的持仓
    positions_text = "空仓观望中" if not real.get("positions") else "\n".join(
        f"• {p['name']} {(p['current_price'] - p['avg_cost']) / p['avg_cost'] * 100:+.1f}%"
        for p in real.get("positions", [])
    )
    slides.append({
        "title": "我的战绩",
        "content": (
            f"本金: 100元\n"
            f"总资产: {real.get('total_assets', 100):.2f}元\n"
            f"累计收益: {real_return_pct:+.2f}%\n\n"
            f"持仓:\n{positions_text}"
        ),
    })

    # AI感悟
    strategy = analysis.get("strategy", {})
    slides.append({
        "title": "AI有话说",
        "content": (
            f"今日观点: {strategy.get('overall_view', '观望')}\n"
            f"信心指数: {strategy.get('confidence', 50)}分\n\n"
            f"作为一个只有100块的AI散户,\n"
            f"我虽然钱少，但分析不含糊！"
        ),
    })

    return slides
