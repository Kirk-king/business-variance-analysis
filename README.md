# 经营差异分析 · Business Variance Analysis

在 Codex 中解释单均成本、毛利和经营利润的变化。生成瀑布图、贡献明细及可核对的分摊结果。计算在本地执行。

模拟案例中，单均成本从 2.50 元降至 2.40 元，单量从 100 增至 120。人工、包材和场地每单合计下降 0.12 元，配送增加 0.02 元。业务量增加带来 50 元增支，按本期单量计算节省 12 元，总成本增加 38 元。

## 安装

在 Codex 中输入以下内容。

> 请用 $skill-installer 从 Kirk-king/business-variance-analysis 安装 skills/business-variance-analysis。

也可以将 [技能目录](skills/business-variance-analysis) 复制到本机 Codex 的 skills 目录下，保留文件夹名。计算使用 Python 3.10+ 标准库。生成 PNG 需要 matplotlib 及可用中文字体。

## 使用

> 请用 $business-variance-analysis 对比两期单均成本，按成本项目画瀑布图，再区分客户结构和同类订单自身的变化。核对总成本，列出待查数据。

在仓库根目录试运行，输出文件使用尚未占用的文件名。

```sh
python -m pip install matplotlib
python skills/business-variance-analysis/scripts/variance.py examples/unit-cost.json --out result.json --chart waterfall.png
python -m unittest discover -s tests
```

[输入与算法](skills/business-variance-analysis/references/calculation.md) · [指标定义](skills/business-variance-analysis/references/metrics.md) · [利润、分摊与保本](skills/business-variance-analysis/references/scenarios.md)

## 方法参考

- [Anthropic](https://github.com/anthropics/knowledge-work-plugins/tree/main/finance/skills/variance-analysis) 的差异瀑布图与抵消项核对
- [Cloudsquid](https://github.com/cloudsquid/finance-skill-library) 的成本分析与 [Natan Mohart](https://github.com/Natan-Mohart/24-finance-skills-for-claude) 的量价拆解
- [DataTide](https://github.com/Yang-Shihui/datatide) 的口径检查与假设验证
- [Review Mix Check](https://github.com/SelfHostedSI/review-mix-check) 展示的 Kitagawa 对称分解

本项目使用独立编写的脚本与模拟数据，按 [MIT](LICENSE) 许可发布。
