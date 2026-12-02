#!/usr/bin/env python3
"""Compute Van Westendorp price intersections from panel JSON or survey CSV."""

import argparse
from bisect import bisect_left, bisect_right
import csv
import json
import math
from pathlib import Path
import re
from statistics import median
import sys

from report_io import currency_code, money, write_text

KEYS = ("too_cheap", "cheap", "expensive", "too_expensive")


class PricingError(ValueError):
    pass


def _price(value, decimal=".", currency=None):
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, str):
        value = value.strip()
        if value.startswith("$"):
            if currency not in (None, "USD"):
                return None
            value = value[1:].strip()
        elif value.endswith("₽"):
            if currency not in (None, "RUB"):
                return None
            value = value[:-1].strip()
        if decimal == ",":
            pattern = r"\+?(?:\d+|\d{1,3}(?:[ \u00a0\u202f]\d{3})+)(?:,\d+)?"
        else:
            pattern = r"\+?(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d+)?|\+?\.\d+"
        if not re.fullmatch(pattern, value):
            return None
        if decimal == ",":
            value = re.sub(r"[ \u00a0\u202f]", "", value).replace(",", ".")
        else:
            value = value.replace(",", "")
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return result if math.isfinite(result) and result > 0 else None


def _row(mapping, prefix="", decimal=".", currency=None):
    if not isinstance(mapping, dict):
        return None
    row = tuple(_price(mapping.get(prefix + key), decimal, currency) for key in KEYS)
    if None in row or not row[0] <= row[1] <= row[2] <= row[3]:
        return None
    return row


def read(path, decimal=".", delimiter=",", currency=None):
    """Return valid answers and the count excluded for format or order."""
    path = Path(path)
    rows, dropped = [], 0
    if path.is_dir():
        for answer in sorted(path.glob("*.json")):
            if answer.is_symlink() or not answer.is_file():
                dropped += 1
                continue
            try:
                row = _row(json.loads(answer.read_text(encoding="utf-8-sig")), "price_", currency=currency)
            except (ValueError, OSError):
                row = None
            if row:
                rows.append(row)
            else:
                dropped += 1
    elif path.suffix.lower() == ".csv":
        with path.open(newline="", encoding="utf-8-sig") as file:
            table = csv.DictReader(file, delimiter=delimiter)
            if not set(KEYS).issubset(table.fieldnames or []):
                raise PricingError("CSV needs columns: " + ", ".join(KEYS))
            for answer in table:
                row = _row(answer, decimal=decimal, currency=currency)
                if row:
                    rows.append(row)
                else:
                    dropped += 1
    else:
        raise PricingError("give the panel answers folder or a CSV file")
    return rows, dropped


def curves(rows, grid):
    n = len(rows)
    tc, ch, ex, te = [sorted(col) for col in zip(*rows)]
    return (
        [(n - bisect_left(tc, p)) / n for p in grid],
        [(n - bisect_left(ch, p)) / n for p in grid],
        [bisect_right(ex, p) / n for p in grid],
        [bisect_right(te, p) / n for p in grid],
    )


def cross(grid, falling, rising):
    """First intersection of the curves with linear interpolation."""
    previous = rising[0] - falling[0]
    if previous >= 0:
        return grid[0]
    for i, (up, down) in enumerate(zip(rising[1:], falling[1:]), start=1):
        diff = up - down
        if diff >= 0:
            fraction = -previous / (diff - previous)
            return grid[i - 1] + fraction * (grid[i] - grid[i - 1])
        previous = diff
    return grid[-1] if previous >= -1e-12 else None


