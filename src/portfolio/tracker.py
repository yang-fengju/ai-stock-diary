"""收益跟踪 - 净值计算、业绩统计"""

from datetime import datetime
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from src.portfolio.models import get_connection


def record_daily_nav(account_id: int, date: str = None):
    """记录每日净值

    Args:
        account_id: 账户ID
        date: 日期字符串，默认今天
    """
    if date is None:
        date = datetime.now().strftime("%Y-%m-%d")

    conn = get_connection()

    account = conn.execute(
        "SELECT * FROM accounts WHERE id = ?", (account_id,)
    ).fetchone()
    if not account:
        conn.close()
        return

    positions = conn.execute(
        "SELECT * FROM positions WHERE account_id = ? AND quantity > 0",
        (account_id,)
    ).fetchall()

    cash = account["cash"]
    positions_value = sum(p["quantity"] * p["current_price"] for p in positions)
    total_assets = cash + positions_value

    # 计算日收益率
    prev_nav = conn.execute(
        "SELECT total_assets FROM daily_nav WHERE account_id = ? AND date < ? ORDER BY date DESC LIMIT 1",
        (account_id, date)
    ).fetchone()
    daily_return = 0
    if prev_nav and prev_nav["total_assets"] > 0:
        daily_return = (total_assets - prev_nav["total_assets"]) / prev_nav["total_assets"] * 100

    total_return = (total_assets - account["initial_capital"]) / account["initial_capital"] * 100

    # 插入或更新
    conn.execute("""
        INSERT INTO daily_nav (account_id, date, total_assets, cash, positions_value, daily_return, total_return)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(account_id, date) DO UPDATE SET
            total_assets = excluded.total_assets,
            cash = excluded.cash,
            positions_value = excluded.positions_value,
            daily_return = excluded.daily_return,
            total_return = excluded.total_return
    """, (account_id, date, round(total_assets, 2), round(cash, 2),
          round(positions_value, 2), round(daily_return, 4), round(total_return, 4)))

    conn.commit()
    conn.close()


def get_nav_history(account_id: int, days: int = 30) -> list:
    """获取净值历史"""
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM daily_nav WHERE account_id = ? ORDER BY date DESC LIMIT ?",
        (account_id, days)
    ).fetchall()
    conn.close()
    return [dict(r) for r in reversed(rows)]


def get_performance_stats(account_id: int) -> dict:
    """计算业绩统计指标

    Returns:
        dict: {total_return, max_drawdown, win_days, lose_days, avg_daily_return, ...}
    """
    conn = get_connection()

    account = conn.execute(
        "SELECT * FROM accounts WHERE id = ?", (account_id,)
    ).fetchone()

    navs = conn.execute(
        "SELECT * FROM daily_nav WHERE account_id = ? ORDER BY date",
        (account_id,)
    ).fetchall()
    conn.close()

    if not navs or not account:
        return {}

    daily_returns = [n["daily_return"] for n in navs]
    total_assets_list = [n["total_assets"] for n in navs]

    # 最大回撤
    max_drawdown = 0
    peak = total_assets_list[0]
    for val in total_assets_list:
        if val > peak:
            peak = val
        drawdown = (peak - val) / peak * 100
        if drawdown > max_drawdown:
            max_drawdown = drawdown

    # 胜率
    win_days = sum(1 for r in daily_returns if r > 0)
    lose_days = sum(1 for r in daily_returns if r < 0)

    # 交易统计
    trades = conn if False else []  # 占位，需要重新查询
    conn2 = get_connection()
    trade_rows = conn2.execute(
        "SELECT * FROM trades WHERE account_id = ?", (account_id,)
    ).fetchall()
    conn2.close()

    total_commission = sum(t["commission"] for t in trade_rows)

    current_total = total_assets_list[-1] if total_assets_list else account["initial_capital"]
    total_return_pct = (current_total - account["initial_capital"]) / account["initial_capital"] * 100

    return {
        "total_return_pct": round(total_return_pct, 2),
        "total_return_amount": round(current_total - account["initial_capital"], 2),
        "max_drawdown": round(max_drawdown, 2),
        "win_days": win_days,
        "lose_days": lose_days,
        "total_days": len(navs),
        "win_rate": round(win_days / max(win_days + lose_days, 1) * 100, 1),
        "avg_daily_return": round(sum(daily_returns) / max(len(daily_returns), 1), 4),
        "total_commission": round(total_commission, 2),
        "total_trades": len(trade_rows),
    }
