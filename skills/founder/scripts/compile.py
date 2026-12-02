#!/usr/bin/env python3
"""Assemble the Founder reports and compute a verdict from the operating model."""

import argparse
import json
import math
from pathlib import Path
import sys

from report_io import markdown_text, money, write_text
from unit_economics import analyse, number
from evidence_gate import evaluate
from audit_gate import evaluate as audit_evaluate
from deliberation import report_digest, report_snapshot
from lesson_journal import validate_history

SECTIONS = [
    ("summary.md", "Summary", "founder-plan"),
    ("board.md", "What the board said", "founder-board"),
    ("competitors.md", "The competition", "founder-competitors"),
    ("panel/results.md", "The buyer panel", "founder-consumer"),
    ("pricing.md", "Pricing", "founder-pricing"),
    ("offer.md", "The offer", "founder-offer"),
    ("cfo.md", "The numbers", "founder-cfo"),
    ("marketing.md", "Marketing", "founder-marketing"),
    ("brand.md", "Brand", "founder-brand"),
    ("ops.md", "Operations", "founder-ops"),
    ("launch.md", "Launch plan", "founder-launch"),
]


def _read(directory, filename):
    root = Path(directory).resolve()
    path = (root / filename).resolve()
    try:
        path.relative_to(root)
    except ValueError as error:
        raise ValueError(f"{filename} points outside the Founder folder") from error
    try:
        return path.read_text(encoding="utf-8-sig").strip()
    except FileNotFoundError:
        return None


def _strip_h1(text):
    lines = text.splitlines()
    if lines and lines[0].startswith("# "):
        lines = lines[1:]
    return "\n".join("#" + line if line.startswith(("# ", "## ", "### ", "#### ", "##### ")) else line
                     for line in lines).strip()


def _checked_panel(raw):
    panel = json.loads(raw)
    if not isinstance(panel, dict):
        raise ValueError("panel/results.json needs an object")
    for key in ("buys", "passes", "answered"):
        if type(panel.get(key)) is not int or panel[key] < 0:
            raise ValueError(f"panel/results.json needs a nonnegative integer for {key}")
    if not panel["answered"] or panel["buys"] + panel["passes"] != panel["answered"]:
        raise ValueError("panel/results.json has inconsistent answer counts; run panel tally again")
    return panel


def verdict(directory, min_buy_rate=0.25):
    """Legacy return shape. The panel target is for research review only."""
    number(min_buy_rate, "panel review target", 0, 1)
    checks = []
    model = panel = None
    raw = _read(directory, "numbers.json")
    if raw is not None:
        model = analyse(json.loads(raw))
        currency = model["currency"]
        unit = markdown_text(model["unit"])
        contribution = model["contribution"]
        checks.append((contribution > 0, f"Contribution per {unit}: {money(contribution, currency)}."))
        year_profit = model["year1_profit"]
        checks.append((year_profit > 0, f"Year 1 operating profit: {money(year_profit, currency, 0)}."))
        checks.append((model["year1_after_startup"] > 0, f"Year 1 after startup: {money(model['year1_after_startup'], currency, 0)}."))
        checks.append((model["plan_monthly_profit"] > 0, f"Operating profit at planned volume: {money(model['plan_monthly_profit'], currency, 0)}."))
        be, capacity = model["breakeven_per_day"], model["capacity_per_day"]
        checks.append((capacity is not None, "Delivery capacity supplied (assumption, not independently verified)."))
        if capacity is not None:
            point = "unreachable" if math.isinf(be) else f"{be:g}"
            checks.append((be <= capacity, f"Break-even: {point} a day. Capacity: {capacity:g} a day."))
            required = max(model["requested_plan_per_day"], model["requested_peak_ramp_per_day"])
            checks.append((required <= capacity, f"The plan requires up to {required:g} a day. Capacity: {capacity:g} a day."))
    raw_panel = _read(directory, "panel/results.json")
    if raw_panel is not None:
        panel = _checked_panel(raw_panel)
    status = "Incomplete" if model is None else "Profitable" if all(ok for ok, _ in checks) else "Not yet"
    return status, checks, model, panel


