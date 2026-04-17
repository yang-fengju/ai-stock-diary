# AI炒股日记 v2 — 操盘手+贴图系统 实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 将系统升级为全天操盘手（盘前/盘中/盘后三模式），盘后自动生成6张社交媒体贴图。

**Architecture:** 统一入口 `scripts/trader.py` 根据当前时间自动选择模式。盘前/盘中模式复用现有 fetcher/analyzer 模块输出终端文本。盘后模式在现有 `daily_run.py` 流程末尾增加贴图生成步骤。贴图生成器 `card_generator.py` 用 Pillow 绘制 1080×1440 深色渐变卡片，嵌入 matplotlib 图表。

**Tech Stack:** Python 3.10+, Pillow (PIL), matplotlib (现有), akshare (现有), SQLite (现有)

**文件结构:**

| 操作 | 文件 | 职责 |
|------|------|------|
| 修改 | `config.py` | 添加 CARD 配置（颜色、字体路径、尺寸） |
| 修改 | `requirements.txt` | 添加 Pillow |
| 新建 | `src/reporter/card_generator.py` | 贴图生成器（6张卡片） |
| 新建 | `src/analyzer/morning_plan.py` | 盘前分析逻辑 |
| 新建 | `src/analyzer/monitor.py` | 盘中监控逻辑 |
| 新建 | `scripts/trader.py` | 统一入口（自动判断时段） |
| 修改 | `scripts/daily_run.py` | 阶段6增加贴图生成 |
| 新建 | `tests/test_card_generator.py` | 贴图生成器测试 |

---

### Task 1: 配置和依赖更新

**Files:**
- Modify: `requirements.txt`
- Modify: `config.py:78-87`

- [ ] **Step 1: 添加 Pillow 到 requirements.txt**

在 `requirements.txt` 末尾添加：

```
Pillow>=10.0
```

- [ ] **Step 2: 在 config.py 中添加 CARD 配置**

在 `config.py` 的 `CHART` 配置块之后（第87行后）添加：

```python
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
```

- [ ] **Step 3: 验证 Pillow 可用**

Run: `python3 -c "from PIL import Image, ImageDraw, ImageFont; print('Pillow OK')"`
Expected: `Pillow OK`

- [ ] **Step 4: 验证配置加载**

Run: `python3 -c "from config import CARD; print(f'卡片尺寸: {CARD[\"width\"]}x{CARD[\"height\"]}')"` 
Expected: `卡片尺寸: 1080x1440`

- [ ] **Step 5: 提交**

```bash
git add requirements.txt config.py
git commit -m "feat: 添加贴图配置和Pillow依赖"
```

---

### Task 2: 贴图生成器 — 基础绘制工具

**Files:**
- Create: `src/reporter/card_generator.py`
- Create: `tests/test_card_generator.py`

- [ ] **Step 1: 写测试 — 验证基础能力**

创建 `tests/test_card_generator.py`：

```python
"""贴图生成器测试"""
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))


def test_card_generator_init():
    """测试初始化和字体加载"""
    from src.reporter.card_generator import CardGenerator
    gen = CardGenerator()
    assert gen.width == 1080
    assert gen.height == 1440
    assert gen.fonts["regular"] is not None
    assert gen.fonts["bold"] is not None


def test_generate_cover():
    """测试封面卡片生成"""
    from src.reporter.card_generator import CardGenerator
    gen = CardGenerator()
    with tempfile.TemporaryDirectory() as tmpdir:
        data = {
            "day_number": 3,
            "date_str": "2026-04-17",
            "weekday": "周四",
            "daily_return": 2.35,
            "daily_return_pct": 2.35,
            "total_return_pct": -5.0,
            "total_assets": 95.0,
        }
        path = gen.generate_cover(data, tmpdir)
        assert os.path.exists(path)
        from PIL import Image
        img = Image.open(path)
        assert img.size == (1080, 1440)


def test_generate_all_creates_6_cards():
    """测试一次性生成6张卡片"""
    from src.reporter.card_generator import CardGenerator
    gen = CardGenerator()
    with tempfile.TemporaryDirectory() as tmpdir:
        report_data = _make_sample_report_data()
        charts = {}  # 无图表时也应该能正常生成
        paths = gen.generate_all(report_data, charts, tmpdir)
        assert len(paths) == 6
        for p in paths:
            assert os.path.exists(p)


def _make_sample_report_data():
    """构造测试用的报告数据"""
    return {
        "date_str": "2026-04-17",
        "day_number": 3,
        "weekday": "周四",
        "daily_return": 2.35,
        "daily_return_pct": 2.35,
        "total_return_pct": -5.0,
        "total_assets": 95.0,
        "index_realtime": {
            "sh000001": {"name": "上证指数", "close": 3280.34, "change_pct": -0.24},
            "sz399001": {"name": "深证成指", "close": 10523.0, "change_pct": 0.37},
            "sz399006": {"name": "创业板指", "close": 2156.0, "change_pct": 1.01},
        },
        "sentiment": {"level": "偏悲观", "score": 35},
        "market_trend": {"trend": "偏空"},
        "sector_top_inflow": [
            {"name": "小金属", "flow": "4.49亿", "change": 1.34},
            {"name": "通信设备", "flow": "3.21亿", "change": 0.85},
            {"name": "医药生物", "flow": "2.80亿", "change": 0.52},
            {"name": "轻工制造", "flow": "2.30亿", "change": 0.31},
            {"name": "化学制品", "flow": "1.80亿", "change": 0.15},
        ],
        "sector_top_outflow": [
            {"name": "房地产", "flow": "-5.12亿", "change": -2.1},
            {"name": "建筑", "flow": "-3.45亿", "change": -1.5},
            {"name": "银行", "flow": "-2.80亿", "change": -0.8},
            {"name": "煤炭", "flow": "-2.10亿", "change": -1.2},
            {"name": "钢铁", "flow": "-1.50亿", "change": -0.9},
        ],
        "portfolio_real": {
            "cash": 27.60,
            "total_assets": 95.0,
            "total_return": -5.0,
            "total_return_pct": -5.0,
            "positions": [
                {"name": "中矿转债", "code": "127050", "qty": 1,
                 "cost": 108.0, "price": 105.0, "pnl_pct": -2.78},
            ],
        },
        "trades_today": [],
        "strategy": {
            "view": "偏空",
            "confidence": 40,
            "suggestions": [{"action": "观望为主", "reason": "市场偏弱，等待企稳信号"}],
        },
        "ai_diary": "今天大盘缩量调整，创业板逆势走强。作为一个只有100块的小散，我选择耐心等待。市场不缺机会，缺的是耐心。",
    }


if __name__ == "__main__":
    test_card_generator_init()
    print("✅ test_card_generator_init passed")
    test_generate_cover()
    print("✅ test_generate_cover passed")
    test_generate_all_creates_6_cards()
    print("✅ test_generate_all_creates_6_cards passed")
    print("\n全部测试通过!")
```

