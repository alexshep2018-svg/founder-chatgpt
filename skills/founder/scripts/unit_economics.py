#!/usr/bin/env python3
"""Model contribution, break-even, cash needs and the first year from local JSON."""

import argparse
import json
import math
import sys

from report_io import currency_code, markdown_text, money, write_text


class NumbersError(ValueError):
    pass


def number(value, field, minimum=0, maximum=None):
    if isinstance(value, bool):
        raise NumbersError(f"{field} must be a number")
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError) as error:
        raise NumbersError(f"{field} must be a number") from error
    if not math.isfinite(result) or result < minimum:
        raise NumbersError(f"{field} must be finite and at least {minimum}")
    if maximum is not None and result > maximum:
        raise NumbersError(f"{field} must be at most {maximum}")
    return result


def _items(spec, field, price=None):
    raw = spec.get(field)
    if not isinstance(raw, list):
        raise NumbersError(f"{field} must be a list of costs (use [] for zero)")
    items = []
    for i, item in enumerate(raw):
        key = f"{field}[{i}]"
        if not isinstance(item, dict):
            raise NumbersError(f"{key} must be an object")
        if "label" in item and not isinstance(item["label"], str):
            raise NumbersError(f"{key}.label must be text")
        if "cost" in item and "rate" not in item:
            value = number(item["cost"], f"{key}.cost")
        elif price is not None and "rate" in item and "cost" not in item:
            value = price * number(item["rate"], f"{key}.rate", 0, 1)
        else:
            raise NumbersError(f"{key} needs a cost or a rate for a variable fee")
        items.append({"label": item.get("label", "Cost"), "cost": value})
    return items


def load(path):
    try:
        with open(path, encoding="utf-8-sig") as file:
            return json.load(file)
    except (OSError, ValueError) as error:
        raise NumbersError(f"could not read numbers from {path}: {error}") from error


