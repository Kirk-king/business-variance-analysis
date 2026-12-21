"""Validate a single period and calculate DuPont ratios or income statement flows."""
from decimal import Decimal, DecimalException, Inexact, localcontext


def _text(value, key):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{key} 必须为非空字符串")
    return value.strip()


def _amount(value, key):
    if isinstance(value, bool) or not isinstance(value, (int, float, str, Decimal)):
        raise ValueError(f"{key} 必须为金额")
    try:
        amount = Decimal(str(value))
    except DecimalException as exc:
        raise ValueError(f"{key} 必须为金额") from exc
    if not amount.is_finite():
        raise ValueError(f"{key} 必须为有限数值")
    return amount


def _parts(data, key):
    parts = data.get(key)
    if not isinstance(parts, dict) or not parts:
        raise ValueError(f"{key} 必须为非空的分类金额字典")
    result = {}
    for name, value in parts.items():
        label = _text(name, key)
        if label in result:
            raise ValueError(f"{key} 分类重复：{label}")
        amount = _amount(value, f"{key}.{label}")
        if amount < 0:
            raise ValueError(f"{key}.{label} 为负数，请改用瀑布图")
        result[label] = amount
    return result


def calculate(data, kind):
    """Use only the fields for the requested chart. Rates are unscaled decimals."""
    if kind not in ("dupont", "sankey") or not isinstance(data, dict):
        raise ValueError("请传入数据字典并指定 dupont 或 sankey")
    result = {key: _text(data.get(key), key) for key in ("source", "period", "unit")}
    revenue = _amount(data.get("revenue"), "revenue")
    profit = _amount(data.get("net_profit"), "net_profit")
    if revenue <= 0:
        raise ValueError("revenue 必须大于零")
    result.update(revenue=revenue, net_profit=profit)
    if kind == "dupont":
        assets = _amount(data.get("avg_assets"), "avg_assets")
        equity = _amount(data.get("avg_equity"), "avg_equity")
        if assets <= 0 or equity <= 0:
            raise ValueError("avg_assets 和 avg_equity 必须大于零")
        try:
            result.update(avg_assets=assets, avg_equity=equity,
                          margin=profit / revenue, turnover=revenue / assets,
                          multiplier=assets / equity, roe=profit / equity)
        except DecimalException as exc:
            raise ValueError("请核对杜邦分析金额的数量级") from exc
        return result

    if profit < 0:
        raise ValueError("净利润为负，亏损请改用瀑布图")
    revenues = _parts(data, "revenues")
    costs = _parts(data, "costs")
    expenses = _amount(data.get("expenses"), "expenses")
    tax = _amount(data.get("tax"), "tax")
    if expenses < 0 or tax < 0:
        raise ValueError("期间费用或所得税费用为负，请改用瀑布图")
    try:
        with localcontext() as ctx:
            # Never reconcile amounts after rounding away a small discrepancy.
            ctx.traps[Inexact] = True
            if sum(revenues.values()) != revenue:
                raise ValueError("收入分类合计与营业收入不一致")
            total_cost = sum(costs.values())
            gross = revenue - total_cost
            pretax = gross - expenses
            expected = pretax - tax
    except DecimalException as exc:
        raise ValueError("金额超出可精确核对的范围") from exc
    if expected < 0:
        raise ValueError("按分项计算为亏损，请核对金额并改用瀑布图")
    if expected != profit:
        raise ValueError("营业收入减营业成本、期间费用和所得税费用后与净利润不一致")
    result.update(revenues=revenues, costs=costs, expenses=expenses, tax=tax,
                  total_cost=total_cost, gross=gross, pretax=pretax)
    return result