- [ ] **Step 2: 运行测试确认失败**

Run: `python3 tests/test_card_generator.py`
Expected: FAIL — `ModuleNotFoundError: No module named 'src.reporter.card_generator'`

- [ ] **Step 3: 实现 CardGenerator 基础类**

创建 `src/reporter/card_generator.py`：

```python
"""社交媒体贴图生成器 — 1080x1440 深色渐变风格"""

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from config import CARD


class CardGenerator:
    """生成社交媒体贴图（小红书+公众号通用）"""

    def __init__(self):
        self.width = CARD["width"]
        self.height = CARD["height"]
        self.colors = CARD["colors"]
        self.fonts = self._load_fonts()

    def _load_fonts(self) -> dict:
        """加载中文字体（多种字号）"""
        font_cfg = CARD["fonts"]
        idx = font_cfg["font_index"]
        regular_path = font_cfg["regular"]
        bold_path = font_cfg["bold"]
        black_path = font_cfg["black"]

        return {
            "regular": ImageFont.truetype(regular_path, 28, index=idx),
            "medium": ImageFont.truetype(regular_path, 32, index=idx),
            "large": ImageFont.truetype(bold_path, 42, index=idx),
            "title": ImageFont.truetype(black_path, 56, index=idx),
            "hero": ImageFont.truetype(black_path, 100, index=idx),
            "small": ImageFont.truetype(regular_path, 24, index=idx),
            "tiny": ImageFont.truetype(regular_path, 20, index=idx),
        }

    def _create_card(self) -> Image.Image:
        """创建带渐变背景的空白卡片"""
        img = Image.new("RGB", (self.width, self.height))
        pixels = img.load()
        c_start = self.colors["bg_start"]
        c_mid = self.colors["bg_mid"]
        c_end = self.colors["bg_end"]

        for y in range(self.height):
            ratio = y / self.height
            if ratio < 0.5:
                t = ratio * 2
                r = int(c_start[0] + (c_mid[0] - c_start[0]) * t)
                g = int(c_start[1] + (c_mid[1] - c_start[1]) * t)
                b = int(c_start[2] + (c_mid[2] - c_start[2]) * t)
            else:
                t = (ratio - 0.5) * 2
                r = int(c_mid[0] + (c_end[0] - c_mid[0]) * t)
                g = int(c_mid[1] + (c_end[1] - c_mid[1]) * t)
                b = int(c_mid[2] + (c_end[2] - c_mid[2]) * t)
            for x in range(self.width):
                pixels[x, y] = (r, g, b)
        return img

    def _draw_rounded_rect(self, draw: ImageDraw.Draw, xy: tuple,
                           radius: int, fill: tuple):
        """绘制圆角矩形"""
        x1, y1, x2, y2 = xy
        # 用叠加方式画圆角
        draw.rectangle([x1 + radius, y1, x2 - radius, y2], fill=fill)
        draw.rectangle([x1, y1 + radius, x2, y2 - radius], fill=fill)
        draw.pieslice([x1, y1, x1 + 2 * radius, y1 + 2 * radius], 180, 270, fill=fill)
        draw.pieslice([x2 - 2 * radius, y1, x2, y1 + 2 * radius], 270, 360, fill=fill)
        draw.pieslice([x1, y2 - 2 * radius, x1 + 2 * radius, y2], 90, 180, fill=fill)
        draw.pieslice([x2 - 2 * radius, y2 - 2 * radius, x2, y2], 0, 90, fill=fill)

    def _draw_card_panel(self, img: Image.Image, xy: tuple, radius: int = 20):
        """在卡片上绘制半透明面板"""
        x1, y1, x2, y2 = xy
        overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        overlay_draw = ImageDraw.Draw(overlay)
        self._draw_rounded_rect(overlay_draw, xy, radius, (255, 255, 255, 20))
        img_rgba = img.convert("RGBA")
        img_rgba = Image.alpha_composite(img_rgba, overlay)
        img.paste(img_rgba.convert("RGB"))

    def _draw_progress_bar(self, draw: ImageDraw.Draw, xy: tuple,
                           value: float, max_val: float, color: tuple,
                           bg_color: tuple = (80, 80, 100)):
        """绘制进度条"""
        x, y, width, height = xy
        # 背景
        self._draw_rounded_rect(draw, (x, y, x + width, y + height),
                                height // 2, bg_color)
        # 填充
        fill_width = max(height, int(width * min(value / max(max_val, 1), 1.0)))
        self._draw_rounded_rect(draw, (x, y, x + fill_width, y + height),
                                height // 2, color)

    def _draw_watermark(self, draw: ImageDraw.Draw):
        """底部水印"""
        text = CARD["watermark"]
        font = self.fonts["tiny"]
        bbox = draw.textbbox((0, 0), text, font=font)
        tw = bbox[2] - bbox[0]
        x = (self.width - tw) // 2
        y = self.height - 60
        # 分隔线
        draw.line([(100, y - 15), (self.width - 100, y - 15)],
                  fill=(255, 255, 255, 40), width=1)
        draw.text((x, y), text, fill=self.colors["text_dim"], font=font)

    def _embed_chart(self, img: Image.Image, chart_path: str,
                     area: tuple) -> Image.Image:
        """嵌入图表到指定区域

        Args:
            img: 目标卡片
            chart_path: 图表文件路径
            area: (x, y, width, height) 嵌入区域
        """
        if not chart_path or not Path(chart_path).exists():
            return img
        chart = Image.open(chart_path)
        x, y, w, h = area
        chart = chart.resize((w, h), Image.LANCZOS)
        # 添加圆角蒙版
        mask = Image.new("L", (w, h), 0)
        mask_draw = ImageDraw.Draw(mask)
        self._draw_rounded_rect(mask_draw, (0, 0, w, h), 15, 255)
        img.paste(chart, (x, y), mask)
        return img

    def _center_text(self, draw: ImageDraw.Draw, y: int, text: str,
                     font: ImageFont.FreeTypeFont, fill: tuple):
        """居中绘制文字"""
        bbox = draw.textbbox((0, 0), text, font=font)
        tw = bbox[2] - bbox[0]
        x = (self.width - tw) // 2
        draw.text((x, y), text, fill=fill, font=font)

    def _change_color(self, value: float) -> tuple:
        """根据涨跌返回颜色"""
        if value > 0:
            return self.colors["up"]
        elif value < 0:
            return self.colors["down"]
        return self.colors["text"]

    # === 6张卡片 ===

    def generate_cover(self, data: dict, output_dir: str) -> str:
        """卡片1 — 封面"""
        img = self._create_card()
        draw = ImageDraw.Draw(img)

        day = data.get("day_number", 1)
        date_str = data.get("date_str", "")
        weekday = data.get("weekday", "")
        daily_ret = data.get("daily_return", 0)
        daily_pct = data.get("daily_return_pct", 0)
        total_pct = data.get("total_return_pct", 0)
        total_assets = data.get("total_assets", 100)

        # 标题
        self._center_text(draw, 180, "AI炒股日记", self.fonts["title"], self.colors["gold"])
        self._center_text(draw, 300, f"Day {day}", self.fonts["hero"], self.colors["gold"])
        self._center_text(draw, 430, f"{date_str}  {weekday}", self.fonts["medium"], self.colors["text_dim"])

        # 今日盈亏面板
        self._draw_card_panel(img, (120, 520, 960, 820))
        draw = ImageDraw.Draw(img)  # 重新获取draw
        self._center_text(draw, 540, "今日盈亏", self.fonts["medium"], self.colors["text_dim"])

        sign = "+" if daily_ret >= 0 else ""
        ret_color = self._change_color(daily_ret)
        self._center_text(draw, 600, f"{sign}{daily_ret:.2f}元", self.fonts["hero"], ret_color)
        self._center_text(draw, 730, f"{sign}{daily_pct:.2f}%", self.fonts["large"], ret_color)

        # 账户信息
        total_color = self._change_color(total_pct)
        self._center_text(draw, 900, f"累计收益: {total_pct:+.2f}%", self.fonts["large"], total_color)
        self._center_text(draw, 970, f"总资产: {total_assets:.2f}元", self.fonts["medium"], self.colors["text"])

        # slogan
        self._center_text(draw, 1120, "一个只有100块的AI散户", self.fonts["medium"], self.colors["text_dim"])
        self._center_text(draw, 1170, "的真实记录", self.fonts["medium"], self.colors["text_dim"])

        self._draw_watermark(draw)

        path = str(Path(output_dir) / "card_01_cover.png")
        img.save(path, "PNG")
        return path

    def generate_market(self, data: dict, charts: dict, output_dir: str) -> str:
        """卡片2 — 大盘全景"""
        img = self._create_card()
        draw = ImageDraw.Draw(img)

        # 标题
        draw.text((60, 50), "📊", font=self.fonts["title"], fill=self.colors["text"])
        draw.text((130, 55), "大盘全景", font=self.fonts["title"], fill=self.colors["gold"])

        # 指数数据
        y = 160
        for code, info in list(data.get("index_realtime", {}).items())[:3]:
            name = info["name"]
            close = info["close"]
            change = info["change_pct"]
            arrow = "▲" if change > 0 else "▼" if change < 0 else "─"
            color = self._change_color(change)

            draw.text((80, y), name, font=self.fonts["large"], fill=self.colors["text"])
            draw.text((380, y), f"{close:.2f}", font=self.fonts["large"], fill=self.colors["text"])
            draw.text((680, y), f"{arrow}{change:+.2f}%", font=self.fonts["large"], fill=color)
            y += 80

        # 情绪指标
        sentiment = data.get("sentiment", {})
        score = sentiment.get("score", 50)
        level = sentiment.get("level", "未知")
        y += 30
        draw.text((80, y), f"市场情绪: {level}", font=self.fonts["medium"], fill=self.colors["text"])
        y += 50
        self._draw_progress_bar(draw, (80, y, 600, 24), score, 100, self.colors["gold"])
        draw.text((700, y - 5), f"{score}分", font=self.fonts["medium"], fill=self.colors["gold"])

        # 嵌入K线图
        kline_path = charts.get("index_kline")
        if kline_path:
            y += 70
            self._draw_card_panel(img, (40, y, 1040, y + 500))
            img = self._embed_chart(img, kline_path, (50, y + 10, 980, 480))
            draw = ImageDraw.Draw(img)

        self._draw_watermark(draw)

        path = str(Path(output_dir) / "card_02_market.png")
        img.save(path, "PNG")
        return path

    def generate_sectors(self, data: dict, charts: dict, output_dir: str) -> str:
        """卡片3 — 板块热点"""
        img = self._create_card()
        draw = ImageDraw.Draw(img)

        # 标题
        draw.text((60, 50), "🔥", font=self.fonts["title"], fill=self.colors["text"])
        draw.text((130, 55), "板块热点", font=self.fonts["title"], fill=self.colors["gold"])

        # 资金抢筹
        y = 160
        draw.text((80, y), "资金抢筹 Top5", font=self.fonts["large"], fill=self.colors["up"])
        y += 60
        for i, s in enumerate(data.get("sector_top_inflow", [])[:5]):
            prefix = "🔥" if i < 3 else "👀"
            name = s["name"]
            flow = s.get("flow", "")
            draw.text((80, y), f"{prefix} {name}", font=self.fonts["medium"], fill=self.colors["text"])
            draw.text((700, y), f"+{flow}", font=self.fonts["medium"], fill=self.colors["up"])
            y += 50

        # 资金出逃
        y += 20
        draw.text((80, y), "资金出逃 Top5", font=self.fonts["large"], fill=self.colors["down"])
        y += 60
        for i, s in enumerate(data.get("sector_top_outflow", [])[:5]):
            name = s["name"]
            flow = s.get("flow", "")
            draw.text((80, y), f"💨 {name}", font=self.fonts["medium"], fill=self.colors["text"])
            draw.text((700, y), f"{flow}", font=self.fonts["medium"], fill=self.colors["down"])
            y += 50

        # 嵌入热力图或资金流向图
        chart_path = charts.get("sector_heatmap") or charts.get("fund_flow")
        if chart_path:
            y += 20
            self._draw_card_panel(img, (40, y, 1040, min(y + 380, 1370)))
            img = self._embed_chart(img, chart_path, (50, y + 10, 980, min(360, 1360 - y)))
            draw = ImageDraw.Draw(img)

        self._draw_watermark(draw)

        path = str(Path(output_dir) / "card_03_sectors.png")
        img.save(path, "PNG")
        return path

    def generate_portfolio(self, data: dict, charts: dict, output_dir: str) -> str:
        """卡片4 — 我的战绩"""
        img = self._create_card()
        draw = ImageDraw.Draw(img)

        # 标题
        draw.text((60, 50), "💰", font=self.fonts["title"], fill=self.colors["text"])
        draw.text((130, 55), "我的战绩", font=self.fonts["title"], fill=self.colors["gold"])

        real = data.get("portfolio_real", {})
        cash = real.get("cash", 100)
        total = real.get("total_assets", 100)
        total_ret = real.get("total_return", 0)
        total_pct = real.get("total_return_pct", 0)

        # 账户数据面板
        self._draw_card_panel(img, (60, 150, 1020, 400))
        draw = ImageDraw.Draw(img)

        ret_color = self._change_color(total_ret)

        draw.text((100, 170), "本金", font=self.fonts["medium"], fill=self.colors["text_dim"])
        draw.text((100, 210), "100.00元", font=self.fonts["large"], fill=self.colors["text"])

        draw.text((400, 170), "总资产", font=self.fonts["medium"], fill=self.colors["text_dim"])
        draw.text((400, 210), f"{total:.2f}元", font=self.fonts["large"], fill=self.colors["text"])

        draw.text((700, 170), "累计收益", font=self.fonts["medium"], fill=self.colors["text_dim"])
        draw.text((700, 210), f"{total_pct:+.2f}%", font=self.fonts["large"], fill=ret_color)

        draw.text((100, 310), f"可用现金: {cash:.2f}元", font=self.fonts["medium"], fill=self.colors["text_dim"])

        # 持仓列表
        positions = real.get("positions", [])
        y = 430
        if positions:
            draw.text((80, y), "当前持仓", font=self.fonts["large"], fill=self.colors["text"])
            y += 60
            for p in positions:
                self._draw_card_panel(img, (60, y, 1020, y + 100))
                draw = ImageDraw.Draw(img)
                pnl_color = self._change_color(p.get("pnl_pct", 0))
                draw.text((100, y + 10), f"{p['name']}", font=self.fonts["large"], fill=self.colors["text"])
                draw.text((100, y + 55), f"{p['qty']}张  成本{p['cost']:.2f}", font=self.fonts["small"], fill=self.colors["text_dim"])
                draw.text((700, y + 10), f"{p['price']:.2f}", font=self.fonts["large"], fill=pnl_color)
                draw.text((700, y + 55), f"{p['pnl_pct']:+.2f}%", font=self.fonts["medium"], fill=pnl_color)
                y += 120
        else:
            self._draw_card_panel(img, (60, y, 1020, y + 100))
            draw = ImageDraw.Draw(img)
            self._center_text(draw, y + 30, "🔍 空仓观望中", self.fonts["large"], self.colors["text_dim"])
            y += 120

        # 嵌入净值曲线
        curve_path = charts.get("equity_curve")
        if curve_path:
            y += 20
            chart_h = min(400, 1370 - y)
            if chart_h > 100:
                self._draw_card_panel(img, (40, y, 1040, y + chart_h))
                img = self._embed_chart(img, curve_path, (50, y + 10, 980, chart_h - 20))
                draw = ImageDraw.Draw(img)

        self._draw_watermark(draw)

        path = str(Path(output_dir) / "card_04_portfolio.png")
        img.save(path, "PNG")
        return path

    def generate_trades(self, data: dict, output_dir: str) -> str:
        """卡片5 — 今日操作"""
        img = self._create_card()
        draw = ImageDraw.Draw(img)

        # 标题
        draw.text((60, 50), "⚡", font=self.fonts["title"], fill=self.colors["text"])
        draw.text((130, 55), "今日操作", font=self.fonts["title"], fill=self.colors["gold"])

        trades = data.get("trades_today", [])
        y = 180

        if trades:
            for t in trades:
                action = t.get("action", "buy")
                is_buy = action == "buy"
                icon = "🟢 买入" if is_buy else "🔴 卖出"
                color = self.colors["up"] if is_buy else self.colors["down"]

                self._draw_card_panel(img, (60, y, 1020, y + 200))
                draw = ImageDraw.Draw(img)
                draw.text((100, y + 15), icon, font=self.fonts["large"], fill=color)
                draw.text((100, y + 70), f"{t.get('name', '')} ({t.get('code', '')})", font=self.fonts["medium"], fill=self.colors["text"])
                draw.text((100, y + 110), f"{t.get('quantity', 0)}张 × {t.get('price', 0):.2f}元", font=self.fonts["medium"], fill=self.colors["text"])
                reason = t.get("reason", "")
                if reason:
                    draw.text((100, y + 150), f"理由: {reason}", font=self.fonts["small"], fill=self.colors["text_dim"])
                y += 230
        else:
            # 空仓状态
            self._draw_card_panel(img, (60, y, 1020, y + 200))
            draw = ImageDraw.Draw(img)
            self._center_text(draw, y + 40, "🔍 今日空仓观望", self.fonts["title"], self.colors["text_dim"])
            self._center_text(draw, y + 120, "市场偏弱，等待更好的入场时机", self.fonts["medium"], self.colors["text_dim"])
            y += 230

        # 明日计划
        y += 30
        strategy = data.get("strategy", {})
        suggestions = strategy.get("suggestions", [])
        if suggestions:
            draw.text((80, y), "📋 明日计划", font=self.fonts["large"], fill=self.colors["gold"])
            y += 60
            for s in suggestions[:3]:
                action = s.get("action", "")
                reason = s.get("reason", "")
                target = s.get("target", "")
                text = f"• {action}"
                if target:
                    text += f" → {target}"
                draw.text((100, y), text, font=self.fonts["medium"], fill=self.colors["text"])
                y += 40
                if reason:
                    draw.text((120, y), reason, font=self.fonts["small"], fill=self.colors["text_dim"])
                    y += 40

        self._draw_watermark(draw)

        path = str(Path(output_dir) / "card_05_trades.png")
        img.save(path, "PNG")
        return path

    def generate_ai_says(self, data: dict, output_dir: str) -> str:
        """卡片6 — AI有话说"""
        img = self._create_card()
        draw = ImageDraw.Draw(img)

        # 标题
        draw.text((60, 50), "🤖", font=self.fonts["title"], fill=self.colors["text"])
        draw.text((130, 55), "AI有话说", font=self.fonts["title"], fill=self.colors["gold"])

        # 日记内容面板
        diary = data.get("ai_diary", "今天没什么特别想说的。")
        self._draw_card_panel(img, (60, 160, 1020, 900))
        draw = ImageDraw.Draw(img)

        # 引号装饰
        draw.text((80, 170), """, font=self.fonts["hero"], fill=self.colors["gold"])

        # 分行绘制日记内容
        y = 280
        max_chars_per_line = 22
        lines = []
        for paragraph in diary.split("\n"):
            paragraph = paragraph.strip()
            if not paragraph:
                lines.append("")
                continue
            while len(paragraph) > max_chars_per_line:
                lines.append(paragraph[:max_chars_per_line])
                paragraph = paragraph[max_chars_per_line:]
            lines.append(paragraph)

        for line in lines[:16]:
            if line == "":
                y += 20
                continue
            draw.text((120, y), line, font=self.fonts["medium"], fill=self.colors["text"])
            y += 45

        # 闭合引号
        draw.text((880, min(y, 830)), """, font=self.fonts["hero"], fill=self.colors["gold"])

        # 信心指数
        strategy = data.get("strategy", {})
        confidence = strategy.get("confidence", 50)
        view = strategy.get("view", "观望")
        y = 950
        draw.text((80, y), "信心指数", font=self.fonts["large"], fill=self.colors["text"])
        y += 55
        bar_color = self.colors["up"] if confidence >= 60 else self.colors["gold"] if confidence >= 40 else self.colors["down"]
        self._draw_progress_bar(draw, (80, y, 700, 28), confidence, 100, bar_color)
        draw.text((800, y - 5), f"{confidence}/100", font=self.fonts["large"], fill=bar_color)

        y += 60
        draw.text((80, y), f"今日观点: {view}", font=self.fonts["medium"], fill=self.colors["text"])

        self._draw_watermark(draw)

        path = str(Path(output_dir) / "card_06_ai_says.png")
        img.save(path, "PNG")
        return path

    def generate_all(self, report_data: dict, charts: dict, output_dir: str) -> list:
        """一次性生成全部6张卡片

        Args:
            report_data: 报告数据（从brief.json或daily_run汇总而来）
            charts: {chart_name: file_path} 图表路径字典
            output_dir: 输出目录

        Returns:
            list: 6张卡片的文件路径
        """
        Path(output_dir).mkdir(parents=True, exist_ok=True)

        paths = []
        paths.append(self.generate_cover(report_data, output_dir))
        paths.append(self.generate_market(report_data, charts, output_dir))
        paths.append(self.generate_sectors(report_data, charts, output_dir))
        paths.append(self.generate_portfolio(report_data, charts, output_dir))
        paths.append(self.generate_trades(report_data, output_dir))
        paths.append(self.generate_ai_says(report_data, output_dir))

        return paths
```

