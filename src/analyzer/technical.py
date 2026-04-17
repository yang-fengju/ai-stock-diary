"""技术指标计算 - 纯pandas实现"""

import numpy as np
import pandas as pd


def calc_ma(df: pd.DataFrame, col: str = "close", periods: list = None) -> pd.DataFrame:
    """计算移动平均线

    Args:
        df: 含有价格列的DataFrame
        col: 价格列名
        periods: 均线周期列表

    Returns:
        增加了MA列的DataFrame
    """
    if periods is None:
        periods = [5, 10, 20, 60]
    df = df.copy()
    for p in periods:
        df[f"ma{p}"] = df[col].rolling(window=p).mean().round(2)
    return df


def calc_macd(df: pd.DataFrame, col: str = "close",
              fast: int = 12, slow: int = 26, signal: int = 9) -> pd.DataFrame:
    """计算MACD指标

    Returns:
        增加了 dif, dea, macd 列的DataFrame
    """
    df = df.copy()
    ema_fast = df[col].ewm(span=fast, adjust=False).mean()
    ema_slow = df[col].ewm(span=slow, adjust=False).mean()
    df["dif"] = (ema_fast - ema_slow).round(4)
    df["dea"] = df["dif"].ewm(span=signal, adjust=False).mean().round(4)
    df["macd"] = ((df["dif"] - df["dea"]) * 2).round(4)
    return df


def calc_rsi(df: pd.DataFrame, col: str = "close",
             periods: list = None) -> pd.DataFrame:
    """计算RSI指标

    Returns:
        增加了 rsi6, rsi12, rsi24 列的DataFrame
    """
    if periods is None:
        periods = [6, 12, 24]
    df = df.copy()
    delta = df[col].diff()
    for p in periods:
        gain = delta.where(delta > 0, 0).rolling(window=p).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=p).mean()
        rs = gain / loss.replace(0, np.nan)
        df[f"rsi{p}"] = (100 - 100 / (1 + rs)).round(2)
    return df


def calc_kdj(df: pd.DataFrame, n: int = 9, m1: int = 3, m2: int = 3) -> pd.DataFrame:
    """计算KDJ指标

    Returns:
        增加了 k, d, j 列的DataFrame
    """
    df = df.copy()
    low_n = df["low"].rolling(window=n).min()
    high_n = df["high"].rolling(window=n).max()
    rsv = (df["close"] - low_n) / (high_n - low_n).replace(0, np.nan) * 100

    k = pd.Series(index=df.index, dtype=float)
    d = pd.Series(index=df.index, dtype=float)
    k.iloc[0] = 50
    d.iloc[0] = 50

    for i in range(1, len(df)):
        if np.isnan(rsv.iloc[i]):
            k.iloc[i] = k.iloc[i-1]
            d.iloc[i] = d.iloc[i-1]
        else:
            k.iloc[i] = (2/3) * k.iloc[i-1] + (1/3) * rsv.iloc[i]
            d.iloc[i] = (2/3) * d.iloc[i-1] + (1/3) * k.iloc[i]

    df["k"] = k.round(2)
    df["d"] = d.round(2)
    df["j"] = (3 * k - 2 * d).round(2)
    return df


def calc_boll(df: pd.DataFrame, col: str = "close",
              period: int = 20, std_dev: int = 2) -> pd.DataFrame:
    """计算布林带

    Returns:
        增加了 boll_mid, boll_upper, boll_lower 列的DataFrame
    """
    df = df.copy()
    df["boll_mid"] = df[col].rolling(window=period).mean().round(2)
    std = df[col].rolling(window=period).std()
    df["boll_upper"] = (df["boll_mid"] + std_dev * std).round(2)
    df["boll_lower"] = (df["boll_mid"] - std_dev * std).round(2)
    return df


def calc_volume_analysis(df: pd.DataFrame) -> pd.DataFrame:
    """成交量分析

    Returns:
        增加了 vol_ma5, vol_ma10, vol_ratio (量比) 列的DataFrame
    """
    df = df.copy()
    vol_col = "volume" if "volume" in df.columns else "成交量"
    if vol_col not in df.columns:
        return df

    df["vol_ma5"] = df[vol_col].rolling(window=5).mean()
    df["vol_ma10"] = df[vol_col].rolling(window=10).mean()
    # 量比 = 当日成交量 / 过去5日平均
    df["vol_ratio"] = (df[vol_col] / df["vol_ma5"]).round(2)
    return df


