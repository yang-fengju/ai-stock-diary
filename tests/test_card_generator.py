"""测试贴图生成器"""

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.reporter.card_generator import CardGenerator


def _make_sample_report_data() -> dict:
    """构造测试用报告数据"""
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
            "sz399001": {"name": "深证成指", "close": 9876.54, "change_pct": 0.51},
            "sz399006": {"name": "创业板指", "close": 1923.45, "change_pct": 1.02},
        },
        "sentiment": {"level": "偏悲观", "score": 35},
        "market_trend": {"trend": "偏空"},
        "sector_top_inflow": [
            {"name": "小金属", "flow": "4.49亿", "change": 1.34},
            {"name": "稀土永磁", "flow": "3.21亿", "change": 0.87},
            {"name": "黄金", "flow": "2.78亿", "change": 0.56},
            {"name": "锂电池", "flow": "1.99亿", "change": 0.34},
            {"name": "光伏", "flow": "1.23亿", "change": 0.12},
        ],
        "sector_top_outflow": [
            {"name": "房地产", "flow": "-5.12亿", "change": -2.10},
            {"name": "银行", "flow": "-4.33亿", "change": -1.56},
            {"name": "白酒", "flow": "-3.67亿", "change": -1.23},
            {"name": "保险", "flow": "-2.44亿", "change": -0.89},
            {"name": "券商", "flow": "-1.88亿", "change": -0.67},
        ],
        "portfolio_real": {
            "cash": 27.60,
            "total_assets": 95.0,
            "total_return": -5.0,
            "total_return_pct": -5.0,
            "positions": [
                {
                    "name": "中矿转债",
                    "code": "127050",
                    "qty": 1,
                    "cost": 108.0,
                    "price": 105.0,
                    "pnl_pct": -2.78,
                }
            ],
        },
        "trades_today": [],
        "strategy": {
            "view": "偏空",
            "confidence": 40,
            "suggestions": [{"action": "观望为主", "reason": "大盘弱势，建议持币等待机会"}],
        },
        "ai_diary": (
            "今日大盘延续弱势，沪指低开低走，科技板块有所企稳。"
            "持仓中矿转债随正股小幅回调，整体仓位轻，等待右侧机会。"
            "市场情绪偏悲观，量能萎缩，短期以防御为主。"
        ),
    }


def test_card_generator_init():
    """验证初始化和字体加载"""
    cg = CardGenerator()
    # 检查尺寸
    assert cg.width == 1080, f"宽度应为1080，实际为{cg.width}"
    assert cg.height == 1440, f"高度应为1440，实际为{cg.height}"
    # 检查字体已加载（fonts字典有内容）
    assert hasattr(cg, "fonts"), "CardGenerator应有fonts属性"
    assert len(cg.fonts) > 0, "fonts字典不应为空"
    # 检查颜色配置
    assert hasattr(cg, "colors"), "CardGenerator应有colors属性"
    assert "gold" in cg.colors, "colors中应有gold字段"
    print("test_card_generator_init 通过")


def test_generate_cover():
    """验证封面卡片生成：文件存在、尺寸1080x1440"""
    from PIL import Image

    cg = CardGenerator()
    data = _make_sample_report_data()

    with tempfile.TemporaryDirectory() as tmpdir:
        output_path = cg.generate_cover(data, tmpdir)
        # 检查文件存在
        assert Path(output_path).exists(), f"封面卡片文件不存在：{output_path}"
        # 检查文件名
        assert "card_01_cover" in output_path, f"文件名应含card_01_cover，实际：{output_path}"
        # 检查图片尺寸
        img = Image.open(output_path)
        assert img.size == (1080, 1440), f"图片尺寸应为(1080, 1440)，实际为{img.size}"
        print(f"test_generate_cover 通过，输出：{output_path}")


def test_generate_all_creates_6_cards():
    """验证一次性生成6张卡片"""
    cg = CardGenerator()
    data = _make_sample_report_data()
    charts = {}  # 无图表（generate_all应容忍空charts）

    with tempfile.TemporaryDirectory() as tmpdir:
        paths = cg.generate_all(data, charts, tmpdir)
        # 检查返回6个路径
        assert len(paths) == 6, f"应生成6张卡片，实际生成{len(paths)}张"
        # 检查每个文件都存在
        for p in paths:
            assert Path(p).exists(), f"卡片文件不存在：{p}"
        # 检查文件名包含预期的标识
        expected_names = [
            "card_01_cover",
            "card_02_market",
            "card_03_sectors",
            "card_04_portfolio",
            "card_05_trades",
            "card_06_ai_says",
        ]
        for name, path in zip(expected_names, paths):
            assert name in path, f"路径应含{name}，实际：{path}"
        print(f"test_generate_all_creates_6_cards 通过，共{len(paths)}张卡片")


if __name__ == "__main__":
    print("=== 开始运行贴图生成器测试 ===")
    test_card_generator_init()
    test_generate_cover()
    test_generate_all_creates_6_cards()
    print("=== 所有测试通过 ===")