- [ ] **Step 4: 运行测试验证通过**

Run: `python3 tests/test_card_generator.py`
Expected:
```
✅ test_card_generator_init passed
✅ test_generate_cover passed
✅ test_generate_all_creates_6_cards passed

全部测试通过!
```

- [ ] **Step 5: 提交**

```bash
git add src/reporter/card_generator.py tests/test_card_generator.py
git commit -m "feat: 实现贴图生成器（6张社交媒体卡片）"
```

---

### Task 3: 盘前分析模块

**Files:**
- Create: `src/analyzer/morning_plan.py`

- [ ] **Step 1: 实现盘前分析**

创建 `src/analyzer/morning_plan.py`：

```python
"""盘前分析 — 生成今日操盘计划"""

import sys
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from config import get_day_number


def generate_morning_plan(market_data: dict, analysis: dict,
                          stock_data: dict, portfolio: dict) -> str:
    """生成盘前操盘计划（终端输出文本）

    Args:
        market_data: 上一交易日的市场数据
        analysis: 分析结果
        stock_data: 标的数据（ETF、可转债）
        portfolio: 账户持仓

    Returns:
        格式化的终端输出文本
    """
    day = get_day_number()
    date_str = datetime.now().strftime("%Y-%m-%d")
    weekdays = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
    weekday = weekdays[datetime.now().weekday()]

    market_trend = analysis.get("market_trend", {})
    sentiment = analysis.get("sentiment", {})
    strategy = analysis.get("strategy", {})
    sector = analysis.get("sector_industry", {})
    real = portfolio.get("real", {})

    lines = []
    lines.append("═" * 50)
    lines.append(f"  AI操盘手 · 盘前计划 · Day {day}")
    lines.append(f"  {date_str} {weekday}")
    lines.append("═" * 50)

    # 昨日回顾
    lines.append("\n【昨日回顾】")
    index_realtime = market_data.get("index_realtime", {})
    for code, info in list(index_realtime.items())[:3]:
        change = info.get("change_pct", 0)
        arrow = "▲" if change > 0 else "▼" if change < 0 else "─"
        lines.append(f"  {info['name']} {info['close']:.2f} {arrow}{change:+.2f}%")
    lines.append(f"  情绪: {sentiment.get('level', '未知')}({sentiment.get('score', '?')}分)"
                 f"  趋势: {market_trend.get('trend', '未知')}")

    # 今日关注板块
    lines.append("\n【今日关注】")
    top_inflow = sector.get("top_inflow", [])[:3]
    if top_inflow:
        hot_names = "、".join(s["name"] for s in top_inflow)
        lines.append(f"  热门板块: {hot_names}")
    top_outflow = sector.get("top_outflow", [])[:3]
    if top_outflow:
        cold_names = "、".join(s["name"] for s in top_outflow)
        lines.append(f"  回避板块: {cold_names}")

    # 操盘计划
    lines.append("\n【操盘计划】")
    suggestions = strategy.get("suggestions", [])
    if suggestions:
        for i, s in enumerate(suggestions, 1):
            icon = "⏳" if "观望" in s.get("action", "") else "🎯" if "建仓" in s.get("action", "") else "⚠️"
            text = s["action"]
            if "target" in s:
                text += f" → {s['target']}"
            lines.append(f"  {i}. {icon} {text}")
            lines.append(f"     {s.get('reason', '')}")
    else:
        lines.append("  1. ⏳ 观望为主，等待信号")

    # 低价可转债参考
    cheap_bonds = stock_data.get("cheap_bonds")
    if cheap_bonds is not None and not cheap_bonds.empty and len(cheap_bonds) > 0:
        lines.append("\n【低价可转债参考】(100元以内可买)")
        price_col = None
        name_col = None
        code_col = None
        for col in cheap_bonds.columns:
            if "价格" in col or "现价" in col or "收盘" in col:
                price_col = col
            if "转债名称" in col or "债券名称" in col:
                name_col = col
            if "转债代码" in col or "债券代码" in col:
                code_col = col
        if price_col and name_col:
            for _, row in cheap_bonds.head(5).iterrows():
                code = row[code_col] if code_col else "?"
                name = row[name_col]
                price = row[price_col]
                lines.append(f"  {code} {name}  ¥{price:.2f}")

    # 账户状态
    lines.append("\n【账户状态】")
    lines.append(f"  实盘: {real.get('total_assets', 100):.2f}元"
                 f" (收益{real.get('total_return_pct', 0):+.2f}%)")
    positions = real.get("positions", [])
    if positions:
        for p in positions:
            pnl = (p["current_price"] - p["avg_cost"]) / p["avg_cost"] * 100
            lines.append(f"    {p['name']} {p['quantity']}张 {pnl:+.1f}%")
    else:
        lines.append("  持仓: 空仓")

    lines.append("\n" + "═" * 50)

    return "\n".join(lines)
```

