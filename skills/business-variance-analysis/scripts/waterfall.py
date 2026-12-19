"""Render a signed bridge with a true zero baseline."""
import textwrap
from pathlib import Path


def draw(result, output, title="差异分析", unit="元", labels=("基期", "本期"),
         decimals=2, scale=1, note="", font=None):
    from matplotlib import font_manager as fm
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_agg import FigureCanvasAgg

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
    ink, rose, rust = "#6B332A", "#DCC4BC", "#C65911"
    fig.text(.045, .882, title, fontsize=17, color=ink, fontproperties=fp)
    fig.text(.955, .882, unit, ha="right", fontsize=12, color=ink, fontproperties=fp)
    fig.text(.045, .043, note, color="#655851", fontsize=10, fontproperties=fp)
    levels = [float(result["start"])/scale] + [float(r["level"])/scale for r in rows]
    lo, hi = min(0, *levels), max(0, *levels)
    span = hi - lo or 1
    ax.set_ylim(lo-.15*span, hi+.16*span)
    ax.set_xlim(-.6, count-.4)
    ax.axhline(0, color="#BCB1AD", lw=.8, zorder=0)
    ax.set_axis_off()
    keys = [labels[0]] + [r["name"] for r in rows] + [labels[1]]
    for i, key in enumerate(keys):
        total = i in (0, count-1)
        start = 0 if total else levels[i-1]
        end = levels[min(i, count-2)]
        amount = end if total else float(rows[i-1]["change"])/scale
        color = ink if total else rose if amount < 0 else rust
        ax.bar(i, end-start, bottom=start, width=.64, color=color)
        if i < count-1:
            ax.plot([i+.32, i+.68], [end]*2, color="#9F8B81", lw=1, ls="--")
        below = total and amount < 0
        y = end-.025*span if below else max(end, start)+.025*span
        pattern = ("" if total else "+") + f",.{decimals}f"
        ax.text(i, y, format(amount, pattern), ha="center", va="top" if below else "bottom",
                color=ink, fontsize=12, fontproperties=fp)
        ax.text(i, -.025, textwrap.fill(key, width=8), ha="center", va="top",
                transform=ax.get_xaxis_transform(), color="#352C28", fontsize=11, fontproperties=fp)
    with Path(output).open("xb") as stream:
        fig.savefig(stream, format="png", bbox_inches="tight", pad_inches=.2)