def calc_all_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """一次性计算全部技术指标"""
    # 标准化列名
    col_map = {"日期": "date", "开盘": "open", "收盘": "close",
               "最高": "high", "最低": "low", "成交量": "volume", "成交额": "amount"}
    df = df.rename(columns={k: v for k, v in col_map.items() if k in df.columns})

    df = calc_ma(df)
    df = calc_macd(df)
    df = calc_rsi(df)
    df = calc_kdj(df)
    df = calc_boll(df)
    df = calc_volume_analysis(df)
    return df


def detect_signals(df: pd.DataFrame) -> list:
    """检测技术信号

    Returns:
        list: [{"type": "金叉/死叉/超买/超卖/...", "desc": "描述"}, ...]
    """
    if len(df) < 2:
        return []

    signals = []
    latest = df.iloc[-1]
    prev = df.iloc[-2]

    # MACD金叉/死叉
    if "dif" in df.columns and "dea" in df.columns:
        if prev["dif"] <= prev["dea"] and latest["dif"] > latest["dea"]:
            signals.append({"type": "MACD金叉", "desc": "DIF上穿DEA，偏多信号"})
        elif prev["dif"] >= prev["dea"] and latest["dif"] < latest["dea"]:
            signals.append({"type": "MACD死叉", "desc": "DIF下穿DEA，偏空信号"})

    # KDJ金叉/死叉
    if "k" in df.columns and "d" in df.columns:
        if prev["k"] <= prev["d"] and latest["k"] > latest["d"]:
            signals.append({"type": "KDJ金叉", "desc": "K线上穿D线"})
        elif prev["k"] >= prev["d"] and latest["k"] < latest["d"]:
            signals.append({"type": "KDJ死叉", "desc": "K线下穿D线"})

    # RSI超买超卖
    if "rsi6" in df.columns:
        if latest["rsi6"] > 80:
            signals.append({"type": "RSI超买", "desc": f"RSI6={latest['rsi6']:.1f}，短期超买"})
        elif latest["rsi6"] < 20:
            signals.append({"type": "RSI超卖", "desc": f"RSI6={latest['rsi6']:.1f}，短期超卖"})

    # 均线多头/空头排列
    if all(f"ma{p}" in df.columns for p in [5, 10, 20]):
        if latest["ma5"] > latest["ma10"] > latest["ma20"]:
            signals.append({"type": "均线多头", "desc": "MA5>MA10>MA20，趋势偏多"})
        elif latest["ma5"] < latest["ma10"] < latest["ma20"]:
            signals.append({"type": "均线空头", "desc": "MA5<MA10<MA20，趋势偏空"})

    # 站上/跌破关键均线
    if "ma20" in df.columns:
        if prev["close"] < prev["ma20"] and latest["close"] > latest["ma20"]:
            signals.append({"type": "站上20日线", "desc": "突破20日均线，中期转强"})
        elif prev["close"] > prev["ma20"] and latest["close"] < latest["ma20"]:
            signals.append({"type": "跌破20日线", "desc": "跌破20日均线，中期转弱"})

    # 布林带突破
    if "boll_upper" in df.columns:
        if latest["close"] > latest["boll_upper"]:
            signals.append({"type": "突破布林上轨", "desc": "价格突破布林带上轨，强势但注意回调"})
        elif latest["close"] < latest["boll_lower"]:
            signals.append({"type": "跌破布林下轨", "desc": "价格跌破布林带下轨，弱势但可能反弹"})

    # 放量/缩量
    if "vol_ratio" in df.columns and not np.isnan(latest.get("vol_ratio", np.nan)):
        if latest["vol_ratio"] > 2.0:
            signals.append({"type": "放量", "desc": f"量比{latest['vol_ratio']:.1f}，成交明显放大"})
        elif latest["vol_ratio"] < 0.5:
            signals.append({"type": "缩量", "desc": f"量比{latest['vol_ratio']:.1f}，成交明显萎缩"})

    return signals
