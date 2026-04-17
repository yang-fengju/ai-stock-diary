"""贴图生成器 - 生成6张社交媒体卡片（1080x1440 深色渐变风格）"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from PIL import Image, ImageDraw, ImageFont

from config import CARD


class CardGenerator:
    """社交媒体贴图生成器，生成6张深色渐变风格卡片"""

    def __init__(self):
        self.width = CARD["width"]
        self.height = CARD["height"]
        self.colors = CARD["colors"]
        self.watermark_text = CARD["watermark"]

        # 字体路径
        font_cfg = CARD["fonts"]
        regular_path = font_cfg["regular"]
        bold_path = font_cfg["bold"]
        black_path = font_cfg.get("black", bold_path)
        fi = font_cfg["font_index"]

        # 加载多个字号
        self.fonts = {}
        sizes = {
            "tiny": 20,
            "small": 24,
            "regular": 28,
            "medium": 32,
            "large": 42,
            "title": 56,
            "hero": 100,
        }
        for name, size in sizes.items():
            try:
                if name in ("title", "hero"):
                    self.fonts[name] = ImageFont.truetype(black_path, size, index=fi)
                elif name in ("medium", "large"):
                    self.fonts[name] = ImageFont.truetype(bold_path, size, index=fi)
                else:
                    self.fonts[name] = ImageFont.truetype(regular_path, size, index=fi)
            except (IOError, OSError):
                self.fonts[name] = ImageFont.load_default()

    # ---------------------------------------------------------------
    # 基础绘图方法
    # ---------------------------------------------------------------

    def _create_card(self) -> Image.Image:
        """创建深色渐变背景图（RGB），上半 bg_start→bg_mid，下半 bg_mid→bg_end"""
        img = Image.new("RGB", (self.width, self.height))
        pixels = img.load()

        c_start = self.colors["bg_start"]
        c_mid = self.colors["bg_mid"]
        c_end = self.colors["bg_end"]
        mid_y = self.height // 2

        for y in range(self.height):
            if y < mid_y:
                t = y / mid_y
                r = int(c_start[0] + (c_mid[0] - c_start[0]) * t)
                g = int(c_start[1] + (c_mid[1] - c_start[1]) * t)
                b = int(c_start[2] + (c_mid[2] - c_start[2]) * t)
            else:
                t = (y - mid_y) / (self.height - mid_y)
                r = int(c_mid[0] + (c_end[0] - c_mid[0]) * t)
                g = int(c_mid[1] + (c_end[1] - c_mid[1]) * t)
                b = int(c_mid[2] + (c_end[2] - c_mid[2]) * t)
            for x in range(self.width):
                pixels[x, y] = (r, g, b)

        return img

    def _draw_rounded_rect(self, draw: ImageDraw.ImageDraw, xy, radius: int, fill):
        """用矩形+pieslice绘制圆角矩形"""
        x0, y0, x1, y1 = xy
        # 中心矩形
        draw.rectangle([x0 + radius, y0, x1 - radius, y1], fill=fill)
        draw.rectangle([x0, y0 + radius, x1, y1 - radius], fill=fill)
        # 四角圆弧
        draw.pieslice([x0, y0, x0 + 2 * radius, y0 + 2 * radius], 180, 270, fill=fill)
        draw.pieslice([x1 - 2 * radius, y0, x1, y0 + 2 * radius], 270, 360, fill=fill)
        draw.pieslice([x0, y1 - 2 * radius, x0 + 2 * radius, y1], 90, 180, fill=fill)
        draw.pieslice([x1 - 2 * radius, y1 - 2 * radius, x1, y1], 0, 90, fill=fill)

    def _draw_card_panel(self, img: Image.Image, xy, radius: int = 20):
        """在图上叠加半透明白色圆角面板（RGBA overlay 合成后转回 RGB）"""
        card_bg = self.colors["card_bg"]  # (255, 255, 255, 20)
        overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        draw_ov = ImageDraw.Draw(overlay)
        self._draw_rounded_rect(draw_ov, xy, radius, fill=card_bg)
        # 将 RGB 主图转 RGBA 合成后再转回 RGB
        base = img.convert("RGBA")
        base = Image.alpha_composite(base, overlay)
        result = base.convert("RGB")
        # 将合成结果写回 img（in-place 更新像素）
        img.paste(result)

    def _draw_progress_bar(self, draw: ImageDraw.ImageDraw, xy, value: float,
                           max_val: float, color):
        """绘制进度条（圆角背景 + 彩色填充）"""
        x0, y0, x1, y1 = xy
        radius = (y1 - y0) // 2
        # 灰色背景
        self._draw_rounded_rect(draw, (x0, y0, x1, y1), radius, fill=(60, 60, 80))
        # 填充部分
        ratio = max(0.0, min(1.0, value / max_val if max_val else 0))
        fill_x = x0 + int((x1 - x0) * ratio)
        if fill_x > x0 + radius * 2:
            self._draw_rounded_rect(draw, (x0, y0, fill_x, y1), radius, fill=color)

    def _draw_watermark(self, draw: ImageDraw.ImageDraw):
        """底部水印文字 + 分隔线"""
        margin = 40
        line_y = self.height - 70
        draw.line([(margin, line_y), (self.width - margin, line_y)],
                  fill=(80, 80, 100), width=1)
        self._center_text(draw, line_y + 10, self.watermark_text,
                          self.fonts["tiny"], fill=self.colors["text_dim"])

    def _embed_chart(self, img: Image.Image, chart_path: str, area: tuple):
        """将 matplotlib 图表嵌入到卡片指定区域（跳过不存在的图）"""
        if not chart_path:
            return
        p = Path(chart_path)
        if not p.exists():
            return
        x0, y0, x1, y1 = area
        w = x1 - x0
        h = y1 - y0
        chart_img = Image.open(p).convert("RGBA").resize((w, h), Image.LANCZOS)
        # 圆角蒙版
        mask = Image.new("L", (w, h), 0)
        mask_draw = ImageDraw.Draw(mask)
        radius = 16
        mask_draw.rounded_rectangle([0, 0, w - 1, h - 1], radius=radius, fill=255)
        img.paste(chart_img.convert("RGB"), (x0, y0), mask=mask)

    def _center_text(self, draw: ImageDraw.ImageDraw, y: int, text: str,
                     font: ImageFont.FreeTypeFont, fill):
        """水平居中绘制文字"""
        bbox = draw.textbbox((0, 0), text, font=font)
        text_w = bbox[2] - bbox[0]
        x = (self.width - text_w) // 2
        draw.text((x, y), text, font=font, fill=fill)

    def _change_color(self, value: float):
        """根据值正负返回 up(红)/down(绿)/text(白) 颜色"""
        if value > 0:
            return self.colors["up"]
        elif value < 0:
            return self.colors["down"]
        else:
            return self.colors["text"]

    # ---------------------------------------------------------------
    # 6张卡片
    # ---------------------------------------------------------------

    def generate_cover(self, data: dict, output_dir: str) -> str:
        """封面卡：Day N + 今日盈亏大数字 + 累计收益 + slogan"""
        img = self._create_card()
        draw = ImageDraw.Draw(img)

        day = data.get("day_number", 1)
        date_str = data.get("date_str", "")
        weekday = data.get("weekday", "")
        daily_pct = data.get("daily_return_pct", 0.0)
        total_pct = data.get("total_return_pct", 0.0)
        total_assets = data.get("total_assets", 100.0)

        # 顶部日期标签
        top_text = f"{date_str}  {weekday}"
        self._center_text(draw, 80, top_text, self.fonts["small"],
                          fill=self.colors["text_dim"])

        # 金色大标题 "AI炒股日记"
        self._center_text(draw, 160, "AI炒股日记", self.fonts["title"],
                          fill=self.colors["gold"])

        # Day N
        self._center_text(draw, 240, f"Day {day}", self.fonts["large"],
                          fill=self.colors["text_dim"])

        # 分隔线
        draw.line([(120, 330), (self.width - 120, 330)],
                  fill=self.colors["gold"], width=2)

        # 今日盈亏大数字
        sign = "+" if daily_pct >= 0 else ""
        hero_text = f"{sign}{daily_pct:.2f}%"
        hero_color = self._change_color(daily_pct)
        self._center_text(draw, 380, hero_text, self.fonts["hero"], fill=hero_color)

        self._center_text(draw, 510, "今日收益率", self.fonts["regular"],
                          fill=self.colors["text_dim"])

        # 面板：累计信息
        panel_xy = (80, 580, self.width - 80, 780)
        self._draw_card_panel(img, panel_xy)
        draw = ImageDraw.Draw(img)  # 重新获取draw（paste后重建）

        # 面板内容
        draw.text((120, 610), "累计收益", font=self.fonts["small"],
                  fill=self.colors["text_dim"])
        total_sign = "+" if total_pct >= 0 else ""
        draw.text((120, 650), f"{total_sign}{total_pct:.2f}%",
                  font=self.fonts["large"],
                  fill=self._change_color(total_pct))

        draw.text((600, 610), "当前总资产", font=self.fonts["small"],
                  fill=self.colors["text_dim"])
        draw.text((600, 650), f"¥{total_assets:.2f}",
                  font=self.fonts["large"], fill=self.colors["text"])

        # 起始本金说明
        draw.text((120, 730), "起始本金 ¥100.00   实盘交易中", font=self.fonts["tiny"],
                  fill=self.colors["text_dim"])

        # Slogan
        self._center_text(draw, 900, "用100元见证AI炒股的力量", self.fonts["medium"],
                          fill=self.colors["text"])
        self._center_text(draw, 960, "每日更新 · 真实记录", self.fonts["small"],
                          fill=self.colors["text_dim"])

        # 底部水印
        self._draw_watermark(draw)

        # 保存
        out_path = str(Path(output_dir) / "card_01_cover.png")
        img.save(out_path, "PNG")
        return out_path

    def generate_market(self, data: dict, charts: dict, output_dir: str) -> str:
        """大盘全景卡：三大指数涨跌 + 情绪进度条 + 嵌入K线图"""
        img = self._create_card()
        draw = ImageDraw.Draw(img)

        # 标题
        self._center_text(draw, 60, "大盘全景", self.fonts["title"],
                          fill=self.colors["gold"])
        date_str = data.get("date_str", "")
        self._center_text(draw, 140, date_str, self.fonts["small"],
                          fill=self.colors["text_dim"])

        # 三大指数
        indexes = data.get("index_realtime", {})
        y = 210
        for code, info in list(indexes.items())[:3]:
            name = info.get("name", code)
            close = info.get("close", 0.0)
            pct = info.get("change_pct", 0.0)
            color = self._change_color(pct)
            sign = "+" if pct >= 0 else ""

            panel_xy = (60, y, self.width - 60, y + 90)
            self._draw_card_panel(img, panel_xy)
            draw = ImageDraw.Draw(img)

            draw.text((100, y + 15), name, font=self.fonts["medium"],
                      fill=self.colors["text"])
            draw.text((100, y + 52), f"{close:.2f}", font=self.fonts["small"],
                      fill=self.colors["text_dim"])
            # 右侧涨跌幅
            pct_text = f"{sign}{pct:.2f}%"
            bbox = draw.textbbox((0, 0), pct_text, font=self.fonts["large"])
            px = self.width - 100 - (bbox[2] - bbox[0])
            draw.text((px, y + 22), pct_text, font=self.fonts["large"], fill=color)

            y += 110

        # 市场情绪
        sentiment = data.get("sentiment", {})
        score = sentiment.get("score", 50)
        level = sentiment.get("level", "中性")

        draw.text((60, y + 10), "市场情绪", font=self.fonts["medium"],
                  fill=self.colors["text"])
        draw.text((60, y + 55), level, font=self.fonts["small"],
                  fill=self.colors["text_dim"])

        bar_color = self._change_color(score - 50)
        self._draw_progress_bar(draw, (60, y + 90, self.width - 60, y + 120),
                                score, 100, bar_color)
        score_text = f"{score}/100"
        bbox = draw.textbbox((0, 0), score_text, font=self.fonts["small"])
        draw.text((self.width - 60 - (bbox[2] - bbox[0]), y + 125),
                  score_text, font=self.fonts["small"], fill=self.colors["text_dim"])

        y += 160

        # 市场趋势
        trend = data.get("market_trend", {}).get("trend", "震荡")
        trend_text = f"趋势判断：{trend}"
        self._center_text(draw, y, trend_text, self.fonts["regular"],
                          fill=self.colors["text_dim"])

        y += 60

        # 嵌入K线图
        chart_path = charts.get("index_kline", "")
        if chart_path:
            chart_area = (60, y, self.width - 60, y + 300)
            self._embed_chart(img, chart_path, chart_area)
            draw = ImageDraw.Draw(img)

        # 水印
        self._draw_watermark(draw)

        out_path = str(Path(output_dir) / "card_02_market.png")
        img.save(out_path, "PNG")
        return out_path

    def generate_sectors(self, data: dict, charts: dict, output_dir: str) -> str:
        """板块热点卡：资金抢筹Top5 + 资金出逃Top5 + 嵌入热力图"""
        img = self._create_card()
        draw = ImageDraw.Draw(img)

        self._center_text(draw, 60, "板块热点", self.fonts["title"],
                          fill=self.colors["gold"])
        date_str = data.get("date_str", "")
        self._center_text(draw, 140, date_str, self.fonts["small"],
                          fill=self.colors["text_dim"])

        # 资金抢筹 Top5
        inflow = data.get("sector_top_inflow", [])
        y = 200
        draw.text((60, y), "资金抢筹 Top5", font=self.fonts["medium"],
                  fill=self.colors["up"])
        y += 50
        for item in inflow[:5]:
            name = item.get("name", "")
            flow = item.get("flow", "")
            change = item.get("change", 0.0)
            sign = "+" if change >= 0 else ""
            row_text = f"{name}"
            draw.text((80, y), row_text, font=self.fonts["regular"],
                      fill=self.colors["text"])
            # 右侧流入 + 涨幅
            right_text = f"{flow}  {sign}{change:.2f}%"
            bbox = draw.textbbox((0, 0), right_text, font=self.fonts["small"])
            rx = self.width - 80 - (bbox[2] - bbox[0])
            draw.text((rx, y + 4), right_text, font=self.fonts["small"],
                      fill=self.colors["up"])
            y += 46

        # 分隔线
        y += 10
        draw.line([(60, y), (self.width - 60, y)], fill=(60, 60, 80), width=1)
        y += 20

        # 资金出逃 Top5
        outflow = data.get("sector_top_outflow", [])
        draw.text((60, y), "资金出逃 Top5", font=self.fonts["medium"],
                  fill=self.colors["down"])
        y += 50
        for item in outflow[:5]:
            name = item.get("name", "")
            flow = item.get("flow", "")
            change = item.get("change", 0.0)
            sign = "+" if change >= 0 else ""
            draw.text((80, y), name, font=self.fonts["regular"],
                      fill=self.colors["text"])
            right_text = f"{flow}  {sign}{change:.2f}%"
            bbox = draw.textbbox((0, 0), right_text, font=self.fonts["small"])
            rx = self.width - 80 - (bbox[2] - bbox[0])
            draw.text((rx, y + 4), right_text, font=self.fonts["small"],
                      fill=self.colors["down"])
            y += 46

        y += 20

        # 嵌入热力图
        chart_path = charts.get("sector_heatmap", "")
        if chart_path:
            area = (60, y, self.width - 60, min(y + 280, self.height - 100))
            self._embed_chart(img, chart_path, area)
            draw = ImageDraw.Draw(img)

        self._draw_watermark(draw)

        out_path = str(Path(output_dir) / "card_03_sectors.png")
        img.save(out_path, "PNG")
        return out_path

    def generate_portfolio(self, data: dict, charts: dict, output_dir: str) -> str:
        """我的战绩卡：资产面板 + 持仓列表 + 嵌入净值曲线"""
        img = self._create_card()
        draw = ImageDraw.Draw(img)

        self._center_text(draw, 60, "我的战绩", self.fonts["title"],
                          fill=self.colors["gold"])
        date_str = data.get("date_str", "")
        self._center_text(draw, 140, date_str, self.fonts["small"],
                          fill=self.colors["text_dim"])

        portfolio = data.get("portfolio_real", {})
        cash = portfolio.get("cash", 0.0)
        total_assets = portfolio.get("total_assets", 100.0)
        total_return = portfolio.get("total_return", 0.0)
        total_return_pct = portfolio.get("total_return_pct", 0.0)

        # 资产面板
        panel_xy = (60, 200, self.width - 60, 380)
        self._draw_card_panel(img, panel_xy)
        draw = ImageDraw.Draw(img)

        # 总资产大字
        self._center_text(draw, 220, f"¥{total_assets:.2f}", self.fonts["hero"],
                          fill=self.colors["text"])
        self._center_text(draw, 340, "当前总资产", self.fonts["small"],
                          fill=self.colors["text_dim"])

        # 三列详情
        y = 420
        col_w = (self.width - 120) // 3
        items = [
            ("本金", "¥100.00", self.colors["text_dim"]),
            ("现金", f"¥{cash:.2f}", self.colors["text"]),
            ("总收益", f"{'+' if total_return_pct >= 0 else ''}{total_return_pct:.2f}%",
             self._change_color(total_return_pct)),
        ]
        for i, (label, value, color) in enumerate(items):
            cx = 60 + i * col_w + col_w // 2
            bbox_l = draw.textbbox((0, 0), label, font=self.fonts["small"])
            bbox_v = draw.textbbox((0, 0), value, font=self.fonts["medium"])
            draw.text((cx - (bbox_l[2] - bbox_l[0]) // 2, y), label,
                      font=self.fonts["small"], fill=self.colors["text_dim"])
            draw.text((cx - (bbox_v[2] - bbox_v[0]) // 2, y + 36), value,
                      font=self.fonts["medium"], fill=color)

        # 持仓列表
        y = 530
        draw.text((60, y), "当前持仓", font=self.fonts["medium"],
                  fill=self.colors["gold"])
        y += 50

        positions = portfolio.get("positions", [])
        if positions:
            for pos in positions:
                name = pos.get("name", "")
                code = pos.get("code", "")
                qty = pos.get("qty", 0)
                cost = pos.get("cost", 0.0)
                price = pos.get("price", 0.0)
                pnl_pct = pos.get("pnl_pct", 0.0)

                panel_xy = (60, y, self.width - 60, y + 90)
                self._draw_card_panel(img, panel_xy)
                draw = ImageDraw.Draw(img)

                draw.text((100, y + 10), f"{name} ({code})", font=self.fonts["regular"],
                          fill=self.colors["text"])
                draw.text((100, y + 50), f"持有{qty}张  成本{cost:.2f}  现价{price:.2f}",
                          font=self.fonts["tiny"], fill=self.colors["text_dim"])

                sign = "+" if pnl_pct >= 0 else ""
                pnl_text = f"{sign}{pnl_pct:.2f}%"
                bbox = draw.textbbox((0, 0), pnl_text, font=self.fonts["large"])
                px = self.width - 100 - (bbox[2] - bbox[0])
                draw.text((px, y + 22), pnl_text, font=self.fonts["large"],
                          fill=self._change_color(pnl_pct))
                y += 110
        else:
            self._center_text(draw, y + 20, "当前空仓", self.fonts["regular"],
                              fill=self.colors["text_dim"])
            y += 80

        y += 20

        # 嵌入净值曲线
        chart_path = charts.get("nav_curve", "")
        if chart_path:
            area = (60, y, self.width - 60, min(y + 250, self.height - 100))
            self._embed_chart(img, chart_path, area)
            draw = ImageDraw.Draw(img)

        self._draw_watermark(draw)

        out_path = str(Path(output_dir) / "card_04_portfolio.png")
        img.save(out_path, "PNG")
        return out_path

    def generate_trades(self, data: dict, output_dir: str) -> str:
        """今日操作卡：交易记录或空仓状态 + 明日计划"""
        img = self._create_card()
        draw = ImageDraw.Draw(img)

        self._center_text(draw, 60, "今日操作", self.fonts["title"],
                          fill=self.colors["gold"])
        date_str = data.get("date_str", "")
        self._center_text(draw, 140, date_str, self.fonts["small"],
                          fill=self.colors["text_dim"])

        trades = data.get("trades_today", [])
        y = 240

        if trades:
            draw.text((60, y), "今日交易记录", font=self.fonts["medium"],
                      fill=self.colors["text"])
            y += 60
            for trade in trades:
                action = trade.get("action", "")
                name = trade.get("name", "")
                price = trade.get("price", 0.0)
                qty = trade.get("qty", 0)
                panel_xy = (60, y, self.width - 60, y + 80)
                self._draw_card_panel(img, panel_xy)
                draw = ImageDraw.Draw(img)
                action_color = self.colors["up"] if action in ("买入", "BUY") else self.colors["down"]
                draw.text((100, y + 12), action, font=self.fonts["medium"],
                          fill=action_color)
                draw.text((200, y + 15), f"{name}  ¥{price:.2f}  x{qty}",
                          font=self.fonts["regular"], fill=self.colors["text"])
                y += 100
        else:
            # 空仓状态
            panel_xy = (80, y, self.width - 80, y + 140)
            self._draw_card_panel(img, panel_xy)
            draw = ImageDraw.Draw(img)
            self._center_text(draw, y + 30, "今日未操作", self.fonts["large"],
                              fill=self.colors["text_dim"])
            self._center_text(draw, y + 95, "持币观望，等待机会", self.fonts["regular"],
                              fill=self.colors["text_dim"])
            y += 180

        y += 40

        # 明日计划
        strategy = data.get("strategy", {})
        suggestions = strategy.get("suggestions", [])
        confidence = strategy.get("confidence", 50)
        view = strategy.get("view", "中性")

        draw.text((60, y), "明日计划", font=self.fonts["medium"],
                  fill=self.colors["gold"])
        y += 55

        # 信心指数进度条
        draw.text((60, y), f"市场观点：{view}", font=self.fonts["regular"],
                  fill=self.colors["text"])
        y += 45
        bar_color = self._change_color(confidence - 50)
        self._draw_progress_bar(draw, (60, y, self.width - 60, y + 28),
                                confidence, 100, bar_color)
        draw.text((60, y + 36), f"信心指数 {confidence}/100",
                  font=self.fonts["tiny"], fill=self.colors["text_dim"])
        y += 75

        for sug in suggestions[:3]:
            action = sug.get("action", "")
            reason = sug.get("reason", "")
            panel_xy = (60, y, self.width - 60, y + 100)
            self._draw_card_panel(img, panel_xy)
            draw = ImageDraw.Draw(img)
            draw.text((100, y + 12), f"• {action}", font=self.fonts["medium"],
                      fill=self.colors["text"])
            # 截断过长的reason
            if len(reason) > 24:
                reason = reason[:24] + "…"
            draw.text((100, y + 58), reason, font=self.fonts["small"],
                      fill=self.colors["text_dim"])
            y += 120

        self._draw_watermark(draw)

        out_path = str(Path(output_dir) / "card_05_trades.png")
        img.save(out_path, "PNG")
        return out_path

    def generate_ai_says(self, data: dict, output_dir: str) -> str:
        """AI有话说卡：引号装饰日记 + 信心指数进度条"""
        img = self._create_card()
        draw = ImageDraw.Draw(img)

        self._center_text(draw, 60, "AI有话说", self.fonts["title"],
                          fill=self.colors["gold"])
        date_str = data.get("date_str", "")
        self._center_text(draw, 140, date_str, self.fonts["small"],
                          fill=self.colors["text_dim"])

        # 大引号装饰
        draw.text((60, 200), "\u201c", font=self.fonts["hero"],
                  fill=self.colors["gold"])

        # 日记正文（分行显示）
        diary = data.get("ai_diary", "")
        y = 320
        max_chars = 22  # 每行最多字符数
        lines = []
        while len(diary) > max_chars:
            lines.append(diary[:max_chars])
            diary = diary[max_chars:]
        if diary:
            lines.append(diary)

        for line in lines[:8]:  # 最多显示8行
            self._center_text(draw, y, line, self.fonts["regular"],
                              fill=self.colors["text"])
            y += 48

        # 右下引号
        bbox = draw.textbbox((0, 0), "\u201d", font=self.fonts["hero"])
        rq_w = bbox[2] - bbox[0]
        draw.text((self.width - 80 - rq_w, y + 10), "\u201d",
                  font=self.fonts["hero"], fill=self.colors["gold"])
        y += 120

        # 分隔线
        draw.line([(120, y), (self.width - 120, y)],
                  fill=(80, 80, 100), width=1)
        y += 30

        # 信心指数
        strategy = data.get("strategy", {})
        confidence = strategy.get("confidence", 50)
        view = strategy.get("view", "中性")

        self._center_text(draw, y, f"今日市场观点：{view}", self.fonts["medium"],
                          fill=self.colors["text"])
        y += 55

        bar_color = self._change_color(confidence - 50)
        self._draw_progress_bar(draw, (80, y, self.width - 80, y + 30),
                                confidence, 100, bar_color)
        y += 40
        self._center_text(draw, y, f"信心指数 {confidence}/100",
                          self.fonts["small"], fill=self.colors["text_dim"])
        y += 60

        # 底部声明
        self._center_text(draw, y, "以上为AI生成内容，仅供参考", self.fonts["tiny"],
                          fill=self.colors["text_dim"])

        self._draw_watermark(draw)

        out_path = str(Path(output_dir) / "card_06_ai_says.png")
        img.save(out_path, "PNG")
        return out_path

    def generate_all(self, report_data: dict, charts: dict, output_dir: str) -> list:
        """依次生成全部6张卡片，返回路径列表"""
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        paths = []
        paths.append(self.generate_cover(report_data, output_dir))
        paths.append(self.generate_market(report_data, charts, output_dir))
        paths.append(self.generate_sectors(report_data, charts, output_dir))
        paths.append(self.generate_portfolio(report_data, charts, output_dir))
        paths.append(self.generate_trades(report_data, output_dir))
        paths.append(self.generate_ai_says(report_data, output_dir))
        return paths
