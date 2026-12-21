# 个人数据分析 · Personal Data Analysis

一个从用户问题出发的 Codex Skill。可以从一份数据了解现状，也可以追查原因、验证假设、比较方案和测算边界。具体的分析习惯按用户和项目分别维护。

| 用户的问题 | 分析路径 |
|---|---|
| 只有一张明细表，先看哪里 | 口径、覆盖、数据质量、分布、集中度与异常 |
| 哪类服务最容易超时，先改善哪里 | 分组超时率、超时数量、未决样本与总影响 |
| 用户在哪一步流失 | 同一批用户的各步流失及整体转化 |
| 指标有没有规律，下一期可能怎样 | 时间覆盖、周期基准及滚动回测 |
| 等待时间和满意度有关吗 | 配对覆盖、相关性、分层、反例与对照条件 |
| 净资产收益率由哪些指标决定 | 用杜邦分析图拆解销售净利率、总资产周转率和权益乘数 |
| 营业收入扣除成本、费用和所得税后还剩多少 | 用利润表桑基图展示各项金额和利润形成过程 |
| 单均成本为什么下降 | 按项目绘制瀑布图，分离自身与结构变化，核对总量 |
| 现有资源能支持多少需求 | 逐时点峰值、硬约束、未满足量和方案临界点 |

## 报告与汇报

> 请用 $personal-data-analysis 解释单均成本变化，整理为一页分析报告，附瀑布图和可核对的明细。

按[报告视觉与验收](skills/personal-data-analysis/references/report-style.md)区分阅读报告和会议汇报。默认使用棕色标题、米色证据区、图表来源和口径注记。直接问数时按需回答。用户指定的字体与模板优先。

按默认规范制作后，运行 `python skills/personal-data-analysis/scripts/check_report.py 路径`。PDF 需安装 PyMuPDF，检查各页可见文字的楷体嵌入与缺字。PPTX 检查画布、可识别的标题条和显式表头色。继承样式、图中文字和页面布局还需看渲染结果。

## 安装与使用

> 请用 $skill-installer 从 Kirk-king/business-variance-analysis 安装 skills/personal-data-analysis。

也可将 [技能目录](skills/personal-data-analysis) 复制到 Codex 的 skills 目录。已使用 $business-variance-analysis 的用户可改用 $personal-data-analysis，原有差异分析功能已包含在内。

> 请用 $personal-data-analysis 分析这批工单。哪些类型最容易超时？如果只能改进一个环节，应该优先查哪里？请写明依据和可能改变判断的条件。

[问题选择](skills/personal-data-analysis/SKILL.md) · [个人规则](skills/personal-data-analysis/references/preferences.md) · [现状与验证](skills/personal-data-analysis/references/diagnosis.md) · [决策与约束](skills/personal-data-analysis/references/decisions.md) · [差异分析](skills/personal-data-analysis/references/differences.md)

## 本地示例

Python 3.10+。计算使用标准库，生成瀑布图需要 matplotlib 和中文字体。将汇总数据按[输入说明](skills/personal-data-analysis/references/tools.md)或[差异分析输入说明](skills/personal-data-analysis/references/calculation.md)整理为 JSON。以下命令从仓库根目录运行。

```sh
python skills/personal-data-analysis/scripts/analyze.py examples/tickets.json
python -m pip install matplotlib
python skills/personal-data-analysis/scripts/variance.py examples/unit-cost.json --chart waterfall.png
python -m unittest discover -s tests
```

模拟工单中，现场支持 15 件可判定工单里有 6 件超时，另有 5 件未决。远程支持 100 件里有 9 件超时，占全部已知超时工单的 60%。两组的风险排序和事件数量排序不同。

模拟成本中，单均从 2.50 元降至 2.40 元。单量从 100 增至 120，量差增加 50 元，按本期单量计算单位成本变化节省 12 元，总成本增加 38 元。

## 财务指标拆解

两张图都可用单期数据生成。以下示例使用同一份[模拟数据](examples/financial.json)，金额单位为万元。分析同比、环比或预算差异时，默认用瀑布图量化各项贡献和抵消。

### 杜邦分析图

示例年度的净资产收益率为 30%，等于销售净利率 12% × 总资产周转率 1.25 次 × 权益乘数 2。

![杜邦分析图，净利润 120 万元，平均净资产 400 万元](examples/dupont.png)

### 利润表桑基图

操作收入 700 万元、仓储收入 300 万元，合计营业收入 1,000 万元。扣除营业成本 700 万元、期间费用 140 万元和所得税费用 40 万元后，净利润为 120 万元。

![简化利润表桑基图，毛利 300 万元，利润总额 160 万元，净利润 120 万元](examples/sankey.png)

### 生成示例图

在仓库根目录运行，输出文件须不存在。默认读取 Windows 的 `simkai.ttf`，可加 `--font 字体文件路径` 指定本机楷体。仅支持 KaiTi 或 SimKai，缺失时不回退到其他字体。仓库不分发字体文件。详见[输入字段、核对方法和适用范围](skills/personal-data-analysis/references/financial-charts.md)。

```sh
python -m pip install "Pillow>=10" "fonttools>=4"
python skills/personal-data-analysis/scripts/financial_charts.py examples/financial.json --kind dupont --out dupont.png
python skills/personal-data-analysis/scripts/financial_charts.py examples/financial.json --kind sankey --out sankey.png
```

## 差异分析方法参考

- [Anthropic](https://github.com/anthropics/knowledge-work-plugins/tree/main/finance/skills/variance-analysis) 的差异瀑布图与抵消项核对
- [Cloudsquid](https://github.com/cloudsquid/finance-skill-library) 的成本分析与 [Natan Mohart](https://github.com/Natan-Mohart/24-finance-skills-for-claude) 的量价拆解
- [DataTide](https://github.com/Yang-Shihui/datatide) 的口径检查与假设验证
- [Review Mix Check](https://github.com/SelfHostedSI/review-mix-check) 展示的 Kitagawa 对称分解

本项目使用独立编写的脚本与模拟数据，按 [MIT](LICENSE) 许可发布。
