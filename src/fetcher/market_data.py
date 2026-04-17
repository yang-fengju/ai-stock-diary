"""大盘指数、板块资金流向、市场情绪数据获取

数据源优先级：新浪 > 同花顺 > 乐股 > 东方财富（em接口当前被封）
"""

import json
import math
import time
from datetime import datetime, timedelta
from pathlib import Path

import akshare as ak
import pandas as pd

import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from config import MARKET_DIR, INDEXES, AKSHARE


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


def _try_sources(sources: list, label: str = ""):
    """依次尝试多个数据源，返回第一个成功的结果"""
    for func, args, kwargs in sources:
        result = _retry(func, *args, **kwargs)
        if result is not None and (not isinstance(result, pd.DataFrame) or not result.empty):
            return result
    if label:
        print(f"  [警告] {label}: 所有数据源均失败")
    return None


def _get_cache_dir(date_str: str = None) -> Path:
    """获取指定日期的缓存目录"""
    if date_str is None:
        date_str = datetime.now().strftime("%Y-%m-%d")
    cache_dir = MARKET_DIR / date_str
    cache_dir.mkdir(parents=True, exist_ok=True)
    return cache_dir


def _load_cache(cache_dir: Path, filename: str):
    """加载缓存文件"""
    cache_file = cache_dir / filename
    if cache_file.exists():
        with open(cache_file, "r", encoding="utf-8") as f:
            return json.load(f)
    return None


def _save_cache(cache_dir: Path, filename: str, data):
    """保存缓存文件"""
    cache_file = cache_dir / filename
    with open(cache_file, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2, default=str)


def fetch_index_daily(index_code: str, days: int = 60) -> pd.DataFrame:
    """获取指数日线数据（新浪源，稳定可用）"""
    df = _retry(ak.stock_zh_index_daily, symbol=index_code)
    if df is None or df.empty:
        return pd.DataFrame()

    df = df.tail(days).copy()
    df.columns = [c.lower() for c in df.columns]
    if "date" in df.columns:
        df["date"] = pd.to_datetime(df["date"]).dt.strftime("%Y-%m-%d")
    return df.reset_index(drop=True)


def fetch_index_realtime() -> dict:
    """获取大盘指数实时行情（新浪源）"""
    cache_dir = _get_cache_dir()
    cached = _load_cache(cache_dir, "index_realtime.json")
    if cached:
        return cached

    # 新浪接口稳定可用，直接用
    df = _retry(ak.stock_zh_index_spot_sina)
    if df is None or df.empty:
        return {}

    result = {}
    for code, name in INDEXES.items():
        # 新浪格式是 sh000001
        row = df[df["代码"] == code]
        if row.empty:
            continue
        row = row.iloc[0]
        result[code] = {
            "name": name,
            "close": float(row.get("最新价", 0)),
            "change": float(row.get("涨跌额", 0)),
            "change_pct": float(row.get("涨跌幅", 0)),
            "volume": float(row.get("成交量", 0)),
            "amount": float(row.get("成交额", 0)),
        }

    _save_cache(cache_dir, "index_realtime.json", result)
    return result


def fetch_sector_fund_flow(sector_type: str = "行业资金流") -> pd.DataFrame:
    """获取板块资金流向（同花顺源）

    Returns:
        DataFrame，标准化列名: 名称, 涨跌幅, 净流入, 领涨股, 领涨股涨跌幅
    """
    cache_dir = _get_cache_dir()
    cache_name = f"sector_fund_flow_{sector_type}.json"
    cached = _load_cache(cache_dir, cache_name)
    if cached:
        return pd.DataFrame(cached)

    df = None
    if sector_type == "行业资金流":
        # 同花顺行业板块汇总：含涨跌幅、资金流入流出、领涨股
        df = _retry(ak.stock_board_industry_summary_ths)
        if df is not None and not df.empty:
            # 标准化列名（适配同花顺返回格式）
            col_map = {
                "板块": "名称",
                "行业": "名称",
                "净流入": "主力净流入",
                "净额": "主力净流入",
            }
            df = df.rename(columns={k: v for k, v in col_map.items() if k in df.columns})
            # 同花顺净流入单位是亿，转为万便于后续统一处理
            if "主力净流入" in df.columns:
                df["主力净流入"] = pd.to_numeric(df["主力净流入"], errors="coerce") * 1e4
    else:
        # 概念资金流
        df = _retry(ak.stock_fund_flow_concept)

    if df is None or df.empty:
        return pd.DataFrame()

    _save_cache(cache_dir, cache_name, df.to_dict(orient="records"))
    return df


def fetch_market_sentiment() -> dict:
    """获取市场情绪（乐股源 + 北向资金）"""
    cache_dir = _get_cache_dir()
    cached = _load_cache(cache_dir, "sentiment.json")
    if cached:
        return cached

    result = {}

    # 乐股涨跌统计（轻量、稳定）
    try:
        df = _retry(ak.stock_market_activity_legu)
        if df is not None and not df.empty:
            # df 格式: item, value
            stats = dict(zip(df["item"], df["value"]))
            result["up_count"] = int(stats.get("上涨", 0))
            result["down_count"] = int(stats.get("下跌", 0))
            result["flat_count"] = int(stats.get("平盘", 0))
            result["limit_up"] = int(stats.get("涨停", 0))
            result["limit_down"] = int(stats.get("跌停", 0))
            result["total"] = result["up_count"] + result["down_count"] + result["flat_count"]
    except Exception as e:
        print(f"  [警告] 涨跌统计获取失败: {e}")

    # 北向资金（东方财富，这个接口目前还能用）
    try:
        north_df = _retry(ak.stock_hsgt_hist_em, symbol="沪股通")
        if north_df is not None and not north_df.empty:
            latest = north_df.iloc[-1]
            flow_col = next((c for c in north_df.columns if "净买额" in c), None)
            if flow_col:
                val = latest[flow_col]
                if val is not None and not (isinstance(val, float) and math.isnan(val)):
                    result["north_flow"] = float(val)
    except Exception as e:
        print(f"  [警告] 北向资金获取失败: {e}")

    _save_cache(cache_dir, "sentiment.json", result)
    return result


def fetch_all_market_data() -> dict:
    """一键获取全部市场数据"""
    today = datetime.now().strftime("%Y-%m-%d")
    print(f"📊 获取市场数据 [{today}]")

    print("  获取大盘实时行情...")
    index_realtime = fetch_index_realtime()

    print("  获取行业资金流向...")
    sector_industry = fetch_sector_fund_flow("行业资金流")

    print("  获取概念资金流向...")
    sector_concept = fetch_sector_fund_flow("概念资金流")

    print("  获取市场情绪...")
    sentiment = fetch_market_sentiment()

    print("  获取指数日线数据...")
    index_daily = {}
    for code in INDEXES:
        df = fetch_index_daily(code, days=60)
        if not df.empty:
            index_daily[code] = df
            print(f"    {INDEXES[code]}: {len(df)}条记录")

    return {
        "date": today,
        "index_realtime": index_realtime,
        "sector_industry": sector_industry,
        "sector_concept": sector_concept,
        "sentiment": sentiment,
        "index_daily": index_daily,
    }
