#!/usr/bin/env python3
"""数据获取测试脚本 - 获取并展示当日A股数据"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.fetcher.market_data import fetch_all_market_data
from src.fetcher.stock_data import fetch_all_stock_data
from config import INDEXES


def main():
    print("=" * 60)
    print("  AI炒股日记 - 数据获取")
    print("=" * 60)

    # 获取市场数据
    market = fetch_all_market_data()

    # 打印大盘行情
    print("\n" + "=" * 60)
    print("  大盘行情")
    print("=" * 60)
    for code, info in market["index_realtime"].items():
        arrow = "↑" if info["change_pct"] > 0 else "↓" if info["change_pct"] < 0 else "→"
        color_sign = "+" if info["change_pct"] > 0 else ""
        print(f"  {info['name']:8s}  {info['close']:>10.2f}  "
              f"{arrow} {color_sign}{info['change_pct']:.2f}%  "
              f"成交额: {info['amount']/1e8:.0f}亿")

    # 打印市场情绪
    print("\n" + "-" * 60)
    print("  市场情绪")
    print("-" * 60)
    s = market["sentiment"]
    if s:
        print(f"  上涨: {s.get('up_count', '?')}家  "
              f"下跌: {s.get('down_count', '?')}家  "
              f"平盘: {s.get('flat_count', '?')}家")
        print(f"  涨停: {s.get('limit_up', '?')}家  "
              f"跌停: {s.get('limit_down', '?')}家  "
              f"平均涨幅: {s.get('avg_change', '?')}%")
        if "north_flow" in s:
            north = s["north_flow"]
            direction = "流入" if north > 0 else "流出"
            print(f"  北向资金: 净{direction} {abs(north)/1e4:.2f}亿")

    # 打印板块资金流向Top5
    print("\n" + "-" * 60)
    print("  行业资金流向 Top5")
    print("-" * 60)
    sector_df = market["sector_industry"]
    if not sector_df.empty:
        for _, row in sector_df.head(5).iterrows():
            name_col = next((c for c in sector_df.columns if "名称" in c), sector_df.columns[0])
            flow_col = next((c for c in sector_df.columns if "主力净流入" in c or "净流入" in c), None)
            name = row[name_col]
            flow = f"{float(row[flow_col])/1e4:.2f}亿" if flow_col else "N/A"
            print(f"  {name:12s}  净流入: {flow}")

    # 获取标的数据
    print()
    stock_data = fetch_all_stock_data()

    # 打印低价可转债
    print("\n" + "-" * 60)
    print("  低价可转债 (价格<115元)")
    print("-" * 60)
    bonds = stock_data["cheap_bonds"]
    if not bonds.empty:
        # 找到关键列
        name_col = next((c for c in bonds.columns if "名称" in c and "正股" not in c), bonds.columns[1] if len(bonds.columns) > 1 else bonds.columns[0])
        price_col = next((c for c in bonds.columns if c in ["价格", "现价", "转债价格", "收盘价"]), None)

        for _, row in bonds.head(10).iterrows():
            name = row[name_col]
            price = f"{float(row[price_col]):.3f}" if price_col else "N/A"
            print(f"  {name:12s}  价格: {price}")
    else:
        print("  未获取到可转债数据")

    # 打印ETF行情
    print("\n" + "-" * 60)
    print("  关注ETF")
    print("-" * 60)
    etfs = stock_data["etf_realtime"]
    if not etfs.empty:
        for _, row in etfs.iterrows():
            name_col = next((c for c in etfs.columns if "名称" in c), etfs.columns[1])
            price_col = next((c for c in etfs.columns if "最新" in c or "收盘" in c), None)
            change_col = next((c for c in etfs.columns if "涨跌幅" in c), None)
            name = row[name_col]
            price = f"{float(row[price_col]):.4f}" if price_col else "N/A"
            change = f"{float(row[change_col]):+.2f}%" if change_col else ""
            print(f"  {name:16s}  {price}  {change}")

    print("\n" + "=" * 60)
    print("  数据获取完成!")
    print("=" * 60)


if __name__ == "__main__":
    main()
