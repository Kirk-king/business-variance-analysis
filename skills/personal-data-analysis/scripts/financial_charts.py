"""Render a single-period DuPont breakdown or an income statement Sankey in KaiTi."""
import argparse
import json
import os
from decimal import Decimal
from pathlib import Path

from financial_data import calculate

INK, BROWN, MUTED = "#342823", "#693027", "#705F54"
PAPER, RULE = "#FCF9F4", "#D6BEA6"
JADE, CLAY = "#175E51", "#994532"
W, SCALE = 1680, 3


def number(value, places=2):
    text = f"{value:,.{places}f}".rstrip("0").rstrip(".")
    if value and text in ("0", "-0"):
        return f"{value:.2E}"
    return text


def pct(rate):
    return number(rate * 100) + "%"


class Page:
    def __init__(self, height, title, data, path):
        from PIL import Image, ImageDraw, ImageFont
        from fontTools.ttLib import TTFont

        path = Path(path or Path(os.getenv("WINDIR", "C:/Windows")) / "Fonts/simkai.ttf")
        if not path.is_file():
            raise ValueError("请用 --font 指定本机已授权的楷体文件")
        with TTFont(path, fontNumber=0) as font:
            family = font["name"].getDebugName(1)
            if family not in ("KaiTi", "SimKai", "楷体"):
                raise ValueError("需要楷体 KaiTi 或 SimKai")
            self.chars = set(font.getBestCmap())
        self.base = ImageFont.truetype(str(path), SCALE * 32)
        self.height = height
        self.im = Image.new("RGB", (W * SCALE, height * SCALE), PAPER)
        self.draw = ImageDraw.Draw(self.im)
        self.rect(55, 37, 62, 83, BROWN)
        self.text(84, 60, title, 46, BROWN, "l", True)
        caption = f"{data['period']}   /   金额单位为{data['unit']}"
        self.text(1625, 65, caption, 26, MUTED, "r", width=1000)
        self.rect(55, 112, 1625, 113, RULE)
        self.rect(55, height-89, 1625, height-88, RULE)
        self.text(55, height-45, "数据来源 · " + data["source"], 24, MUTED, "l", width=570)

    def text(self, x, y, label, size, color=INK, align="m", bold=False, width=600):
        missing = set(map(ord, label)) - self.chars
        if missing:
            raise ValueError(f"楷体缺少字形或标签包含控制符，首个字符 U+{min(missing):04X}")
        font = self.base.font_variant(size=size * SCALE)
        length = font.getlength(label) / SCALE
        if length > width:
            size = int(size * width / length)
            if size < 21:
                raise ValueError(f"请缩短标签或换算金额单位后重绘 {label}")
            font = self.base.font_variant(size=size * SCALE)
        self.draw.text((round(x*SCALE), round(y*SCALE)), label, fill=color, font=font,
                       stroke_width=3 if bold and size >= 40 else 2 if bold else 0,
                       anchor=align+"m")

    def rect(self, x, y, right, bottom, color):
        self.draw.rectangle(tuple(round(v*SCALE) for v in (x, y, right, bottom)), fill=color)

    def image(self):
        from PIL import Image
        return self.im.resize((2*W, 2*self.height), Image.Resampling.LANCZOS)


def dupont(data, font):
    page = Page(900, "杜邦分析图", data, font)

    def join(x, start, end, offset):
        mid = (start+end)/2
        for xx in (x-offset, x+offset):
            page.rect(xx-1, mid, xx+1, end, "#B69C83")
        page.rect(x-offset, mid-1, x+offset, mid+1, "#B69C83")
        page.rect(x-1, start, x+1, mid, "#B69C83")

    join(840, 306, 394, 530)
    page.rect(839, 350, 841, 394, "#B69C83")
    page.rect(601, 150, 1079, 306, BROWN)
    page.text(840, 195, "净资产收益率（ROE）", 34, PAPER, bold=True)
    page.text(840, 262, pct(data["roe"]), 63, "white", bold=True, width=440)
    names = {"net_profit": "净利润", "revenue": "营业收入",
             "avg_assets": "平均总资产", "avg_equity": "平均净资产"}
    rows = [("销售净利率", pct(data["margin"]), "net_profit", "revenue"),
            ("总资产周转率", number(data["turnover"])+" 次", "revenue", "avg_assets"),
            ("权益乘数", number(data["multiplier"])+" 倍", "avg_assets", "avg_equity")]
    for i, (name, val, left, right) in enumerate(rows):
        x = 310 + i * 530
        join(x, 538, 630, 134)
        page.rect(x-196, 394, x+196, 538, "#F0E4D5")
        page.rect(x-196, 394, x+196, 398, "#AB7456")
        page.text(x, 437, name, 34, INK, bold=True)
        page.text(x, 497, val, 48, BROWN, bold=True, width=366)
        for xx, key in ((x-134, left), (x+134, right)):
            page.rect(xx-105, 630, xx+105, 632, RULE)
            page.text(xx, 674, names[key], 30)
            page.text(xx, 731, number(data[key]), 40, BROWN, bold=True, width=205)
        page.text(x, 705, "÷", 39, MUTED, bold=True)
        if i:
            page.text(x-265, 469, "×", 50, BROWN, bold=True)
    page.text(1625, 855, "净资产收益率 = 销售净利率 × 总资产周转率 × 权益乘数",
              27, BROWN, "r", True, 960)
    return page.image()


