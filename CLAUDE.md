# AI炒股日记

## 项目简介
AI炒股日记系统：用100元本金实盘炒A股，同时每日生成分析报告发布到微信公众号和小红书。

## 技术栈
- Python 3.10+
- akshare: A股数据获取（免费）
- pandas/numpy: 数据处理
- matplotlib/mplfinance: 图表生成
- SQLite: 持仓和交易记录

## 项目结构
- `config.py`: 全局配置
- `src/fetcher/`: 数据获取模块（akshare）
- `src/analyzer/`: 分析引擎（技术指标、大盘、板块）
- `src/portfolio/`: 持仓管理（SQLite）
- `src/reporter/`: 报告生成（Markdown + 图表）
- `scripts/`: 运行脚本
- `data/`: 数据存储
- `output/`: 输出文件

## 运行方式
```bash
# 每日收盘后运行
python3 scripts/daily_run.py

# 单独获取数据
python3 scripts/fetch_data.py

# 记录交易
python3 scripts/record_trade.py
```

## 注意事项
- 所有输出使用中文
- 图表使用 Noto Sans CJK SC 字体
- akshare请求间隔0.5秒，带重试机制
- 报告末尾必须加免责声明
