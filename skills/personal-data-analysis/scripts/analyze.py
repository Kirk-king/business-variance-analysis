"""Small local analysis routines for prepared data. Python 3.10+."""
import argparse
import json
import math
import statistics as stats
import sys
from pathlib import Path


def number(value):
    if isinstance(value, bool) or not isinstance(value, (float, int)) or not math.isfinite(value):
        raise ValueError(f"Finite number required: {value!r}")
    return value


def nonnegative(value):
    if number(value) < 0:
        raise ValueError("Negative magnitude")
    return value


def ratio(a, b):
    return a / b if b else None


def profile(values):
    observed = sorted(number(v) for v in values if v is not None)
    n = len(observed)
    out = {"valid": n, "missing": len(values)-n}
    if not n:
        return out
    p90 = stats.quantiles(observed, n=10, method="inclusive")[-1] if n > 1 else observed[0]
    q1, _, q3 = stats.quantiles(observed, method="inclusive") if n > 1 else [observed[0]]*3
    gap = 1.5 * (q3-q1)
    return dict(out, mean=stats.mean(observed), median=stats.median(observed),
                min=observed[0], max=observed[-1], p90=p90,
                outside_iqr=sum(v < q1-gap or v > q3+gap for v in observed))


def count(x):
    if type(x) is not int or x < 0:
        raise ValueError("Expected nonnegative integer count")
    return x


def risk(groups):
    out = {}
    for name, item in groups.items():
        total, cases = count(item["total"]), count(item["events"])
        pending = count(item.get("pending", 0))
        if cases + pending > total:
            raise ValueError(f"Inconsistent counts for {name}")
        out[name] = dict(total=total, pending=pending, events=cases,
                         resolved=total-pending, rate=ratio(cases, total-pending))
    n = sum(g["resolved"] for g in out.values())
    hits = sum(g["events"] for g in out.values())
    for g in out.values():
        g["event_share"] = ratio(g["events"], hits)
    return dict(groups=out, resolved=n, events=hits, rate=ratio(hits, n))


def pareto(groups):
    total = sum(nonnegative(v) for v in groups.values())
    cumulative, result = 0, []
    for name, v in sorted(groups.items(), key=lambda pair: -pair[1]):
        cumulative += v
        result.append(dict(group=name, amount=v, share=ratio(v, total),
                           cumulative_share=ratio(cumulative, total)))
    return result


def funnel(stages):
    if len(stages) < 2:
        raise ValueError("Supply at least two ordered stages")
    first = last = count(stages[0][1])
    steps = []
    for name, value in stages[1:]:
        if count(value) > last:
            raise ValueError("Check cohort, order and duplicates")
        steps.append(dict(stage=name, entered=last, retained=value, lost=last-value,
                          loss_rate=ratio(last-value, last)))
        last = value
    return dict(conversion=ratio(last, first), steps=steps)


def trend(values, lag=1):
    series = [number(v) for v in values]
    if not count(lag) or len(series) < 2*lag:
        raise ValueError("Need at least two intervals or two complete cycles")
    # At each time i, the predictor can only use earlier observations.
    errors = [series[i]-series[i-lag] for i in range(lag, len(series))]
    return dict(lag=lag, backtest_n=len(errors), next_baseline=series[-lag],
                mae=stats.mean(map(abs, errors)), mean_error=stats.mean(errors))


def relation(pairs):
    data = [(number(x), number(y)) for x, y in pairs if x is not None and y is not None]
    r = None
    if len(data) >= 3:
        x, y = zip(*data)
        if len(set(x)) > 1 and len(set(y)) > 1:
            r = stats.correlation(x, y)
    return dict(matched=len(data), omitted=len(pairs)-len(data), pearson=r)


def capacity(initial, limit, events, warning=None):
    stock = peak = nonnegative(initial)
    if nonnegative(limit) < stock:
        raise ValueError("Initial load exceeds limit")
    warning = limit if warning is None else nonnegative(warning)
    if warning > limit:
        raise ValueError("Warning exceeds limit")
    rows = []
    for label, direction, quantity in events:
        nonnegative(quantity)
        if direction == "in":
            accepted = min(quantity, limit-stock)
            stock += accepted
        elif direction == "out":
            accepted = min(quantity, stock)
            stock -= accepted
        else:
            raise ValueError("Use in or out")
        peak = max(peak, stock)
        rows.append(dict(label=label, direction=direction, requested=quantity,
                         handled=accepted, unmet=quantity-accepted, stock=stock))
    return dict(peak=peak, end=stock, beyond_warning=max(0, peak-warning), steps=rows)


METHODS = {fn.__name__: fn for fn in (profile, risk, pareto, funnel, trend, relation, capacity)}


def run(spec):
    args = dict(spec)
    return METHODS[args.pop("mode")](**args)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    from variance import unique
    spec = json.loads(args.input.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)
    text = json.dumps(run(spec), ensure_ascii=False, indent=2, allow_nan=False)
    if args.out:
        with args.out.open("x", encoding="utf-8") as output:
            output.write(text + "\n")
    else:
        if not sys.stdout.isatty():
            sys.stdout.reconfigure(encoding="utf-8")
        print(text)
