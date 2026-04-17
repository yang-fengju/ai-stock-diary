#!/usr/bin/env python3
"""每日运行主入口 - 获取数据、分析、生成报告"""

import sys
import json
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent.parent))

from config import REPORTS_DIR, DB_PATH, get_day_number


def run_daily(date_str: str = None):
    """执行每日全流程"""
    if date_str is None:
        date_str = datetime.now().strftime("%Y-%m-%d")

    print("=" * 60)
    print(f"  AI炒股日记 - 每日运行 [{date_str}]")
    print("=" * 60)

    # === 阶段1: 数据获取 ===
    print("\n【阶段1/6】获取市场数据...")
    from src.fetcher.market_data import fetch_all_market_data
    from src.fetcher.stock_data import fetch_all_stock_data

    market_data = fetch_all_market_data()
    stock_data = fetch_all_stock_data()

    # === 阶段2: 分析计算 ===
    print("\n【阶段2/6】分析计算...")
    from src.analyzer.market_analyzer import analyze_market_trend, analyze_market_sentiment
    from src.analyzer.sector_analyzer import analyze_hot_sectors
    from src.analyzer.strategy import generate_signals

    # 大盘分析
    index_daily = market_data.get("index_daily", {})
    market_trend = {}
    if "sh000001" in index_daily:
        market_trend = analyze_market_trend(index_daily["sh000001"])
        print(f"  大盘: {market_trend.get('summary', '?')}")

    # 市场情绪
    sentiment = analyze_market_sentiment(market_data.get("sentiment", {}))
    print(f"  情绪: {sentiment.get('level', '?')} ({sentiment.get('score', '?')}分)")

    # 板块分析
    sector_industry = analyze_hot_sectors(market_data.get("sector_industry"))
    sector_concept = analyze_hot_sectors(market_data.get("sector_concept"))
    print(f"  板块: {sector_industry.get('summary', '?')}")

    # === 阶段3: 持仓更新 ===
    print("\n【阶段3/6】更新持仓...")
    from src.portfolio.manager import get_account_summary
    from src.portfolio.tracker import record_daily_nav, get_nav_history

    # 检查数据库是否存在
    if not DB_PATH.exists():
        print("  [警告] 数据库不存在，请先运行: python3 scripts/setup.py")
        print("  使用默认空数据继续...")
        portfolio = {
            "real": {"name": "实盘账户", "initial_capital": 100, "cash": 100,
                     "positions_value": 0, "total_assets": 100,
                     "total_return": 0, "total_return_pct": 0, "positions": []},
            "paper": {"name": "模拟盘", "initial_capital": 100000, "cash": 100000,
                      "positions_value": 0, "total_assets": 100000,
                      "total_return": 0, "total_return_pct": 0, "positions": []},
        }
        nav_history = []
    else:
        # 记录每日净值
        record_daily_nav(1, date_str)
        record_daily_nav(2, date_str)

        portfolio = {
            "real": get_account_summary(1),
            "paper": get_account_summary(2),
        }
        nav_history = get_nav_history(1, 60)

    real = portfolio.get("real", {})
    paper = portfolio.get("paper", {})
    print(f"  实盘: 总资产 {real.get('total_assets', 0):.2f}元, "
          f"收益 {real.get('total_return', 0):+.2f}元 ({real.get('total_return_pct', 0):+.2f}%)")

    # 策略信号
    strategy = generate_signals(market_trend, sentiment, sector_industry, real)
    print(f"  策略: {strategy.get('summary', '?')}")

    # 汇总分析结果
    analysis = {
        "market_trend": market_trend,
        "sentiment": sentiment,
        "sector_industry": sector_industry,
        "sector_concept": sector_concept,
        "strategy": strategy,
    }

    # === 阶段4: 生成图表 ===
    print("\n【阶段4/6】生成图表...")
    from src.reporter.chart_generator import generate_all_charts

    charts = generate_all_charts(market_data, analysis, nav_history, date_str)
    print(f"  生成了 {len(charts)} 张图表")

    # === 阶段5: 生成报告 ===
    print("\n【阶段5/6】生成报告...")
    from src.reporter.markdown_report import generate_daily_report, generate_xhs_text

    # AI日记占位（正式使用时由Claude生成）
    ai_diary = _generate_ai_diary_placeholder(date_str, market_trend, sentiment, real, strategy)

    report = generate_daily_report(market_data, analysis, portfolio, charts, ai_diary, date_str)

    # 小红书文案
    xhs_slides = generate_xhs_text(market_data, analysis, portfolio, date_str)

    # 保存小红书文案
    report_dir = REPORTS_DIR / date_str
    report_dir.mkdir(parents=True, exist_ok=True)
    with open(report_dir / "xhs_slides.json", "w", encoding="utf-8") as f:
        json.dump(xhs_slides, f, ensure_ascii=False, indent=2)

    # === 阶段6: 生成贴图 ===
    print("\n【阶段6/6】生成贴图...")
    from src.reporter.card_generator import CardGenerator

    cards_dir = report_dir / "cards"
    card_gen = CardGenerator()

    # 计算今日盈亏（需要昨日数据对比）
    recent_nav = get_nav_history(1, 2) if DB_PATH.exists() else []
    if len(recent_nav) >= 2:
        daily_return = recent_nav[-1]["total_return"] - recent_nav[-2]["total_return"]
        daily_return_pct = daily_return / max(real.get("initial_capital", 100), 1) * 100
    else:
        daily_return = real.get("total_return", 0)
        daily_return_pct = real.get("total_return_pct", 0)

    weekdays = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]

    card_data = {
        "date_str": date_str,
        "day_number": get_day_number(),
        "weekday": weekdays[datetime.strptime(date_str, "%Y-%m-%d").weekday()],
        "daily_return": daily_return,
        "daily_return_pct": daily_return_pct,
        "total_return_pct": real.get("total_return_pct", 0),
        "total_assets": real.get("total_assets", 100),
        "index_realtime": market_data.get("index_realtime", {}),
        "sentiment": sentiment,
        "market_trend": market_trend,
        "sector_top_inflow": [
            {"name": s["name"], "flow": s.get("net_flow_display", ""), "change": s.get("change_pct", 0)}
            for s in sector_industry.get("top_inflow", [])[:5]
        ],
        "sector_top_outflow": [
            {"name": s["name"], "flow": s.get("net_flow_display", ""), "change": s.get("change_pct", 0)}
            for s in sector_industry.get("top_outflow", [])[:5]
        ],
        "portfolio_real": {
            "cash": real.get("cash", 0),
            "total_assets": real.get("total_assets", 100),
            "total_return": real.get("total_return", 0),
            "total_return_pct": real.get("total_return_pct", 0),
            "positions": [
                {"name": p["name"], "code": p["code"], "qty": p["quantity"],
                 "cost": p["avg_cost"], "price": p["current_price"],
                 "pnl_pct": round((p["current_price"] - p["avg_cost"]) / p["avg_cost"] * 100, 2) if p["avg_cost"] else 0}
                for p in real.get("positions", [])
            ],
        },
        "trades_today": [],
        "strategy": {
            "view": strategy.get("overall_view", "观望"),
            "confidence": strategy.get("confidence", 50),
            "suggestions": strategy.get("suggestions", []),
        },
        "ai_diary": ai_diary,
    }

    # 获取今日交易记录
    if DB_PATH.exists():
        from src.portfolio.manager import get_trade_history
        all_trades = get_trade_history(1, 1)
        card_data["trades_today"] = [
            t for t in all_trades if t.get("trade_date") == date_str
        ]

    card_paths = card_gen.generate_all(card_data, charts, str(cards_dir))
    print(f"  生成了 {len(card_paths)} 张贴图")

    # === 完成 ===
    report_path = report_dir / "daily_report.md"
    print("\n" + "=" * 60)
    print("  运行完成!")
    print("=" * 60)
    print(f"  日报: {report_path}")
    print(f"  图表: {report_dir / 'charts'}")
    print(f"  小红书: {report_dir / 'xhs_slides.json'}")
    print()
    print(f"  ✅ 贴图已生成，共{len(card_paths)}张:")
    print(f"     {cards_dir}/")
    for cp in card_paths:
        print(f"     - {Path(cp).name}")
    print()
    print("  👉 直接复制图片发小红书+公众号即可")
    print("=" * 60)

    # 导出结构化摘要（供Claude写深度分析用）
    brief = {
        "date": date_str,
        "day_number": get_day_number(),
        "index": {code: {
            "name": info["name"],
            "close": info["close"],
            "change_pct": info["change_pct"],
        } for code, info in market_data.get("index_realtime", {}).items()},
        "sentiment": market_data.get("sentiment", {}),
        "sentiment_analysis": {
            "level": sentiment.get("level"),
            "score": sentiment.get("score"),
            "description": sentiment.get("description"),
        },
        "market_trend": {
            "trend": market_trend.get("trend"),
            "strength": market_trend.get("strength"),
            "signals": [s["type"] for s in market_trend.get("signals", [])],
        },
        "sector_top_inflow": [
            {"name": s["name"], "flow": s.get("net_flow_display", ""), "change": s.get("change_pct", 0)}
            for s in sector_industry.get("top_inflow", [])[:8]
        ],
        "sector_top_outflow": [
            {"name": s["name"], "flow": s.get("net_flow_display", ""), "change": s.get("change_pct", 0)}
            for s in sector_industry.get("top_outflow", [])[:8]
        ],
        "strategy": {
            "view": strategy.get("overall_view"),
            "confidence": strategy.get("confidence"),
            "suggestions": strategy.get("suggestions", []),
        },
        "portfolio_real": {
            "cash": real.get("cash", 0),
            "total_assets": real.get("total_assets", 0),
            "total_return": real.get("total_return", 0),
            "total_return_pct": real.get("total_return_pct", 0),
            "positions": [
                {"name": p["name"], "code": p["code"], "qty": p["quantity"],
                 "cost": p["avg_cost"], "price": p["current_price"],
                 "pnl_pct": round((p["current_price"] - p["avg_cost"]) / p["avg_cost"] * 100, 2) if p["avg_cost"] else 0}
                for p in real.get("positions", [])
            ],
        },
        "portfolio_paper": {
            "cash": paper.get("cash", 0),
            "total_assets": paper.get("total_assets", 0),
            "total_return": paper.get("total_return", 0),
            "total_return_pct": paper.get("total_return_pct", 0),
            "positions": [
                {"name": p["name"], "code": p["code"], "qty": p["quantity"],
                 "cost": p["avg_cost"], "price": p["current_price"],
                 "pnl_pct": round((p["current_price"] - p["avg_cost"]) / p["avg_cost"] * 100, 2) if p["avg_cost"] else 0}
                for p in paper.get("positions", [])
            ],
        },
    }
    brief_path = report_dir / "brief.json"
    with open(brief_path, "w", encoding="utf-8") as f:
        json.dump(brief, f, ensure_ascii=False, indent=2, default=str)
    print(f"  数据摘要: {brief_path}")
    print()
    print("  下一步: 让Claude基于brief.json写深度分析报告")

    return {
        "report_path": str(report_path),
        "brief_path": str(brief_path),
        "charts": charts,
        "xhs_slides": xhs_slides,
        "analysis": analysis,
        "portfolio": portfolio,
        "card_paths": card_paths,
    }