def analyse(rows, step=None):
    if len(rows) < 5:
        raise PricingError(f"need at least 5 complete answers (got {len(rows)})")
    validated = []
    for row in rows:
        if not isinstance(row, (tuple, list)) or len(row) != 4:
            raise PricingError("each row needs four ordered prices")
        clean = _row(dict(zip(KEYS, row)))
        if clean is None:
            raise PricingError("prices must be finite, positive and ordered")
        validated.append(clean)
    lo = min(row[0] for row in validated)
    hi = max(row[3] for row in validated)
    count = 400
    if step is not None:
        step = _price(step)
        if step is None:
            raise PricingError("step must be finite and positive")
        count = max(1, math.ceil(min(4000, (hi - lo) / step)))
    if hi == lo:
        points = {point: lo for point in ("PMC", "PME", "OPP", "IPP")}
    else:
        grid = [lo + (hi - lo) * (i / count) for i in range(count)] + [hi]
        tc, ch, ex, te = curves(validated, grid)
        points = {
            "PMC": cross(grid, tc, [1 - value for value in ch]),
            "PME": cross(grid, [1 - value for value in ex], te),
            "OPP": cross(grid, tc, te),
            "IPP": cross(grid, ch, ex),
        }
    bounds = points["PMC"], points["PME"]
    valid_range = list(bounds) if None not in bounds and bounds[0] <= bounds[1] else None
    return {"n": len(validated), "points": points, "range": valid_range,
            "median": {key: median(col) for key, col in zip(KEYS, zip(*validated))}}


def report(result, dropped, price=None, currency="USD", provenance="unspecified"):
    def amt(value):
        return money(value, currency)

    points = result["points"]
    lines = [
        "# Price sensitivity", "", f"{result['n']} complete answers, {dropped} excluded. Currency: {currency}.",
        {"simulated": "Source: simulated buyers. Use as hypotheses for a pricing test.",
         "survey": "Source: survey responses. Validate the range with actual purchase behavior.",
         "unspecified": "Source: unspecified. Check how the responses were collected."}[provenance],
        "", "| Point | Price | Intersection |", "| --- | ---: | --- |",
        f"| PMC | {amt(points['PMC'])} | Too cheap vs. not a bargain |",
        f"| OPP | {amt(points['OPP'])} | Too cheap vs. too expensive |",
        f"| IPP | {amt(points['IPP'])} | A bargain vs. expensive |",
        f"| PME | {amt(points['PME'])} | Not expensive vs. too expensive |", "",
        "Median answers: " + ", ".join(f"{key.replace('_', ' ')} {amt(result['median'][key])}" for key in KEYS) + ".",
    ]
    if result["range"] is None:
        lines += ["", "The answers did not establish an ordered acceptable range."]
    else:
        low, high = result["range"]
        lines += ["", f"**Modelled price-sensitivity range (not proof of willingness to pay): {amt(low)} to {amt(high)}.**"]
        if price is not None:
            position = "below" if price < low else "above" if price > high else "inside"
            lines += ["", f"Your current price, {amt(price)}, is **{position}** the modelled range."]
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", help="panel answers folder or survey CSV")
    parser.add_argument("--price", type=float)
    parser.add_argument("--currency", default="USD", help="currency code such as RUB")
    parser.add_argument("--provenance", choices=("survey", "simulated", "unspecified"))
    parser.add_argument("--decimal", choices=(".", ","), default=".")
    parser.add_argument("--separator", choices=(",", ";", "\t"), default=",")
    parser.add_argument("--out")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        currency = currency_code(args.currency)
        if args.price is not None and _price(args.price) is None:
            raise PricingError("the current price must be finite and positive")
        provenance = args.provenance or ("simulated" if Path(args.source).is_dir() else "unspecified")
        if Path(args.source).is_dir() and provenance != "simulated":
            raise PricingError("panel directory provenance must be simulated; real survey requires separate CSV")
        rows, dropped = read(args.source, args.decimal, args.separator, currency=currency)
        result = analyse(rows)
        if args.json:
            print(json.dumps(dict(result, dropped=dropped, currency=currency, provenance=provenance),
                             indent=2, allow_nan=False))
        else:
            text = report(result, dropped, args.price, currency, provenance)
            if args.out:
                write_text(args.out, text)
            else:
                print(text, end="")
    except (ValueError, OSError, csv.Error) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
