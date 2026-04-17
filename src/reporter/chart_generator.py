"""图表生成 - K线图、热力图、净值曲线"""

from pathlib import Path
from datetime import datetime

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from config import CHART, REPORTS_DIR

# 中文字体配置
import matplotlib.font_manager as fm
# 手动注册CJK字体
_cjk_fonts = [f for f in fm.findSystemFonts() if "NotoSansCJK" in f and "Regular" in f]
for _f in _cjk_fonts:
    fm.fontManager.addfont(_f)
plt.rcParams["font.sans-serif"] = [CHART["font_family"], "Noto Sans CJK JP", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False


def _get_output_dir(date_str: str = None) -> Path:
    if date_str is None:
        date_str = datetime.now().strftime("%Y-%m-%d")
    out_dir = REPORTS_DIR / date_str / "charts"
    out_dir.mkdir(parents=True, exist_ok=True)
    return out_dir


def generate_index_kline(index_data: pd.DataFrame, index_name: str = "上证指数",
                         date_str: str = None) -> str:
    """生成大盘K线图（含MA和成交量）

    Returns:
        图片保存路径
    """
    out_dir = _get_output_dir(date_str)
    output_path = out_dir / "index_kline.png"

    df = index_data.copy()
    # 标准化列名
    col_map = {"日期": "date", "开盘": "open", "收盘": "close",
               "最高": "high", "最低": "low", "成交量": "volume"}
    df = df.rename(columns={k: v for k, v in col_map.items() if k in df.columns})

    # 只取最近30天
    df = df.tail(30).reset_index(drop=True)

    if "date" in df.columns:
        df["date"] = pd.to_datetime(df["date"])

    for col in ["open", "high", "low", "close", "volume"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    # 计算MA
    for period in [5, 10, 20]:
        df[f"ma{period}"] = df["close"].rolling(period).mean()

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 7), height_ratios=[3, 1],
                                    gridspec_kw={"hspace": 0.1})

    x = range(len(df))
    colors = [CHART["style"]["up_color"] if row["close"] >= row["open"]
              else CHART["style"]["down_color"] for _, row in df.iterrows()]

    # K线
    for i, (_, row) in enumerate(df.iterrows()):
        color = colors[i]
        # 实体
        body_bottom = min(row["open"], row["close"])
        body_height = abs(row["close"] - row["open"])
        ax1.bar(i, body_height, bottom=body_bottom, width=0.6, color=color, edgecolor=color)
        # 影线
        ax1.plot([i, i], [row["low"], row["high"]], color=color, linewidth=0.8)

    # 均线
    for period, color in [(5, "#ff9800"), (10, "#2196f3"), (20, "#9c27b0")]:
        key = f"ma{period}"
        if key in df.columns:
            ax1.plot(x, df[key], label=f"MA{period}", color=color, linewidth=1.2)

    ax1.legend(loc="upper left", fontsize=9)
    ax1.set_title(f"{index_name} 近30日走势", fontsize=14, fontweight="bold")
    ax1.set_ylabel("价格", fontsize=10)
    ax1.grid(True, alpha=0.3)
    ax1.set_xlim(-1, len(df))

    # 涨跌幅标注
    if len(df) >= 2:
        last = df.iloc[-1]
        prev = df.iloc[-2]
        change_pct = (last["close"] - prev["close"]) / prev["close"] * 100
        ax1.annotate(
            f'{last["close"]:.2f} ({change_pct:+.2f}%)',
            xy=(len(df)-1, last["close"]),
            fontsize=10, fontweight="bold",
            color=CHART["style"]["up_color"] if change_pct >= 0 else CHART["style"]["down_color"],
        )

    # 成交量
    if "volume" in df.columns:
        ax2.bar(x, df["volume"], color=colors, width=0.6)
        ax2.set_ylabel("成交量", fontsize=10)
        ax2.grid(True, alpha=0.3)
        ax2.set_xlim(-1, len(df))

    # X轴标签
    tick_positions = list(range(0, len(df), max(len(df) // 6, 1)))
    if "date" in df.columns:
        tick_labels = [df.iloc[i]["date"].strftime("%m/%d") for i in tick_positions]
    else:
        tick_labels = [str(i) for i in tick_positions]
    ax2.set_xticks(tick_positions)
    ax2.set_xticklabels(tick_labels, fontsize=8)
    ax1.set_xticks([])

    plt.tight_layout()
    fig.savefig(output_path, dpi=CHART["dpi"], bbox_inches="tight",
                facecolor="white", edgecolor="none")
    plt.close(fig)
    return str(output_path)


def generate_sector_heatmap(sector_data: list, date_str: str = None) -> str:
    """生成板块热力图

    Args:
        sector_data: [{name, change_pct, net_flow_display}, ...]

    Returns:
        图片保存路径
    """
    out_dir = _get_output_dir(date_str)
    output_path = out_dir / "sector_heatmap.png"

    if not sector_data:
        # 生成空白占位图
        fig, ax = plt.subplots(figsize=(10, 6))
        ax.text(0.5, 0.5, "暂无板块数据", ha="center", va="center", fontsize=20)
        ax.set_axis_off()
        fig.savefig(output_path, dpi=CHART["dpi"], bbox_inches="tight", facecolor="white")
        plt.close(fig)
        return str(output_path)

    # 取前15个板块
    data = sector_data[:15]
    names = [d["name"] for d in data]
    changes = [d.get("change_pct", 0) for d in data]

    fig, ax = plt.subplots(figsize=(12, 6))

    # 颜色映射：红涨绿跌
    max_abs = max(abs(c) for c in changes) if changes else 1
    norm_changes = [c / max(max_abs, 0.01) for c in changes]

    bar_colors = []
    for nc in norm_changes:
        if nc > 0:
            intensity = min(abs(nc), 1)
            bar_colors.append((0.94, 0.33 * (1 - intensity * 0.5), 0.31 * (1 - intensity * 0.5)))
        else:
            intensity = min(abs(nc), 1)
            bar_colors.append((0.15 * (1 - intensity * 0.3), 0.65 * (1 - intensity * 0.2), 0.6 * (1 - intensity * 0.2)))

    bars = ax.barh(range(len(names)), changes, color=bar_colors, height=0.7, edgecolor="white")

    ax.set_yticks(range(len(names)))
    ax.set_yticklabels(names, fontsize=10)
    ax.invert_yaxis()
    ax.set_xlabel("涨跌幅 (%)", fontsize=10)
    ax.set_title("板块涨跌幅排行", fontsize=14, fontweight="bold")
    ax.axvline(x=0, color="gray", linewidth=0.5)
    ax.grid(True, axis="x", alpha=0.3)

    # 标注数值
    for i, (bar, change) in enumerate(zip(bars, changes)):
        ax.text(change + (0.05 if change >= 0 else -0.05), i,
                f"{change:+.2f}%", va="center",
                ha="left" if change >= 0 else "right",
                fontsize=9, fontweight="bold")

    plt.tight_layout()
    fig.savefig(output_path, dpi=CHART["dpi"], bbox_inches="tight",
                facecolor="white", edgecolor="none")
    plt.close(fig)
    return str(output_path)


def generate_equity_curve(nav_history: list, index_name: str = "沪指",
                          account_name: str = "AI账户", date_str: str = None) -> str:
    """生成净值曲线（对比沪指）

    Args:
        nav_history: [{date, total_return}, ...]

    Returns:
        图片保存路径
    """
    out_dir = _get_output_dir(date_str)
    output_path = out_dir / "equity_curve.png"

    fig, ax = plt.subplots(figsize=(10, 5))

    if not nav_history:
        ax.text(0.5, 0.5, "暂无净值数据\n（第一天刚开始）", ha="center", va="center", fontsize=16)
        ax.set_axis_off()
    else:
        dates = [h["date"] for h in nav_history]
        returns = [h["total_return"] for h in nav_history]

        ax.plot(range(len(dates)), returns, "r-o", label=account_name,
                linewidth=2, markersize=4)
        ax.axhline(y=0, color="gray", linestyle="--", linewidth=0.8)
        ax.fill_between(range(len(dates)), returns, 0,
                        where=[r >= 0 for r in returns], alpha=0.1, color="red")
        ax.fill_between(range(len(dates)), returns, 0,
                        where=[r < 0 for r in returns], alpha=0.1, color="green")

        ax.set_ylabel("累计收益率 (%)", fontsize=10)
        ax.set_title(f"{account_name} 净值走势", fontsize=14, fontweight="bold")
        ax.legend(fontsize=10)
        ax.grid(True, alpha=0.3)

        # X轴
        step = max(len(dates) // 8, 1)
        tick_pos = list(range(0, len(dates), step))
        ax.set_xticks(tick_pos)
        ax.set_xticklabels([dates[i][-5:] for i in tick_pos], fontsize=8, rotation=30)

    plt.tight_layout()
    fig.savefig(output_path, dpi=CHART["dpi"], bbox_inches="tight",
                facecolor="white", edgecolor="none")
    plt.close(fig)
    return str(output_path)


def generate_fund_flow_chart(top_inflow: list, top_outflow: list,
                             date_str: str = None) -> str:
    """生成资金流向图

    Returns:
        图片保存路径
    """
    out_dir = _get_output_dir(date_str)
    output_path = out_dir / "fund_flow.png"

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))

    # 资金流入Top5
    if top_inflow:
        names = [s["name"] for s in top_inflow[:8]]
        flows = [s.get("net_flow", 0) / 1e4 for s in top_inflow[:8]]  # 转为亿
        ax1.barh(range(len(names)), flows, color=CHART["style"]["up_color"],
                 height=0.6, alpha=0.85)
        ax1.set_yticks(range(len(names)))
        ax1.set_yticklabels(names, fontsize=10)
        ax1.invert_yaxis()
        ax1.set_xlabel("净流入（亿元）", fontsize=10)
        ax1.set_title("资金净流入 Top8", fontsize=12, fontweight="bold")
        for i, v in enumerate(flows):
            ax1.text(v + 0.1, i, f"{v:.1f}亿", va="center", fontsize=9)
    else:
        ax1.text(0.5, 0.5, "无数据", ha="center", va="center", fontsize=14)
        ax1.set_axis_off()

    # 资金流出Top5
    if top_outflow:
        names = [s["name"] for s in top_outflow[:8]]
        flows = [abs(s.get("net_flow", 0)) / 1e4 for s in top_outflow[:8]]
        ax2.barh(range(len(names)), flows, color=CHART["style"]["down_color"],
                 height=0.6, alpha=0.85)
        ax2.set_yticks(range(len(names)))
        ax2.set_yticklabels(names, fontsize=10)
        ax2.invert_yaxis()
        ax2.set_xlabel("净流出（亿元）", fontsize=10)
        ax2.set_title("资金净流出 Top8", fontsize=12, fontweight="bold")
        for i, v in enumerate(flows):
            ax2.text(v + 0.1, i, f"{v:.1f}亿", va="center", fontsize=9)
    else:
        ax2.text(0.5, 0.5, "无数据", ha="center", va="center", fontsize=14)
        ax2.set_axis_off()

    plt.tight_layout()
    fig.savefig(output_path, dpi=CHART["dpi"], bbox_inches="tight",
                facecolor="white", edgecolor="none")
    plt.close(fig)
    return str(output_path)


def generate_all_charts(market_data: dict, analysis: dict,
                        nav_history: list = None, date_str: str = None) -> dict:
    """一次性生成全部图表

    Returns:
        dict: {chart_name: file_path}
    """
    charts = {}

    # 大盘K线图
    index_daily = market_data.get("index_daily", {})
    if "sh000001" in index_daily:
        charts["index_kline"] = generate_index_kline(
            index_daily["sh000001"], "上证指数", date_str
        )
        print(f"  K线图: {charts['index_kline']}")

    # 板块热力图
    sector = analysis.get("sector_industry", {})
    top_inflow = sector.get("top_inflow", [])
    if top_inflow:
        charts["sector_heatmap"] = generate_sector_heatmap(top_inflow, date_str)
        print(f"  板块图: {charts['sector_heatmap']}")

    # 资金流向图
    top_outflow = sector.get("top_outflow", [])
    if top_inflow or top_outflow:
        charts["fund_flow"] = generate_fund_flow_chart(top_inflow, top_outflow, date_str)
        print(f"  资金流向: {charts['fund_flow']}")

    # 净值曲线
    charts["equity_curve"] = generate_equity_curve(nav_history or [], date_str=date_str)
    print(f"  净值曲线: {charts['equity_curve']}")

    return charts