- [ ] **Step 2: 验证模块可导入**

Run: `python3 -c "from src.analyzer.morning_plan import generate_morning_plan; print('OK')"`
Expected: `OK`

- [ ] **Step 3: 提交**

```bash
git add src/analyzer/morning_plan.py
git commit -m "feat: 实现盘前分析模块"
```

---

### Task 4: 盘中监控模块

**Files:**
- Create: `src/analyzer/monitor.py`

- [ ] **Step 1: 实现盘中监控**

创建 `src/analyzer/monitor.py`：

```python
"""盘中监控 — 实时行情检查与买卖建议"""

import sys
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from config import STRATEGY, get_day_number


def check_market_now(market_data: dict, portfolio: dict,
                     stock_data: dict = None) -> str:
    """盘中检查，生成实时建议

    Args:
        market_data: 实时市场数据（不使用缓存）
        portfolio: 当前持仓
        stock_data: 标的数据

    Returns:
        格式化的终端输出
    """
    now = datetime.now()
    time_str = now.strftime("%H:%M:%S")
    day = get_day_number()

    real = portfolio.get("real", {})
    positions = real.get("positions", [])

    lines = []
    lines.append("═" * 50)
    lines.append(f"  AI操盘手 · 盘中监控 · {time_str}")
    lines.append(f"  Day {day}")
    lines.append("═" * 50)

    # 大盘实时
    lines.append("\n【大盘实时】")
    index_realtime = market_data.get("index_realtime", {})
    for code, info in list(index_realtime.items())[:3]:
        change = info.get("change_pct", 0)
        arrow = "▲" if change > 0 else "▼" if change < 0 else "─"
        lines.append(f"  {info['name']} {info['close']:.2f} {arrow}{change:+.2f}%")

    # 持仓监控
    lines.append("\n【持仓监控】")
    signals = []
    if positions:
        for p in positions:
            pnl_pct = (p["current_price"] - p["avg_cost"]) / p["avg_cost"] * 100 if p["avg_cost"] else 0
            status = "正常"
            if pnl_pct <= STRATEGY["stop_loss"] * 100:
                status = "⚠️ 触及止损线"
                signals.append({
                    "type": "sell",
                    "icon": "🔴",
                    "text": f"建议止损 {p['name']}，亏损{pnl_pct:.1f}%",
                })
            elif pnl_pct >= STRATEGY["take_profit"] * 100:
                status = "🎉 达到止盈线"
                signals.append({
                    "type": "sell",
                    "icon": "🟡",
                    "text": f"建议止盈 {p['name']}，盈利{pnl_pct:.1f}%",
                })
            lines.append(f"  {p['name']} 现价{p['current_price']:.2f} {pnl_pct:+.1f}% {status}")
    else:
        lines.append("  空仓")

    # 信号汇总
    lines.append("\n【信号】")
    if signals:
        for s in signals:
            lines.append(f"  {s['icon']} {s['text']}")
    else:
        lines.append("  ✅ 暂无操作信号，继续持有/观望")

    lines.append("\n" + "═" * 50)
    return "\n".join(lines)
```

