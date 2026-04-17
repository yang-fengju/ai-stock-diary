"""盘中监控 — 实时行情检查与买卖建议"""

import sys
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from config import STRATEGY, get_day_number


def check_market_now(market_data: dict, portfolio: dict,
                     stock_data: dict = None) -> str:
    """盘中检查，生成实时建议

    Args:
        market_data: 实时市场数据（不使用缓存）
        portfolio: 当前持仓
        stock_data: 标的数据

    Returns:
        格式化的终端输出
    """
    now = datetime.now()
    time_str = now.strftime("%H:%M:%S")
    day = get_day_number()

    real = portfolio.get("real", {})
    positions = real.get("positions", [])

    lines = []
    lines.append("═" * 50)
    lines.append(f"  AI操盘手 · 盘中监控 · {time_str}")
    lines.append(f"  Day {day}")
    lines.append("═" * 50)

    # 大盘实时
    lines.append("\n【大盘实时】")
    index_realtime = market_data.get("index_realtime", {})
    for code, info in list(index_realtime.items())[:3]:
        change = info.get("change_pct", 0)
        arrow = "▲" if change > 0 else "▼" if change < 0 else "─"
        lines.append(f"  {info['name']} {info['close']:.2f} {arrow}{change:+.2f}%")

    # 持仓监控
    lines.append("\n【持仓监控】")
    signals = []
    if positions:
        for p in positions:
            pnl_pct = (p["current_price"] - p["avg_cost"]) / p["avg_cost"] * 100 if p["avg_cost"] else 0
            status = "正常"
            if pnl_pct <= STRATEGY["stop_loss"] * 100:
                status = "⚠️ 触及止损线"
                signals.append({
                    "type": "sell",
                    "icon": "🔴",
                    "text": f"建议止损 {p['name']}，亏损{pnl_pct:.1f}%",
                })
            elif pnl_pct >= STRATEGY["take_profit"] * 100:
                status = "🎉 达到止盈线"
                signals.append({
                    "type": "sell",
                    "icon": "🟡",
                    "text": f"建议止盈 {p['name']}，盈利{pnl_pct:.1f}%",
                })
            lines.append(f"  {p['name']} 现价{p['current_price']:.2f} {pnl_pct:+.1f}% {status}")
    else:
        lines.append("  空仓")

    # 信号汇总
    lines.append("\n【信号】")
    if signals:
        for s in signals:
            lines.append(f"  {s['icon']} {s['text']}")
    else:
        lines.append("  ✅ 暂无操作信号，继续持有/观望")

    lines.append("\n" + "═" * 50)
    return "\n".join(lines)