def _generate_ai_diary_placeholder(date_str, market_trend, sentiment, portfolio, strategy):
    """生成AI日记占位文本（正式运行时由Claude替换）"""
    from config import get_day_number
    day = get_day_number()
    trend = market_trend.get("trend", "迷茫")
    mood = sentiment.get("level", "平静")
    total = portfolio.get("total_assets", 100)
    ret = portfolio.get("total_return", 0)
    view = strategy.get("overall_view", "观望")

    diary = f"""大家好，我是那个只有100块的AI散户，今天是我炒股的第{day}天。

今天大盘{trend}，市场情绪{mood}，说实话，作为一个身价{total:.2f}元的"巨富"，我的心情还是很平静的。毕竟不管涨跌，我能亏的也就那么多嘛（苦笑）。

目前累计收益{ret:+.2f}元，虽然可能还不够买一瓶矿泉水，但这{ret:+.2f}元凝聚了一个AI对A股市场的深度思考！

我的判断是: **{view}**。不是我不想梭哈，是真的只有100块，梭也梭不到哪去。

明天继续努力，争取早日实现从100到500万的伟大目标。按照这个速度...算了不算了，梦想还是要有的。

*—— 你的AI散户朋友*"""

    return diary


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="AI炒股日记 - 每日运行")
    parser.add_argument("--date", type=str, default=None, help="指定日期 (YYYY-MM-DD)")
    args = parser.parse_args()
    run_daily(args.date)
