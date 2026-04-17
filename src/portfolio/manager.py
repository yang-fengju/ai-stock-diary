"""持仓管理器 - 买入/卖出/查询"""

import sqlite3
from datetime import datetime
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from config import COMMISSION
from src.portfolio.models import get_connection


def _calc_commission(category: str, amount: float, action: str = "buy") -> float:
    """计算手续费

    Args:
        category: "bond" / "etf" / "stock"
        amount: 交易金额
        action: "buy" / "sell"
    """
    cfg = COMMISSION.get(category, COMMISSION["stock"])
    commission = amount * cfg["rate"]
    commission = max(commission, cfg["min_fee"])

    # 股票卖出加印花税
    if category == "stock" and action == "sell":
        commission += amount * cfg.get("stamp_tax", 0)

    return round(commission, 2)


def execute_buy(account_id: int, code: str, name: str, category: str,
                quantity: float, price: float, reason: str = "",
                trade_date: str = None) -> dict:
    """执行买入

    Returns:
        dict: {success, message, commission, total_cost}
    """
    if trade_date is None:
        trade_date = datetime.now().strftime("%Y-%m-%d")

    amount = quantity * price
    commission = _calc_commission(category, amount, "buy")
    total_cost = amount + commission

    conn = get_connection()
    try:
        # 检查现金是否足够
        account = conn.execute(
            "SELECT cash FROM accounts WHERE id = ?", (account_id,)
        ).fetchone()
        if not account:
            return {"success": False, "message": "账户不存在"}
        if account["cash"] < total_cost:
            return {"success": False,
                    "message": f"现金不足: 需要{total_cost:.2f}，可用{account['cash']:.2f}"}

        # 扣减现金
        conn.execute(
            "UPDATE accounts SET cash = cash - ? WHERE id = ?",
            (total_cost, account_id)
        )

        # 更新持仓（如有则加仓）
        existing = conn.execute(
            "SELECT id, quantity, avg_cost FROM positions WHERE account_id = ? AND code = ?",
            (account_id, code)
        ).fetchone()

        if existing:
            new_qty = existing["quantity"] + quantity
            new_cost = (existing["avg_cost"] * existing["quantity"] + price * quantity) / new_qty
            conn.execute(
                "UPDATE positions SET quantity = ?, avg_cost = ?, current_price = ?, updated_at = datetime('now', 'localtime') WHERE id = ?",
                (new_qty, round(new_cost, 4), price, existing["id"])
            )
        else:
            conn.execute(
                "INSERT INTO positions (account_id, code, name, category, quantity, avg_cost, current_price) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (account_id, code, name, category, quantity, price, price)
            )

        # 记录交易
        conn.execute(
            "INSERT INTO trades (account_id, code, name, category, action, quantity, price, commission, trade_date, reason) VALUES (?, ?, ?, ?, 'buy', ?, ?, ?, ?, ?)",
            (account_id, code, name, category, quantity, price, commission, trade_date, reason)
        )

        conn.commit()
        return {
            "success": True,
            "message": f"买入 {name} {quantity}{'张' if category == 'bond' else '份'} @ {price}",
            "commission": commission,
            "total_cost": total_cost,
        }
    except Exception as e:
        conn.rollback()
        return {"success": False, "message": f"买入失败: {e}"}
    finally:
        conn.close()


def execute_sell(account_id: int, code: str, quantity: float, price: float,
                 reason: str = "", trade_date: str = None) -> dict:
    """执行卖出

    Returns:
        dict: {success, message, commission, proceeds}
    """
    if trade_date is None:
        trade_date = datetime.now().strftime("%Y-%m-%d")

    conn = get_connection()
    try:
        pos = conn.execute(
            "SELECT * FROM positions WHERE account_id = ? AND code = ?",
            (account_id, code)
        ).fetchone()
        if not pos:
            return {"success": False, "message": f"未持有 {code}"}
        if pos["quantity"] < quantity:
            return {"success": False,
                    "message": f"持仓不足: 持有{pos['quantity']}，卖出{quantity}"}

        amount = quantity * price
        commission = _calc_commission(pos["category"], amount, "sell")
        proceeds = amount - commission

        # 增加现金
        conn.execute(
            "UPDATE accounts SET cash = cash + ? WHERE id = ?",
            (proceeds, account_id)
        )

        # 更新持仓
        remaining = pos["quantity"] - quantity
        if remaining <= 0:
            conn.execute("DELETE FROM positions WHERE id = ?", (pos["id"],))
        else:
            conn.execute(
                "UPDATE positions SET quantity = ?, current_price = ?, updated_at = datetime('now', 'localtime') WHERE id = ?",
                (remaining, price, pos["id"])
            )

        # 记录交易
        conn.execute(
            "INSERT INTO trades (account_id, code, name, category, action, quantity, price, commission, trade_date, reason) VALUES (?, ?, ?, ?, 'sell', ?, ?, ?, ?, ?)",
            (account_id, code, pos["name"], pos["category"], quantity, price, commission, trade_date, reason)
        )

        # 计算本次盈亏
        profit = (price - pos["avg_cost"]) * quantity - commission
        profit_pct = profit / (pos["avg_cost"] * quantity) * 100

        conn.commit()
        return {
            "success": True,
            "message": f"卖出 {pos['name']} {quantity}份 @ {price}，盈亏: {profit:+.2f} ({profit_pct:+.2f}%)",
            "commission": commission,
            "proceeds": proceeds,
            "profit": profit,
            "profit_pct": profit_pct,
        }
    except Exception as e:
        conn.rollback()
        return {"success": False, "message": f"卖出失败: {e}"}
    finally:
        conn.close()


def get_positions(account_id: int) -> list:
    """获取当前持仓"""
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM positions WHERE account_id = ? AND quantity > 0 ORDER BY updated_at DESC",
        (account_id,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_account_summary(account_id: int) -> dict:
    """获取账户概览"""
    conn = get_connection()
    account = conn.execute(
        "SELECT * FROM accounts WHERE id = ?", (account_id,)
    ).fetchone()
    if not account:
        conn.close()
        return {}

    positions = conn.execute(
        "SELECT * FROM positions WHERE account_id = ? AND quantity > 0",
        (account_id,)
    ).fetchall()

    positions_value = sum(p["quantity"] * p["current_price"] for p in positions)
    total_assets = account["cash"] + positions_value
    total_return = total_assets - account["initial_capital"]
    total_return_pct = (total_return / account["initial_capital"]) * 100

    conn.close()
    return {
        "name": account["name"],
        "type": account["type"],
        "initial_capital": account["initial_capital"],
        "cash": account["cash"],
        "positions_value": round(positions_value, 2),
        "total_assets": round(total_assets, 2),
        "total_return": round(total_return, 2),
        "total_return_pct": round(total_return_pct, 2),
        "positions": [dict(p) for p in positions],
    }


def update_positions_price(account_id: int, prices: dict):
    """批量更新持仓最新价格

    Args:
        prices: {code: latest_price}
    """
    conn = get_connection()
    for code, price in prices.items():
        conn.execute(
            "UPDATE positions SET current_price = ?, updated_at = datetime('now', 'localtime') WHERE account_id = ? AND code = ?",
            (price, account_id, code)
        )
    conn.commit()
    conn.close()


def get_trade_history(account_id: int, days: int = 30) -> list:
    """获取最近N天的交易记录"""
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM trades WHERE account_id = ? ORDER BY trade_date DESC, id DESC LIMIT ?",
        (account_id, days * 5)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]