def analyse(spec, price=None, volume=1.0):
    """Return all model outputs. Ratios without a denominator are None."""
    if not isinstance(spec, dict):
        raise NumbersError("numbers.json must contain an object")
    for field in ("business", "unit"):
        if field in spec and not isinstance(spec[field], str):
            raise NumbersError(f"{field} must be text")
    currency = currency_code(spec.get("currency"))
    p = number(spec.get("price") if price is None else price, "price")
    if p == 0:
        raise NumbersError("price must be above zero")
    volume = number(volume, "volume multiplier")
    days = number(spec.get("days_per_month", 30), "days_per_month", 1, 31)
    if not days.is_integer():
        raise NumbersError("days_per_month must be a whole number")
    variable_items = _items(spec, "variable", price=p)
    fixed_items = _items(spec, "fixed_monthly")
    startup_items = _items(spec, "startup")
    var, fixed, startup = (number(sum(item["cost"] for item in items), name) for items, name in
                           ((variable_items, "variable"), (fixed_items, "fixed_monthly"), (startup_items, "startup")))
    capacity = spec.get("capacity_per_day")
    if capacity is not None:
        capacity = number(capacity, "capacity_per_day")

    if "ramp_per_day" in spec and "ramp_per_month" in spec:
        raise NumbersError("choose daily or monthly ramp, one per project")
    if "plan_per_day" in spec and "plan_per_month" in spec:
        raise NumbersError("choose daily or monthly plan, one per project")
    ramp_field = "ramp_per_month" if "ramp_per_month" in spec else "ramp_per_day"
    raw_ramp = spec.get(ramp_field)
    ramp = []
    if raw_ramp is not None:
        if not isinstance(raw_ramp, list) or len(raw_ramp) != 12:
            raise NumbersError(f"{ramp_field} needs 12 numbers, one per month")
        divisor = days if ramp_field == "ramp_per_month" else 1
        ramp = [number(value, f"{ramp_field}[{i}]") / divisor * volume for i, value in enumerate(raw_ramp)]
    if "plan_per_month" in spec:
        plan = number(spec["plan_per_month"], "plan_per_month") / days * volume
    elif ramp and "plan_per_day" not in spec:
        plan = ramp[-1]
    else:
        plan = number(spec.get("plan_per_day"), "plan_per_day") * volume
    if not ramp:
        ramp = [plan] * 12

    requested_plan, requested_ramp = plan, list(ramp)
    if capacity is not None:
        plan = min(plan, capacity)
        ramp = [min(value, capacity) for value in ramp]

    contribution = p - var
    contribution_pct = contribution / p
    daily_contribution = contribution * days
    breakeven_month = math.inf if contribution <= 0 else fixed / contribution
    breakeven_day = breakeven_month / days
    plan_units = plan * days
    plan_revenue = plan_units * p
    plan_profit = plan_units * contribution - fixed
    margin = plan_profit / plan_revenue if plan_revenue else None

    months = []
    cumulative = -startup
    payback_month = 0 if startup == 0 else None
    for m, per_day in enumerate(ramp, start=1):
        units = per_day * days
        profit = units * contribution - fixed
        cumulative += profit
        if payback_month is None and cumulative >= 0:
            payback_month = m
        months.append({"month": m, "per_day": per_day, "units": units, "revenue": units * p,
                       "variable": units * var, "fixed": fixed, "profit": profit, "cumulative": cumulative})
    year_profit = sum(m["profit"] for m in months)
    year_revenue = sum(m["revenue"] for m in months)
    after_startup = year_profit - startup
    if startup == 0 and after_startup < 0:
        payback_month = None
    cash_needed = max(startup, *(-m["cumulative"] for m in months))
    # Conservative same-month timing: all monthly costs paid before revenue arrives.
    cash = -startup
    low = cash
    for month in months:
        low = min(low, cash - month['variable'] - month['fixed'])
        cash += month['profit']
        low = min(low, cash)
    cash_needed_conservative = -low
    model_values = [plan, plan_units, plan_revenue, plan_profit, contribution_pct, daily_contribution,
                    year_profit, year_revenue, after_startup, cash_needed, cash_needed_conservative]
    model_values += [value for month in months for value in month.values()]
    if margin is not None:
        model_values.append(margin)
    if daily_contribution > 0:
        model_values += [breakeven_day, breakeven_month]
    if not all(math.isfinite(value) for value in model_values):
        raise NumbersError("the model overflowed, check the scale of the inputs")

    flags = []
    if contribution <= 0:
        flags.append("Each unit loses money or leaves zero contribution before fixed costs.")
    if capacity is not None:
        if breakeven_day > capacity:
            need = "unreachable" if math.isinf(breakeven_day) else f"{breakeven_day:.2f} units a day"
            flags.append(f"Break-even is {need}, capacity is {capacity:g} units a day.")
        if requested_plan > capacity:
            flags.append(f"Requested plan ({requested_plan:g} a day) exceeds capacity ({capacity:g}); delivered volume capped.")
        if max(requested_ramp) > capacity:
            flags.append(f"Requested year-one ramp peaks at {max(requested_ramp):g} a day; delivered volume capped at {capacity:g}.")
    else:
        flags.append("Capacity unknown; projected delivery and profit are not verified.")
    flags.append("Cash model assumes same-month collection/payment; excludes unspecified tax, refunds, owner labour and financing. Check input scope and payment timing.")
    if year_profit < 0:
        flags.append(f"Year 1 loses money on operations ({money(year_profit, currency, 0)}).")
    if payback_month is None:
        flags.append("The startup spend is not earned back within year 1.")

    return {
        "business": spec.get("business", ""), "unit": spec.get("unit", "unit"), "currency": currency,
        "price": p, "variable_per_unit": var, "contribution": contribution, "contribution_pct": contribution_pct,
        "fixed_monthly": fixed, "startup": startup, "plan_per_day": plan, "margin_at_plan": margin,
        "plan_monthly_profit": plan_profit, "plan_monthly_revenue": plan_revenue, "breakeven_per_day": breakeven_day,
        "breakeven_per_month": breakeven_month, "days_per_month": days,
        "capacity_per_day": capacity, "peak_ramp_per_day": max(ramp),
        "requested_plan_per_day": requested_plan, "requested_peak_ramp_per_day": max(requested_ramp), "year1_revenue": year_revenue,
        "year1_profit": year_profit, "year1_after_startup": after_startup, "payback_month": payback_month,
        "cash_needed": cash_needed, "cash_needed_conservative": cash_needed_conservative, "months": months, "flags": flags, "variable_items": variable_items,
        "fixed_items": fixed_items, "startup_items": startup_items,
    }


def sensitivity(spec, price=None, volume=1.0):
    base = analyse(spec, price=price, volume=volume)
    def stressed(price):
        # A stress scenario increases effective fee cost, not the contractual rate.
        # Use the scenario price for percentage-based costs; stressed cost may exceed price.
        return dict(spec, variable=[dict(label=item.get("label", "Cost"),
              cost=item_cost * 1.15) for item, item_cost in
              zip(spec["variable"], (row["cost"] for row in _items(spec, "variable", price=price)))])
    p = base["price"]
    return [
        ("Base plan", base),
        ("Price -10%", analyse(spec, price=p * 0.9, volume=volume)),
        ("Volume -20%", analyse(spec, price=p, volume=volume * 0.8)),
        ("Unit costs +15%", analyse(stressed(p), price=p, volume=volume)),
        ("Combined downside", analyse(stressed(p * 0.9), price=p * 0.9, volume=volume * 0.8)),
    ]


