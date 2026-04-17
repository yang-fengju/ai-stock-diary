#!/usr/bin/env python3
"""手动记录交易的CLI工具"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.portfolio.manager import (
    execute_buy, execute_sell, get_positions, get_account_summary, get_trade_history
)


def print_summary(account_id: int):
    """打印账户概览"""
    summary = get_account_summary(account_id)
    if not summary:
        print("账户不存在")
        return

    print(f"\n{'=' * 50}")
    print(f"  {summary['name']} ({summary['type']})")
    print(f"{'=' * 50}")
    print(f"  初始本金: {summary['initial_capital']:.2f}")
    print(f"  当前现金: {summary['cash']:.2f}")
    print(f"  持仓市值: {summary['positions_value']:.2f}")
    print(f"  总资产:   {summary['total_assets']:.2f}")
    print(f"  累计收益: {summary['total_return']:+.2f} ({summary['total_return_pct']:+.2f}%)")

    if summary["positions"]:
        print(f"\n  {'持仓明细':^46}")
        print(f"  {'-' * 46}")
        for p in summary["positions"]:
            profit = (p["current_price"] - p["avg_cost"]) * p["quantity"]
            profit_pct = (p["current_price"] - p["avg_cost"]) / p["avg_cost"] * 100
            unit = "张" if p["category"] == "bond" else "份"
            print(f"  {p['name']:10s} {p['quantity']:.0f}{unit} "
                  f"成本:{p['avg_cost']:.3f} 现价:{p['current_price']:.3f} "
                  f"盈亏:{profit:+.2f}({profit_pct:+.1f}%)")
    print()


def main():
    if len(sys.argv) < 2:
        print("AI炒股日记 - 交易记录工具")
        print()
        print("用法:")
        print("  python3 record_trade.py summary <账户ID>")
        print("  python3 record_trade.py buy <账户ID> <代码> <名称> <类型> <数量> <价格> [原因]")
        print("  python3 record_trade.py sell <账户ID> <代码> <数量> <价格> [原因]")
        print("  python3 record_trade.py positions <账户ID>")
        print("  python3 record_trade.py history <账户ID>")
        print()
        print("类型: bond(可转债) / etf / stock(股票)")
        print("账户ID: 1=实盘, 2=模拟盘")
        return

    cmd = sys.argv[1]

    if cmd == "summary":
        account_id = int(sys.argv[2]) if len(sys.argv) > 2 else 1
        print_summary(account_id)

    elif cmd == "buy":
        if len(sys.argv) < 8:
            print("参数不足: buy <账户ID> <代码> <名称> <类型> <数量> <价格> [原因]")
            return
        account_id = int(sys.argv[2])
        code = sys.argv[3]
        name = sys.argv[4]
        category = sys.argv[5]
        quantity = float(sys.argv[6])
        price = float(sys.argv[7])
        reason = sys.argv[8] if len(sys.argv) > 8 else ""

        result = execute_buy(account_id, code, name, category, quantity, price, reason)
        print(result["message"])
        if result["success"]:
            print(f"  手续费: {result['commission']:.2f}, 总花费: {result['total_cost']:.2f}")
            print_summary(account_id)

    elif cmd == "sell":
        if len(sys.argv) < 6:
            print("参数不足: sell <账户ID> <代码> <数量> <价格> [原因]")
            return
        account_id = int(sys.argv[2])
        code = sys.argv[3]
        quantity = float(sys.argv[4])
        price = float(sys.argv[5])
        reason = sys.argv[6] if len(sys.argv) > 6 else ""

        result = execute_sell(account_id, code, quantity, price, reason)
        print(result["message"])
        if result["success"]:
            print_summary(account_id)

    elif cmd == "positions":
        account_id = int(sys.argv[2]) if len(sys.argv) > 2 else 1
        positions = get_positions(account_id)
        if positions:
            for p in positions:
                print(f"  {p['code']} {p['name']} {p['quantity']}份 "
                      f"成本:{p['avg_cost']:.3f} 现价:{p['current_price']:.3f}")
        else:
            print("  暂无持仓")

    elif cmd == "history":
        account_id = int(sys.argv[2]) if len(sys.argv) > 2 else 1
        trades = get_trade_history(account_id)
        if trades:
            for t in trades:
                action = "买入" if t["action"] == "buy" else "卖出"
                print(f"  [{t['trade_date']}] {action} {t['name']} "
                      f"{t['quantity']}份 @ {t['price']:.3f} 手续费:{t['commission']:.2f}")
        else:
            print("  暂无交易记录")

    else:
        print(f"未知命令: {cmd}")


if __name__ == "__main__":
    main()