- [ ] **Step 2: 验证模块可导入**

Run: `python3 -c "from src.analyzer.monitor import check_market_now; print('OK')"`
Expected: `OK`

- [ ] **Step 3: 提交**

```bash
git add src/analyzer/monitor.py
git commit -m "feat: 实现盘中监控模块"
```

---

### Task 5: 统一入口 trader.py

**Files:**
- Create: `scripts/trader.py`

- [ ] **Step 1: 实现统一入口**

创建 `scripts/trader.py`：

```python
#!/usr/bin/env python3
"""AI操盘手 — 统一入口

根据当前时间自动选择模式：
  < 9:25   → 盘前分析
  9:25~15:05 → 盘中监控
  >= 15:05 → 盘后复盘+贴图

也可手动指定模式：
  python3 scripts/trader.py morning
  python3 scripts/trader.py monitor
  python3 scripts/trader.py recap
"""

import sys
import argparse
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent.parent))

from config import DB_PATH


def _detect_mode() -> str:
    """根据当前时间判断运行模式"""
    now = datetime.now()
    hour, minute = now.hour, now.minute
    time_val = hour * 60 + minute  # 转为分钟数

    if time_val < 9 * 60 + 25:
        return "morning"
    elif time_val < 15 * 60 + 5:
        return "monitor"
    else:
        return "recap"


def _is_trading_day() -> bool:
    """简单判断是否为交易日（周一~周五）"""
    return datetime.now().weekday() < 5


def run_morning():
    """盘前分析"""
    from src.fetcher.market_data import fetch_all_market_data, fetch_index_realtime
    from src.fetcher.stock_data import fetch_all_stock_data
    from src.analyzer.market_analyzer import analyze_market_trend, analyze_market_sentiment
    from src.analyzer.sector_analyzer import analyze_hot_sectors
    from src.analyzer.strategy import generate_signals
    from src.analyzer.morning_plan import generate_morning_plan
    from src.portfolio.manager import get_account_summary

    print("☀️ 盘前分析模式\n")

    # 获取数据（会使用昨日缓存或重新获取）
    market_data = fetch_all_market_data()
    stock_data = fetch_all_stock_data()

    # 分析
    index_daily = market_data.get("index_daily", {})
    market_trend = {}
    if "sh000001" in index_daily:
        market_trend = analyze_market_trend(index_daily["sh000001"])
    sentiment = analyze_market_sentiment(market_data.get("sentiment", {}))
    sector_industry = analyze_hot_sectors(market_data.get("sector_industry"))

    # 持仓
    portfolio = {"real": {}, "paper": {}}
    if DB_PATH.exists():
        portfolio["real"] = get_account_summary(1)
        portfolio["paper"] = get_account_summary(2)

    strategy = generate_signals(market_trend, sentiment, sector_industry,
                                portfolio.get("real"))

    analysis = {
        "market_trend": market_trend,
        "sentiment": sentiment,
        "sector_industry": sector_industry,
        "strategy": strategy,
    }

    plan = generate_morning_plan(market_data, analysis, stock_data, portfolio)
    print(plan)


def run_monitor():
    """盘中监控"""
    from src.fetcher.market_data import fetch_index_realtime
    from src.analyzer.monitor import check_market_now
    from src.portfolio.manager import get_account_summary

    print("📡 盘中监控模式\n")

    # 获取实时数据（清除缓存以获取最新）
    # 直接调用实时接口
    import akshare as ak
    import time
    from config import INDEXES, AKSHARE

    time.sleep(AKSHARE["request_interval"])
    df = ak.stock_zh_index_spot_sina()
    index_realtime = {}
    if df is not None and not df.empty:
        for code, name in INDEXES.items():
            row = df[df["代码"] == code]
            if row.empty:
                continue
            row = row.iloc[0]
            index_realtime[code] = {
                "name": name,
                "close": float(row.get("最新价", 0)),
                "change_pct": float(row.get("涨跌幅", 0)),
            }

    market_data = {"index_realtime": index_realtime}

    # 持仓
    portfolio = {"real": {}}
    if DB_PATH.exists():
        portfolio["real"] = get_account_summary(1)

    result = check_market_now(market_data, portfolio)
    print(result)


def run_recap():
    """盘后复盘+贴图"""
    from scripts.daily_run import run_daily

    print("🌙 盘后复盘模式\n")
    run_daily()


def main():
    parser = argparse.ArgumentParser(description="AI操盘手 — 统一入口")
    parser.add_argument("mode", nargs="?", default=None,
                        choices=["morning", "monitor", "recap"],
                        help="运行模式（留空自动判断）")
    parser.add_argument("--force", action="store_true",
                        help="非交易日强制运行")
    args = parser.parse_args()

    # 判断模式
    mode = args.mode or _detect_mode()

    # 交易日检查
    if not _is_trading_day() and not args.force:
        print("📅 今日休市（非交易日）")
        print("   如需强制运行: python3 scripts/trader.py --force")
        print(f"   或指定模式: python3 scripts/trader.py {mode} --force")
        return

    if mode == "morning":
        run_morning()
    elif mode == "monitor":
        run_monitor()
    elif mode == "recap":
        run_recap()


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: 验证脚本可运行**

Run: `python3 scripts/trader.py --help`
Expected: 显示帮助信息，包含 morning/monitor/recap 三个模式

- [ ] **Step 3: 提交**

```bash
git add scripts/trader.py
git commit -m "feat: 统一入口trader.py，自动判断盘前/盘中/盘后模式"
```

---

### Task 6: 集成贴图生成到盘后流程

**Files:**
- Modify: `scripts/daily_run.py:24,100-137`

- [ ] **Step 1: 在 daily_run.py 中添加贴图生成步骤**

修改 `scripts/daily_run.py`：

1) 将阶段总数从5改为6（第24行附近）：

把所有 `阶段X/5` 改为 `阶段X/6`：
- `【阶段1/5】` → `【阶段1/6】`
- `【阶段2/5】` → `【阶段2/6】`
- `【阶段3/5】` → `【阶段3/6】`
- `【阶段4/5】` → `【阶段4/6】`
- `【阶段5/5】` → `【阶段5/6】`

2) 在阶段5之后（第119行 `xhs_slides.json` 保存后），插入阶段6：

```python
    # === 阶段6: 生成贴图 ===
    print("\n【阶段6/6】生成贴图...")
    from src.reporter.card_generator import CardGenerator

    cards_dir = report_dir / "cards"
    card_gen = CardGenerator()

    # 计算今日盈亏（需要昨日数据对比）
    from src.portfolio.tracker import get_nav_history
    recent_nav = get_nav_history(1, 2) if DB_PATH.exists() else []
    if len(recent_nav) >= 2:
        daily_return = recent_nav[-1]["total_return"] - recent_nav[-2]["total_return"]
        daily_return_pct = daily_return / max(real.get("initial_capital", 100), 1) * 100
    else:
        daily_return = real.get("total_return", 0)
        daily_return_pct = real.get("total_return_pct", 0)

    weekdays = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]

    card_data = {
        "date_str": date_str,
        "day_number": get_day_number(),
        "weekday": weekdays[datetime.strptime(date_str, "%Y-%m-%d").weekday()],
        "daily_return": daily_return,
        "daily_return_pct": daily_return_pct,
        "total_return_pct": real.get("total_return_pct", 0),
        "total_assets": real.get("total_assets", 100),
        "index_realtime": market_data.get("index_realtime", {}),
        "sentiment": sentiment,
        "market_trend": market_trend,
        "sector_top_inflow": [
            {"name": s["name"], "flow": s.get("net_flow_display", ""), "change": s.get("change_pct", 0)}
            for s in sector_industry.get("top_inflow", [])[:5]
        ],
        "sector_top_outflow": [
            {"name": s["name"], "flow": s.get("net_flow_display", ""), "change": s.get("change_pct", 0)}
            for s in sector_industry.get("top_outflow", [])[:5]
        ],
        "portfolio_real": {
            "cash": real.get("cash", 0),
            "total_assets": real.get("total_assets", 100),
            "total_return": real.get("total_return", 0),
            "total_return_pct": real.get("total_return_pct", 0),
            "positions": [
                {"name": p["name"], "code": p["code"], "qty": p["quantity"],
                 "cost": p["avg_cost"], "price": p["current_price"],
                 "pnl_pct": round((p["current_price"] - p["avg_cost"]) / p["avg_cost"] * 100, 2) if p["avg_cost"] else 0}
                for p in real.get("positions", [])
            ],
        },
        "trades_today": [],  # 从交易记录中筛选今日交易
        "strategy": {
            "view": strategy.get("overall_view", "观望"),
            "confidence": strategy.get("confidence", 50),
            "suggestions": strategy.get("suggestions", []),
        },
        "ai_diary": ai_diary,
    }

    # 获取今日交易记录
    if DB_PATH.exists():
        from src.portfolio.manager import get_trade_history
        all_trades = get_trade_history(1, 1)
        card_data["trades_today"] = [
            t for t in all_trades if t.get("trade_date") == date_str
        ]

    card_paths = card_gen.generate_all(card_data, charts, str(cards_dir))
    print(f"  生成了 {len(card_paths)} 张贴图")
