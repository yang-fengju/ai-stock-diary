#!/usr/bin/env python3
"""初始化数据库，创建账户"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.portfolio.models import init_database, get_connection
from config import ACCOUNTS


def main():
    print("初始化AI炒股日记数据库...")

    # 创建表
    init_database()

    conn = get_connection()

    # 检查是否已有账户
    existing = conn.execute("SELECT COUNT(*) as cnt FROM accounts").fetchone()
    if existing["cnt"] > 0:
        print(f"数据库已存在 {existing['cnt']} 个账户，跳过创建")
        # 打印已有账户
        for row in conn.execute("SELECT * FROM accounts").fetchall():
            print(f"  [{row['id']}] {row['name']} ({row['type']}) - 初始本金: {row['initial_capital']}元, 现金: {row['cash']}元")
        conn.close()
        return

    # 创建账户
    for acc_type, cfg in ACCOUNTS.items():
        conn.execute(
            "INSERT INTO accounts (name, type, initial_capital, cash) VALUES (?, ?, ?, ?)",
            (cfg["name"], acc_type, cfg["initial_capital"], cfg["initial_capital"])
        )
        print(f"  创建账户: {cfg['name']} - 本金 {cfg['initial_capital']}元")

    conn.commit()
    conn.close()
    print("初始化完成!")


if __name__ == "__main__":
    main()
