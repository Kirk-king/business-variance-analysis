"""Render a signed bridge with a true zero baseline."""
import textwrap
from pathlib import Path


def draw(result, output, title="差异分析", unit="元", labels=("基期", "本期"),
         decimals=2, scale=1, note="", font=None, source="", style="report"):
    from matplotlib import font_manager as fm
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_agg import FigureCanvasAgg

    if style not in ("report", "slides"):
        raise ValueError("Choose report or slides")
    if not result["reconciled"]:
        raise ValueError("Reconcile before charting")
    scale = float(scale)
    if scale <= 0 or len(labels) != 2 or not 0 <= decimals <= 8:
        raise ValueError("Check display settings")
    choices = ["Microsoft YaHei", "PingFang SC", "Noto Sans CJK SC",
               "Source Han Sans SC", "SimHei", "WenQuanYi Zen Hei"]
    names = {f.name for f in fm.fontManager.ttflist}
    family = next((n for n in choices if n in names), "DejaVu Sans")
    fp = fm.FontProperties(fname=font) if font else fm.FontProperties(family=family)
    rows = result["drivers"]
    count = len(rows) + 2
    fig = Figure(figsize=(max(9.6, count * 1.62), 5.3), dpi=165)
    FigureCanvasAgg(fig)
    ax = fig.add_axes([.035, .235, .93, .55])
    ink, rose, rust = "#6B332A", "#D8BAB2", "#C65911"
    paper = "#FAF6F0" if style == "report" else "#FFFFFF"
    fig.set_facecolor(paper)
    ax.set_facecolor(paper)
    bold = fp.copy()
    bold.set_weight("bold")
    fig.text(.045, .882, title, fontsize=17, color=ink, fontproperties=bold)
    fig.text(.955, .882, unit, ha="right", fontsize=12, color=ink, fontproperties=fp)
    if source:
        fig.text(.5, .079, "数据来源 · " + source, color="#7A6C66",
                 fontsize=10, ha="center", fontproperties=fp)
    if note:
        fig.text(.5, .025, "▲ " + note, color="#7A6C66", fontsize=10, ha="center", fontproperties=fp)
    levels = [float(result["start"])/scale] + [float(r["level"])/scale for r in rows]
    lo, hi = min(0, *levels), max(0, *levels)
    span = hi - lo or 1
    ax.set_ylim(lo-.15*span, hi+.16*span)
    ax.set_xlim(-.6, count-.4)
    ax.axhline(0, color="#B7B7B7", lw=.8, zorder=0)
    ax.set_axis_off()
    keys = [labels[0]] + [r["name"] for r in rows] + [labels[1]]
    for i, key in enumerate(keys):
        total = i in (0, count-1)
        start = 0 if total else levels[i-1]
        end = levels[min(i, count-2)]
        amount = end if total else float(rows[i-1]["change"])/scale
        color = ink if total else rose if amount < 0 else rust
        ax.bar(i, end-start, bottom=start, width=.91, color=color)
        below = total and amount < 0
        y = end-.025*span if below else max(end, start)+.025*span
        pattern = ("" if total else "+") + f",.{decimals}f"
        ax.text(i, y, format(amount, pattern), ha="center", va="top" if below else "bottom",
                color="#221C1A", fontsize=12, fontproperties=bold)
        ax.text(i, -.025, textwrap.fill(key, width=8), ha="center", va="top",
                transform=ax.get_xaxis_transform(), color="#7A6C66", fontsize=11, fontproperties=fp)
    with Path(output).open("xb") as stream:
        fig.savefig(stream, format="png", bbox_inches="tight", pad_inches=.2)
