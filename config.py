"""AI炒股日记 - 全局配置"""

import os
from pathlib import Path

# 项目根目录
PROJECT_ROOT = Path(__file__).parent
DATA_DIR = PROJECT_ROOT / "data"
MARKET_DIR = DATA_DIR / "market"
CACHE_DIR = DATA_DIR / "cache"
OUTPUT_DIR = PROJECT_ROOT / "output"
REPORTS_DIR = OUTPUT_DIR / "reports"
XHS_DIR = OUTPUT_DIR / "xhs"
DB_PATH = DATA_DIR / "portfolio.db"

# 关注的指数
INDEXES = {
    "sh000001": "上证指数",
    "sz399001": "深证成指",
    "sz399006": "创业板指",
    "sh000688": "科创50",
}

# 关注的ETF（低价ETF，适合100元本金）
WATCH_ETFS = [
    "159915",  # 创业板ETF
    "510050",  # 上证50ETF
    "510300",  # 沪深300ETF
    "510500",  # 中证500ETF
    "588000",  # 科创50ETF
]

# 手续费配置（根据券商调整）
COMMISSION = {
    "bond": {  # 可转债
        "rate": 0.0001,  # 万分之一
        "min_fee": 1.0,  # 最低1元
    },
    "etf": {
        "rate": 0.0003,  # 万分之三
        "min_fee": 5.0,  # 最低5元
    },
    "stock": {
        "rate": 0.0003,  # 万分之三
        "min_fee": 5.0,  # 最低5元
        "stamp_tax": 0.001,  # 卖出印花税千分之一
    },
}

# 账户配置
ACCOUNTS = {
    "real": {
        "name": "实盘账户",
        "initial_capital": 100.0,
    },
    "paper": {
        "name": "模拟盘",
        "initial_capital": 100000.0,
    },
}

# 模拟盘策略参数
STRATEGY = {
    "max_positions": 5,  # 最多同时持有5只
    "max_single_position_ratio": 0.3,  # 单只最多30%仓位
    "stop_loss": -0.08,  # 止损线8%
    "take_profit": 0.15,  # 止盈线15%
}

# akshare请求配置
AKSHARE = {
    "retry_times": 3,
    "retry_delay": 2,  # 秒，指数退避基数
    "request_interval": 0.5,  # 请求间隔秒数
}

# 图表配置
CHART = {
    "font_family": "Noto Sans CJK JP",
    "dpi": 150,
    "width": 1200,
    "style": {
        "up_color": "#ef5350",  # 红涨（A股习惯）
        "down_color": "#26a69a",  # 绿跌
        "bg_color": "#ffffff",
    },
}

# 贴图配置
CARD = {
    "width": 1080,
    "height": 1440,
    "fonts": {
        "regular": "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "bold": "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        "black": "/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc",
        "font_index": 2,  # SC(简体中文)在TTC中的索引
    },
    "colors": {
        "bg_start": (15, 12, 41),       # #0f0c29
        "bg_mid": (48, 43, 99),         # #302b63
        "bg_end": (36, 36, 62),         # #24243e
        "text": (255, 255, 255),        # 白色
        "text_dim": (160, 160, 180),    # 灰色
        "gold": (255, 212, 59),         # #ffd43b 金色标题
        "up": (255, 107, 107),          # #ff6b6b 涨/赚
        "down": (81, 207, 102),         # #51cf66 跌/亏
        "card_bg": (255, 255, 255, 20), # 半透明白色卡片底
    },
    "watermark": "AI炒股日记 · 仅供娱乐 非投资建议",
}

# 报告天数（第几天，从数据库的第一条记录算起）
def get_day_number():
    """获取当前是第几天"""
    if not DB_PATH.exists():
        return 1
    import sqlite3
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.execute("SELECT MIN(date) FROM daily_nav")
    row = cursor.fetchone()
    conn.close()
    if row and row[0]:
        from datetime import datetime
        first_date = datetime.strptime(row[0], "%Y-%m-%d")
        return (datetime.now() - first_date).days + 1
    return 1