def _plan(directory, state, target):
    status, checks, model, panel = state
    idea = _read(directory, "idea.md")
    first = idea.splitlines()[0] if idea else ""
    title = first[2:].strip() if first.startswith("# ") else (model or {}).get("business")
    lines = [f"# {markdown_text(title or 'Your business')} · Business plan", "",
             f"**Operating model: {status}.**", "",
             *(f"- {'✓' if ok else '✗'} {message}" for ok, message in checks)]
    raw_evidence = _read(directory, "demand-evidence.json")
    evidence = evaluate(json.loads(raw_evidence)) if raw_evidence is not None else evaluate({})
    lines += ["", f"**Demand evidence: {evidence['status']}.**",
              "- Operating profitability is conditional arithmetic, not proof of demand or readiness to scale.",
              f"- {evidence['message']}"]
    audit_raw = _read(directory, "audit-packet.json")
    if audit_raw is None:
        lines += ["", "**Audit gate: NOT RUN.** No decision approval; obtain audit findings before a substantive recommendation."]
    else:
        packet = json.loads(audit_raw)
        numbers_raw = _read(directory, "numbers.json")
        if not isinstance(packet, dict) or packet.get("numbers") != (json.loads(numbers_raw) if numbers_raw is not None else None) or packet.get("demand_evidence", {}) != (json.loads(raw_evidence) if raw_evidence is not None else {}):
            lines += ["", "**Audit gate: BLOCKED.** Audit inputs differ from current financial or demand records."]
        elif packet.get("report_digest") != report_digest(report_snapshot(directory, SECTIONS)):
            lines += ["", "**Audit gate: BLOCKED.** Source report sections changed or were not bound to the reviewed packet."]
        elif not validate_history(directory, packet):
            lines += ["", "**Audit gate: BLOCKED.** Saved lessons were not loaded or replayed against this packet."]
        else:
            result = audit_evaluate(packet)
            lines += ["", f"**Audit gate: {result['status']}.**", "- Mechanical checks only; no external verification or launch authorization.",
                      *(f"- {markdown_text(i['code'])}: {markdown_text(i['detail'])}" for i in result['issues'])]
    if not model:
        lines.append("- Add the cost and volume inputs and run /founder-cfo.")
    if model:
        currency = model["currency"]
        unit = markdown_text(model["unit"])
        margin = model["margin_at_plan"]
        margin_text = "n/a (no revenue)" if margin is None else f"{margin:.0%}"
        payback = "no startup spend" if model["payback_month"] == 0 else f"month {model['payback_month']}" if model["payback_month"] is not None else "beyond year 1"
        lines += ["", "| Key number | Value |", "| --- | ---: |",
                  f"| Price | {money(model['price'], currency)} per {unit} |",
                  f"| Profit margin at plan | {margin_text} |",
                  f"| Year 1 after startup | {money(model['year1_after_startup'], currency, 0)} |",
                  f"| Month-end cash needed | {money(model['cash_needed'], currency, 0)} |",
                  f"| Costs-before-receipts reserve | {money(model['cash_needed_conservative'], currency, 0)} |",
                  f"| Payback | {payback} |"]
        if model["capacity_per_day"] is None:
            lines += ["", "Planned capacity was not supplied. Verify delivery capacity before pricing or launch."]
    if panel:
        rate = panel["buys"] / panel["answered"]
        level = "meets" if rate >= target else "is below"
        lines += ["", "## Buyer simulation", "",
                  f"- {panel['buys']} buy · {panel['passes']} pass ({rate:.0%}). This {level} the {target:.0%} review target.",
                  "- Synthetic outputs are not independent respondents, actual orders, or a conversion forecast. Use only to choose objections to test."]
    if idea:
        lines += ["", "## The idea", "", _strip_h1(idea)]
    missing = []
    for filename, heading, prompt in SECTIONS:
        text = _read(directory, filename)
        if text:
            lines += ["", f"## {heading}", "", _strip_h1(text)]
        else:
            missing.append(f"- {heading}: run /{prompt}")
    if missing:
        lines += ["", "## Sections still needed", "", *missing]
    return "\n".join(lines) + "\n"


def compile_plan(directory, min_buy_rate=0.25):
    state = verdict(directory, min_buy_rate)
    return state[0], _plan(directory, state, min_buy_rate)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dir", default="founder")
    parser.add_argument("--min-buy-rate", type=float, default=0.25, help="review target for the optional buyer simulation")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--out")
    args = parser.parse_args(argv)
    try:
        if not Path(args.dir).is_dir():
            raise ValueError("the Founder folder does not exist")
        state = verdict(args.dir, args.min_buy_rate)
        status, checks, _, _ = state
        if args.check:
            print(f"Operating model: {status}")
            for ok, message in checks:
                print(f"  {'✓' if ok else '✗'} {message}")
            print("Conditional operating model only; not permission or evidence to launch or scale.")
            return 0 if status == "Profitable" else 1
        output = args.out or Path(args.dir) / "business-plan.md"
        write_text(output, _plan(args.dir, state, args.min_buy_rate))
        print(f"Operating model: {status}. Wrote {output}")
    except (ValueError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