def sankey(data, font):
    revenue = data["revenue"]
    sources, costs = data["revenues"], data["costs"]
    if max(len(sources), len(costs)) > 12:
        raise ValueError("请按业务口径汇总后绘制，每侧最多 12 类，另附明细")
    flow = 420
    gap = 90
    # Leave room above and below the income node for extra source labels.
    offset = max(0, len(sources)-2)*gap//2
    height = max(315 + flow + (len(sources)-1)*gap,
                 offset + 200 + flow + (len(costs)+2)*gap) + 145
    page = Page(height, "利润表桑基图", data, font)
    income, expense, profit = "#DCC8B0", "#EAB7A5", "#A0CCBA"
    a, b, c, d, e = 252, 476, 777, 1084, 1378
    gross, pretax, net = data["gross"], data["pretax"], data["net_profit"]
    bars = []

    def size(v):
        return flow * float(v / revenue)

    def link(x, y, right, end, value, color):
        if not value:
            return
        points = []
        for i in range(241):
            t = i / 240
            yy = y + (end-y)*t*t*(3-2*t)
            points.append((round(SCALE*(x+t*(right-x))), round(SCALE*yy)))
        delta = size(value)*SCALE
        page.draw.polygon(points + [(xx, round(yy+delta)) for xx, yy in reversed(points)],
                          fill=color)

    def tag(x, y, name, v, color, side):
        bars.append((x, y, v, color))
        middle = y + size(v)/2
        if side == "top":
            label = name+" "+number(v)
            if name != "营业收入":
                label += "  "+pct(v/revenue)
            center = x+82 if name == "营业成本" else x
            page.text(center, y-39, label, 30, color, bold=True, width=292)
        else:
            xx = x+26 if side == "l" else x-26
            limit = 250 if side == "l" else 208
            page.text(xx, middle-19, name, 30, color, side, True, limit)
            page.text(xx, middle+19, number(v)+"  "+pct(v/revenue), 29,
                      INK, side, True, limit)

    # Each node uses the same amount-to-thickness scale. Gaps separate labels only.
    revenue_y = 325 + offset
    cursor = 0
    for i, (label, amount) in enumerate(sources.items()):
        y = revenue_y - (len(sources)-1)*gap/2 + cursor + i*gap
        link(a, y, b, revenue_y+cursor, amount, income)
        tag(a, y, label, amount, BROWN, "r")
        cursor += size(amount)
    gross_y, pretax_y, net_y = 228+offset, 210+offset, 185+offset
    tax_y = net_y + size(net) + gap
    expenses_y = net_y + size(pretax) + 2*gap
    cost_y = net_y + size(gross) + 3*gap
    link(b, revenue_y, c, gross_y, gross, profit)
    link(b, revenue_y+size(gross), c, cost_y, data["total_cost"], expense)
    link(c, gross_y, d, pretax_y, pretax, profit)
    link(c, gross_y+size(pretax), d, expenses_y, data["expenses"], expense)
    link(d, pretax_y, e, net_y, net, profit)
    link(d, pretax_y+size(net), e, tax_y, data["tax"], expense)
    tag(b, revenue_y, "营业收入", revenue, BROWN, "top")
    tag(c, gross_y, "毛利", gross, JADE, "top")
    tag(d, pretax_y, "利润总额", pretax, JADE, "top")
    tag(e, net_y, "净利润", net, JADE, "l")
    tag(e, tax_y, "所得税费用", data["tax"], CLAY, "l")
    tag(d, expenses_y, "期间费用", data["expenses"], CLAY, "l")
    tag(c, cost_y, "营业成本", data["total_cost"], CLAY, "top")
    cursor = 0
    for i, (label, amount) in enumerate(costs.items()):
        y = cost_y + cursor + i*gap
        link(c, cost_y+cursor, e, y, amount, expense)
        tag(e, y, label, amount, CLAY, "l")
        cursor += size(amount)
    for x, y, amount, color in bars:
        if amount:
            page.rect(x-7, y, x+7, y+size(amount), color)
    page.text(1625, height-45, "按简化利润表口径绘制，百分比为各项金额占营业收入的比例。",
              24, MUTED, "r", width=950)
    return page.image()


def unique_keys(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"JSON 字段重复 {key}")
        obj[key] = value
    return obj


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--kind", choices=("dupont", "sankey"), required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--font", type=Path)
    args = parser.parse_args()
    try:
        if args.out.suffix.lower() != ".png":
            raise ValueError("请指定 PNG 输出路径")
        raw = json.loads(args.input.read_text(encoding="utf-8-sig"), parse_float=Decimal,
                         object_pairs_hook=unique_keys)
        result = calculate(raw, args.kind)
        render = dupont if args.kind == "dupont" else sankey
        image = render(result, args.font)
        with args.out.open("xb") as stream:
            image.save(stream, "PNG", dpi=(192, 192))
    except (OSError, ValueError, ImportError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
