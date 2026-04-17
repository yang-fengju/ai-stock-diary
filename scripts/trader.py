#!/usr/bin/env python3
"""AI操盘手 — 统一入口

根据当前时间自动选择模式：
  < 9:25   → 盘前分析
  9:25~15:05 → 盘中监控
  >= 15:05 → 盘后复盘+贴图

也可手动指定模式：
  python3 scripts/trader.py morning
  python3 scripts/trader.py monitor
  python3 scripts/trader.py recap
"""

import sys
import argparse
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent.parent))

from config import DB_PATH


def _detect_mode() -> str:
    """根据当前时间判断运行模式"""
    now = datetime.now()
    hour, minute = now.hour, now.minute
    time_val = hour * 60 + minute  # 转为分钟数

    if time_val < 9 * 60 + 25:
        return "morning"
    elif time_val < 15 * 60 + 5:
        return "monitor"
    else:
        return "recap"


def _is_trading_day() -> bool:
    """简单判断是否为交易日（周一~周五）"""
    return datetime.now().weekday() < 5


def run_morning():
    """盘前分析"""
    from src.fetcher.market_data import fetch_all_market_data
    from src.fetcher.stock_data import fetch_all_stock_data
    from src.analyzer.market_analyzer import analyze_market_trend, analyze_market_sentiment
    from src.analyzer.sector_analyzer import analyze_hot_sectors
    from src.analyzer.strategy import generate_signals
    from src.analyzer.morning_plan import generate_morning_plan
    from src.portfolio.manager import get_account_summary

    print("☀️ 盘前分析模式\n")

    # 获取数据（会使用昨日缓存或重新获取）
    market_data = fetch_all_market_data()
    stock_data = fetch_all_stock_data()

    # 分析
    index_daily = market_data.get("index_daily", {})
    market_trend = {}
    if "sh000001" in index_daily:
        market_trend = analyze_market_trend(index_daily["sh000001"])
    sentiment = analyze_market_sentiment(market_data.get("sentiment", {}))
    sector_industry = analyze_hot_sectors(market_data.get("sector_industry"))

    # 持仓
    portfolio = {"real": {}, "paper": {}}
    if DB_PATH.exists():
        portfolio["real"] = get_account_summary(1)
        portfolio["paper"] = get_account_summary(2)

    strategy = generate_signals(market_trend, sentiment, sector_industry,
                                portfolio.get("real"))

    analysis = {
        "market_trend": market_trend,
        "sentiment": sentiment,
        "sector_industry": sector_industry,
        "strategy": strategy,
    }

    plan = generate_morning_plan(market_data, analysis, stock_data, portfolio)
    print(plan)


def run_monitor():
    """盘中监控"""
    from src.analyzer.monitor import check_market_now
    from src.portfolio.manager import get_account_summary

    print("📡 盘中监控模式\n")

    # 获取实时数据（不使用缓存）
    import akshare as ak
    import time
    from config import INDEXES, AKSHARE

    time.sleep(AKSHARE["request_interval"])
    df = ak.stock_zh_index_spot_sina()
    index_realtime = {}
    if df is not None and not df.empty:
        for code, name in INDEXES.items():
            row = df[df["代码"] == code]
            if row.empty:
                continue
            row = row.iloc[0]
            index_realtime[code] = {
                "name": name,
                "close": float(row.get("最新价", 0)),
                "change_pct": float(row.get("涨跌幅", 0)),
            }

    market_data = {"index_realtime": index_realtime}

    # 持仓
    portfolio = {"real": {}}
    if DB_PATH.exists():
        portfolio["real"] = get_account_summary(1)

    result = check_market_now(market_data, portfolio)
    print(result)


def run_recap():
    """盘后复盘+贴图"""
    from scripts.daily_run import run_daily

    print("🌙 盘后复盘模式\n")
    run_daily()


def main():
    parser = argparse.ArgumentParser(description="AI操盘手 — 统一入口")
    parser.add_argument("mode", nargs="?", default=None,
                        choices=["morning", "monitor", "recap"],
                        help="运行模式（留空自动判断）")
    parser.add_argument("--force", action="store_true",
                        help="非交易日强制运行")
    args = parser.parse_args()

    # 判断模式
    mode = args.mode or _detect_mode()

    # 交易日检查
    if not _is_trading_day() and not args.force:
        print("📅 今日休市（非交易日）")
        print("   如需强制运行: python3 scripts/trader.py --force")
        print(f"   或指定模式: python3 scripts/trader.py {mode} --force")
        return

    if mode == "morning":
        run_morning()
    elif mode == "monitor":
        run_monitor()
    elif mode == "recap":
        run_recap()


if __name__ == "__main__":
    main()