```

3) 更新完成输出信息（替换原来的"后续操作"部分）：

将第126-138行的完成输出替换为：

```python
    # === 完成 ===
    report_path = report_dir / "daily_report.md"
    print("\n" + "=" * 60)
    print("  运行完成!")
    print("=" * 60)
    print(f"  日报: {report_path}")
    print(f"  图表: {report_dir / 'charts'}")
    print(f"  小红书: {report_dir / 'xhs_slides.json'}")
    print()
    print(f"  ✅ 贴图已生成，共{len(card_paths)}张:")
    print(f"     {cards_dir}/")
    for cp in card_paths:
        print(f"     - {Path(cp).name}")
    print()
    print("  👉 直接复制图片发小红书+公众号即可")
    print("=" * 60)
```

4) 在返回字典中添加 card_paths：

```python
    return {
        "report_path": str(report_path),
        "brief_path": str(brief_path),
        "charts": charts,
        "card_paths": card_paths,
        "xhs_slides": xhs_slides,
        "analysis": analysis,
        "portfolio": portfolio,
    }
```

- [ ] **Step 2: 验证 daily_run.py 语法正确**

Run: `python3 -c "import scripts.daily_run; print('语法OK')"`
Expected: `语法OK`（或导入成功）

- [ ] **Step 3: 提交**

```bash
git add scripts/daily_run.py
git commit -m "feat: 盘后流程增加贴图生成步骤（阶段6/6）"
```

---

### Task 7: 端到端验证

**Files:** 无新文件

- [ ] **Step 1: 运行贴图测试**

Run: `python3 tests/test_card_generator.py`
Expected: 全部3个测试通过

- [ ] **Step 2: 测试 trader.py help**

Run: `python3 scripts/trader.py --help`
Expected: 显示三种模式说明

- [ ] **Step 3: 测试盘后模式生成贴图（使用 --force 跳过交易日检查）**

Run: `python3 scripts/trader.py recap --force`
Expected:
- 6个阶段依次执行
- 最后输出"贴图已生成，共6张"
- `output/reports/{今天日期}/cards/` 下有6个PNG文件

- [ ] **Step 4: 检查生成的贴图文件**

Run: `ls -la output/reports/$(date +%Y-%m-%d)/cards/`
Expected: 6个PNG文件，每个约几百KB到1MB

- [ ] **Step 5: 用 Python 验证图片尺寸**

Run: `python3 -c "from PIL import Image; import glob; [print(f'{p}: {Image.open(p).size}') for p in sorted(glob.glob('output/reports/*/cards/*.png'))]"`
Expected: 每张图片尺寸都是 (1080, 1440)

- [ ] **Step 6: 最终提交**

```bash
git add -A
git commit -m "feat: AI炒股日记v2 — 操盘手+贴图系统完成"
```