def _margin(value):
    return "n/a (no revenue)" if value is None else f"{value:.0%}"


def _break_even(value):
    return "unreachable" if math.isinf(value) else f"{math.ceil(value):,}"


def report(spec, model, price=None, volume=1.0):
    m = model
    unit = markdown_text(m["unit"])
    title = markdown_text(m["business"] or "your business")
    currency = m["currency"]

    def amt(value, decimals=2):
        return money(value, currency, decimals)

    lines = [
        f"# Unit economics for {title}", "",
        f"Currency: {currency}. Costs and volumes are the assumptions in the input file.", "",
        f"| Line | Per {unit} |", "| --- | ---: |",
        f"| Price | {amt(m['price'])} |",
    ]
    for item in m["variable_items"]:
        lines.append(f"| {markdown_text(item.get('label', 'Cost'))} | {amt(-float(item['cost']))} |")
    lines += [
        f"| **Contribution** | **{amt(m['contribution'])}** ({m['contribution_pct']:.0%}) |", "",
        f"- **Break-even per month: {_break_even(m['breakeven_per_month'])}.** "
        + ("Average per selling day: " + f"{m['breakeven_per_day']:.4g}." if math.isfinite(m["breakeven_per_day"]) else ""),
        f"- Fixed costs: {amt(m['fixed_monthly'], 0)} a month.",
        f"- At {m['plan_per_day'] * m['days_per_month']:g} sales a month: **{_margin(m['margin_at_plan'])}** operating margin"
        f" and {amt(m['plan_monthly_profit'], 0)} operating profit a month.",
    ]
    if m["capacity_per_day"] is not None:
        lines.append(f"- Capacity: {m['capacity_per_day']:g} a day.")
    lines += [
        "", "## Year 1 by month", "", "| Month | Units per day | Revenue | Operating profit | Cumulative cash |",
        "| ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in m["months"]:
        lines.append(
            f"| {row['month']} | {row['per_day']:g} | {amt(row['revenue'], 0)} | "
            f"{amt(row['profit'], 0)} | {amt(row['cumulative'], 0)} |"
        )
    payback = "no startup spend" if m["payback_month"] == 0 else f"month {m['payback_month']}" if m["payback_month"] is not None else "beyond year 1"
    lines += [
        "", f"- **Year 1 operating profit: {amt(m['year1_profit'], 0)}.**",
        f"- Startup spend: {amt(m['startup'], 0)}. After startup: {amt(m['year1_after_startup'], 0)}.",
        f"- Payback: {payback}. Month-end cash need: **{amt(m['cash_needed'], 0)}**; costs-before-receipts reserve: **{amt(m['cash_needed_conservative'], 0)}**.", "",
        "## Sensitivity", "", "| Scenario | Margin at plan | Break-even per month | Year 1 profit |",
        "| --- | ---: | ---: | ---: |",
    ]
    for name, row in sensitivity(spec, price=price, volume=volume):
        lines.append(f"| {name} | {_margin(row['margin_at_plan'])} | {_break_even(row['breakeven_per_month'])} | {amt(row['year1_profit'], 0)} |")
    if m["flags"]:
        lines += ["", "## Model limits", "", *(f"- {flag}" for flag in m["flags"])]
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("numbers")
    parser.add_argument("--out", help="write the Markdown report here")
    parser.add_argument("--json", action="store_true", help="print machine-readable JSON")
    parser.add_argument("--price", type=float, help="override the unit price")
    parser.add_argument("--volume", type=float, default=1.0, help="multiply the planned volume and ramp")
    args = parser.parse_args(argv)
    try:
        spec = load(args.numbers)
        model = analyse(spec, price=args.price, volume=args.volume)
        if args.json:
            result = {key: value for key, value in model.items() if not key.endswith("_items")}
            for key in ("breakeven_per_day", "breakeven_per_month"):
                if math.isinf(result[key]):
                    result[key] = None
            print(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False))
        else:
            text = report(spec, model, price=args.price, volume=args.volume)
            if args.out:
                write_text(args.out, text)
            else:
                print(text, end="")
    except (ValueError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
