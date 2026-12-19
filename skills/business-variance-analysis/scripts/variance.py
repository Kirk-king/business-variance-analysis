"""Deterministic two-state bridges. Input is local UTF-8 JSON."""
import argparse
import sys
import json
from fractions import Fraction as F
from pathlib import Path


def num(x):
    if isinstance(x, bool) or not isinstance(x, (int, float, str, F)):
        raise ValueError(f"Expected number, got {x!r}")
    return F(str(x))


def pair(xs):
    if not isinstance(xs, (list, tuple)) or len(xs) != 2:
        raise ValueError("Expected [base, current]")
    return tuple(map(num, xs))


def unique(items):
    out = {}
    for key, value in items:
        if key in out:
            raise ValueError(f"Duplicate key: {key}")
        out[key] = value
    return out


def bridge(start, end, drivers):
    """Keep a discrepancy visible. Never force it onto an operating driver."""
    start, end = num(start), num(end)
    delta = end - start
    changes = [(k, num(v)) for k, v in drivers.items()]
    residual = delta - sum(v for _, v in changes)
    rows = []
    level = start
    if residual:
        changes.append(("未解释差额", residual))
    for name, effect in changes:
        level += effect
        rows.append(dict(name=name, change=effect, level=level,
                         share=effect / delta if delta else None))
    return dict(start=start, end=end, delta=delta, drivers=rows,
                residual=residual, reconciled=not residual)


def components(parts, units=None, totals=None):
    """Signed period amounts, e.g. positive revenue and negative costs."""
    if not parts:
        raise ValueError("Missing components")
    q0, q1 = pair(units if units is not None else [1, 1])
    if min(q0, q1) <= 0:
        raise ValueError("Both denominators must be positive")
    pairs = {key: pair(values) for key, values in parts.items()}
    a, b = (pair(totals) if totals is not None
            else tuple(map(sum, zip(*pairs.values()))))
    effects = {k: y / q1 - x / q0 for k, (x, y) in pairs.items()}
    result = bridge(a / q0, b / q1, effects)
    result["source_gaps"] = [a - sum(x for x, _ in pairs.values()),
                             b - sum(y for _, y in pairs.values())]
    result["control_supplied"] = totals is not None
    result["reconciled"] &= not any(result["source_gaps"])
    return result


def volume_price(units, rates):
    a, b = pair(units)
    x, y = pair(rates)
    return bridge(a*x, b*y, {"数量影响": (b-a)*x, "单位金额影响": b*(y-x)})


def mix(groups):
    """Kitagawa for matched groups, direct contributions for new and lost."""
    data = {}
    for name, row in groups.items():
        a, b = pair(row["units"])
        x, y = pair(row["amounts"])
        if min(a, b) < 0 or (not a and x) or (not b and y):
            raise ValueError(f"Inconsistent units and amounts: {name}")
        data[name] = (a, b, x, y)
    if not data:
        raise ValueError("Missing groups")
    n, m, total0, total1 = map(sum, zip(*data.values()))
    if min(n, m) <= 0:
        raise ValueError("Undefined overall average")
    effects = {"组内变化": F(0), "结构变化": F(0), "新增组": F(0), "退出组": F(0)}
    detail = {}
    for name, (a, b, x, y) in data.items():
        if not a:
            row = {"新增组": y/m}
        elif not b:
            row = {"退出组": -x/n}
        else:
            row = {"组内变化": (a/n+b/m)*(y/b-x/a)/2,
                   "结构变化": (y/b+x/a)*(b/m-a/n)/2}
        for key, val in row.items():
            effects[key] += val
        detail[name] = row
    result = bridge(total0/n, total1/m, effects)
    result["groups"] = detail
    return result


def allocate(pool, weights):
    """Allocate a fixed expense pool without changing the aggregate."""
    pool = num(pool)
    weights = {k: num(v) for k, v in weights.items()}
    total = sum(weights.values())
    if total <= 0 or min(weights.values()) < 0 or pool < 0:
        raise ValueError("Check cost pool and allocation weights")
    return {k: pool*v/total for k, v in weights.items()}


def run(spec):
    mode = spec["mode"]
    if mode == "components":
        return components(spec["parts"], spec.get("units"), spec.get("totals"))
    if mode == "bridge":
        return bridge(spec["start"], spec["end"], spec["drivers"])
    if mode == "volume":
        return volume_price(spec["units"], spec["rates"])
    if mode == "mix":
        return mix(spec["groups"])
    if mode == "pool":
        return allocate(spec["pool"], spec["weights"])
    raise ValueError(f"Unsupported mode: {mode}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--chart", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    spec = json.loads(args.input.read_text(encoding="utf-8-sig"),
                      parse_float=str, object_pairs_hook=unique)
    result = run(spec)
    output = json.dumps(result, ensure_ascii=False, default=float, indent=2, allow_nan=False)
    if args.out:
        with args.out.open("x", encoding="utf-8") as stream:
            stream.write(output + "\n")
    else:
        if not sys.stdout.isatty():
            sys.stdout.reconfigure(encoding='utf-8')
        print(output)
    if spec["mode"] != "pool" and not result["reconciled"]:
        parser.exit(2, "Reconciliation failed. Review residual and source_gaps.\n")
    if args.chart:
        if spec["mode"] == "pool":
            parser.error("Use components for a change in allocations")
        from waterfall import draw
        draw(result, args.chart, **spec.get("display", {}))


if __name__ == "__main__":
    main()
