"""ETF、可转债、个股数据获取"""

import json
import time
from datetime import datetime
from pathlib import Path

import akshare as ak
import pandas as pd

import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from config import MARKET_DIR, WATCH_ETFS, AKSHARE


def _retry(func, *args, **kwargs):
    """带重试的请求包装"""
    for i in range(AKSHARE["retry_times"]):
        try:
            time.sleep(AKSHARE["request_interval"])
            return func(*args, **kwargs)
        except Exception as e:
            if i == AKSHARE["retry_times"] - 1:
                print(f"  [错误] {func.__name__} 失败: {e}")
                return None
            wait = AKSHARE["retry_delay"] * (2 ** i)
            print(f"  [重试] {func.__name__} 第{i+1}次失败，{wait}秒后重试...")
            time.sleep(wait)


def _get_cache_dir(date_str: str = None) -> Path:
    if date_str is None:
        date_str = datetime.now().strftime("%Y-%m-%d")
    cache_dir = MARKET_DIR / date_str
    cache_dir.mkdir(parents=True, exist_ok=True)
    return cache_dir


def _load_cache(cache_dir: Path, filename: str):
    cache_file = cache_dir / filename
    if cache_file.exists():
        with open(cache_file, "r", encoding="utf-8") as f:
            return json.load(f)
    return None


def _save_cache(cache_dir: Path, filename: str, data):
    cache_file = cache_dir / filename
    with open(cache_file, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2, default=str)


def fetch_convertible_bonds() -> pd.DataFrame:
    """获取可转债列表（集思录数据）

    Returns:
        DataFrame: 转债代码, 转债名称, 价格, 溢价率, 正股代码, 正股名称等
    """
    cache_dir = _get_cache_dir()
    cached = _load_cache(cache_dir, "convertible_bonds.json")
    if cached:
        return pd.DataFrame(cached)

    df = _retry(ak.bond_cb_jsl)
    if df is None or df.empty:
        return pd.DataFrame()

    _save_cache(cache_dir, "convertible_bonds.json", df.to_dict(orient="records"))
    return df


def fetch_cheap_bonds(max_price: float = 115.0) -> pd.DataFrame:
    """获取低价可转债（适合100元本金）

    Args:
        max_price: 最高价格阈值

    Returns:
        DataFrame: 价格低于阈值的可转债
    """
    df = fetch_convertible_bonds()
    if df.empty:
        return df

    # 找到价格列（不同版本akshare列名可能不同）
    price_col = None
    for col in ["价格", "现价", "转债价格", "收盘价"]:
        if col in df.columns:
            price_col = col
            break

    if price_col is None:
        print(f"  [警告] 未找到价格列，可用列: {list(df.columns)}")
        return df.head(20)

    df[price_col] = pd.to_numeric(df[price_col], errors="coerce")
    cheap = df[df[price_col] <= max_price].sort_values(price_col)
    return cheap


def fetch_etf_realtime(codes: list = None) -> pd.DataFrame:
    """获取ETF实时行情

    Args:
        codes: ETF代码列表，默认使用WATCH_ETFS

    Returns:
        DataFrame: 代码, 名称, 最新价, 涨跌幅, 成交额等
    """
    if codes is None:
        codes = WATCH_ETFS

    cache_dir = _get_cache_dir()
    cached = _load_cache(cache_dir, "etf_realtime.json")
    if cached:
        return pd.DataFrame(cached)

    # 优先用同花顺，东方财富被封
    df = _retry(ak.fund_etf_spot_ths)
    if df is None or df.empty:
        df = _retry(ak.fund_etf_spot_em)
    if df is None or df.empty:
        return pd.DataFrame()

    # 筛选关注的ETF
    code_col = next((c for c in df.columns if "代码" in c), None)
    if code_col:
        watched = df[df[code_col].astype(str).isin(codes)]
        if watched.empty:
            watched = df.head(20)
    else:
        watched = df.head(20)

    _save_cache(cache_dir, "etf_realtime.json", watched.to_dict(orient="records"))
    return watched


def fetch_stock_kline(code: str, period: str = "daily",
                      days: int = 120, adjust: str = "qfq") -> pd.DataFrame:
    """获取个股/ETF K线数据

    Args:
        code: 证券代码（纯数字，如 "000001"）
        period: "daily" / "weekly" / "monthly"
        days: 获取最近N个交易日
        adjust: "qfq"前复权 / "hfq"后复权 / ""不复权

    Returns:
        DataFrame: 日期, 开盘, 收盘, 最高, 最低, 成交量, 成交额
    """
    end_date = datetime.now().strftime("%Y%m%d")
    from datetime import timedelta
    start_date = (datetime.now() - timedelta(days=days * 2)).strftime("%Y%m%d")

    df = _retry(
        ak.stock_zh_a_hist,
        symbol=code,
        period=period,
        start_date=start_date,
        end_date=end_date,
        adjust=adjust,
    )
    if df is None or df.empty:
        return pd.DataFrame()

    return df.tail(days).reset_index(drop=True)


def fetch_all_stock_data() -> dict:
    """一键获取全部标的数据

    Returns:
        dict: {
            "etf_realtime": ETF实时行情,
            "cheap_bonds": 低价可转债列表,
            "date": 日期
        }
    """
    today = datetime.now().strftime("%Y-%m-%d")
    print(f"📈 获取标的数据 [{today}]")

    print("  获取ETF实时行情...")
    etf_realtime = fetch_etf_realtime()

    print("  获取可转债数据...")
    cheap_bonds = fetch_cheap_bonds()

    print(f"  ETF: {len(etf_realtime)}只, 低价可转债: {len(cheap_bonds)}只")

    return {
        "date": today,
        "etf_realtime": etf_realtime,
        "cheap_bonds": cheap_bonds,
    }
