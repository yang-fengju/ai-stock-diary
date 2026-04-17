"""板块热点分析"""

import pandas as pd


def analyze_hot_sectors(sector_df: pd.DataFrame, top_n: int = 10) -> dict:
    """分析热门板块

    Args:
        sector_df: 板块资金流向数据
        top_n: 取前N个

    Returns:
        dict: {top_inflow, top_outflow, summary}
    """
    if sector_df.empty:
        return {"top_inflow": [], "top_outflow": [], "summary": "无板块数据"}

    # 找到关键列名
    name_col = next((c for c in sector_df.columns if "名称" in c), sector_df.columns[0])
    flow_col = next((c for c in sector_df.columns if "主力净流入" in c or "净流入" in c), None)
    change_col = next((c for c in sector_df.columns if "涨跌幅" in c), None)

    top_inflow = []
    top_outflow = []

    if flow_col:
        sector_df[flow_col] = pd.to_numeric(sector_df[flow_col], errors="coerce")
        sorted_df = sector_df.sort_values(flow_col, ascending=False)

        for _, row in sorted_df.head(top_n).iterrows():
            item = {
                "name": str(row[name_col]),
                "net_flow": float(row[flow_col]),
                "net_flow_display": f"{float(row[flow_col])/1e4:.2f}亿",
            }
            if change_col:
                item["change_pct"] = float(row.get(change_col, 0))
            top_inflow.append(item)

        for _, row in sorted_df.tail(top_n).iloc[::-1].iterrows():
            item = {
                "name": str(row[name_col]),
                "net_flow": float(row[flow_col]),
                "net_flow_display": f"{float(row[flow_col])/1e4:.2f}亿",
            }
            if change_col:
                item["change_pct"] = float(row.get(change_col, 0))
            top_outflow.append(item)
    else:
        # 没有资金流列，按涨跌幅排
        if change_col:
            sector_df[change_col] = pd.to_numeric(sector_df[change_col], errors="coerce")
            sorted_df = sector_df.sort_values(change_col, ascending=False)
            for _, row in sorted_df.head(top_n).iterrows():
                top_inflow.append({
                    "name": str(row[name_col]),
                    "change_pct": float(row[change_col]),
                })

    # 生成摘要
    if top_inflow:
        inflow_names = "、".join(s["name"] for s in top_inflow[:3])
        outflow_names = "、".join(s["name"] for s in top_outflow[:3]) if top_outflow else "无"
        summary = f"资金流入板块: {inflow_names}；流出板块: {outflow_names}"
    else:
        summary = "板块数据不足"

    return {
        "top_inflow": top_inflow,
        "top_outflow": top_outflow,
        "summary": summary,
    }


def format_sector_table(sectors: list, title: str = "板块") -> str:
    """格式化板块表格为Markdown

    Args:
        sectors: analyze_hot_sectors返回的top_inflow或top_outflow

    Returns:
        Markdown表格字符串
    """
    if not sectors:
        return f"暂无{title}数据\n"

    has_flow = "net_flow_display" in sectors[0]
    has_change = "change_pct" in sectors[0]

    header = f"| 排名 | {title} |"
    sep = "|:---:|:---|"
    if has_change:
        header += " 涨跌幅 |"
        sep += ":---:|"
    if has_flow:
        header += " 净流入 |"
        sep += ":---:|"

    lines = [header, sep]
    for i, s in enumerate(sectors, 1):
        row = f"| {i} | {s['name']} |"
        if has_change:
            pct = s.get("change_pct", 0)
            row += f" {pct:+.2f}% |"
        if has_flow:
            row += f" {s['net_flow_display']} |"
        lines.append(row)

    return "\n".join(lines) + "\n"
