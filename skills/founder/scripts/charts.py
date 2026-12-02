#!/usr/bin/env python3
"""Plot volume, downside scenarios and cash timing from a Founder numbers file."""
import argparse
from pathlib import Path
import sys

from unit_economics import load, sensitivity


LABELS = {
    "en": {
        "title": "Business economics",
        "subtitle": "Model scenarios · Capacity and costs come from the inputs",
        "volume": "01   When does the service break even?",
        "jobs": "Completed sales per month",
        "profit": "Monthly operating profit",
        "capacity": "Capacity limit",
        "stress": "02   What moves monthly profit?",
        "cash": "03   How low does cash go before receipts?",
        "month": "Month",
        "cash_note": "Month 0 includes startup costs. The plot starts at zero available cash and pays costs before receipts.",
        "cases": ("Base", "Price −10%", "Volume −20%", "Unit costs +15%", "Combined downside"),
    },
    "ru": {
        "title": "Экономика бизнеса",
        "subtitle": "Сценарии модели · Мощность и расходы взяты из исходных данных",
        "volume": "01   При каком объёме работа окупается?",
        "jobs": "Оплаченных заказов в месяц",
        "profit": "Операционный результат в месяц",
        "capacity": "Предел мощности",
        "stress": "02   Как меняется результат за месяц?",
        "cash": "03   Сколько денег нужно до поступления выручки?",
        "month": "Месяц",
        "cash_note": "В месяце 0 учтены стартовые затраты. Начальный баланс нулевой, расходы оплачиваются до выручки.",
        "cases": ("Базовый", "Цена −10%", "Объём −20%", "Расходы на заказ +15%", "Все три изменения"),
    },
}

PAPER = "#F5F7FA"
INK = "#20334C"
MUTED = "#49617C"
BLUE = "#196874"
RED = "#A93E30"


def cash_points(model):
    """Show the balance after startup, before receipts, and after each month."""
    months, balances = [0], [-model["startup"]]
    for row in model["months"]:
        before_receipts = balances[-1] - row["variable"] - row["fixed"]
        months.extend((row["month"] - 0.5, row["month"]))
        balances.extend((before_receipts, row["cumulative"]))
    return months, balances


def render(spec, output, language):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter, MaxNLocator

    labels = LABELS[language]
    scenarios = [model for _, model in sensitivity(spec)]
    base, downside = scenarios[0], scenarios[-1]
    currency = base["currency"]
    names = labels["cases"]
    colors = (BLUE, "#4C8194", "#4C8194", "#4C8194", RED)

    def format_number(value, _=None):
        text = f"{value:,.4g}" if 0 < abs(value) < 1 else f"{value:,.0f}"
        if language == "ru":
            text = text.replace(",", " ").replace(".", ",")
        return text.replace("-", "−")

    with plt.rc_context({
        "font.family": "DejaVu Sans",
        "font.size": 11,
        "axes.labelcolor": MUTED,
        "axes.edgecolor": "#CBD5E1",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "text.color": INK,
        "grid.color": "#DBE4ED",
    }):
        fig, (volume, stress, cash) = plt.subplots(
            3, 1, figsize=(10, 11), gridspec_kw={"height_ratios": [1, 0.94, 1.12]},
        )
        try:
            fig.patch.set_facecolor(PAPER)
            fig.subplots_adjust(left=0.25, right=0.94, bottom=0.09, top=0.87, hspace=0.68)
            fig.text(0.08, 0.962, labels["title"], fontsize=26, fontweight="bold")
            fig.text(0.08, 0.928, labels["subtitle"], color=MUTED)
            for axis, key in zip((volume, stress, cash), ("volume", "stress", "cash")):
                axis.set_title(labels[key], loc="left", fontweight="bold", pad=10)

            max_jobs = base["capacity_per_day"]
            if max_jobs is None:
                max_jobs = max(1, base["plan_per_day"] * base["days_per_month"] * 1.5)
            else:
                max_jobs *= base["days_per_month"]
                volume.axvline(max_jobs, color=MUTED, linestyle=":", label=labels["capacity"])
            volume.axhline(0, color=INK, linewidth=1)
            for index in (0, -1):
                model = scenarios[index]
                fixed = model["fixed_monthly"]
                volume.plot(
                    [0, max_jobs], [-fixed, max_jobs * model["contribution"] - fixed],
                    color=colors[index], linewidth=2, label=names[index],
                )
                actual_jobs = model["plan_per_day"] * model["days_per_month"]
                volume.scatter(actual_jobs, model["plan_monthly_profit"], color=colors[index], zorder=3)
            volume.set_xlim(0, max(1, max_jobs * 1.06))
            volume.set_xlabel(labels["jobs"])
            volume.set_ylabel(currency)
            volume.xaxis.set_major_locator(MaxNLocator(nbins=7, integer=True))
            volume.yaxis.set_major_formatter(FuncFormatter(format_number))
            volume.grid(axis="y")
            volume.legend(loc="upper left", frameon=False, fontsize=9)

            profits = [model["plan_monthly_profit"] for model in scenarios]
            bars = stress.barh(names, profits, color=colors, height=0.57)
            stress.invert_yaxis()
            stress.axvline(0, color=INK, linewidth=1)
            stress.bar_label(bars, labels=[format_number(x) for x in profits], padding=4, color=INK)
            stress.margins(x=0.25)
            stress.set_xlabel(f'{labels["profit"]} ({currency})')
            stress.xaxis.set_major_formatter(FuncFormatter(format_number))
            stress.grid(axis="x")
            stress.set_axisbelow(True)

            cash.axhline(0, color=INK, linewidth=1)
            for index in (0, -1):
                x, y = cash_points(scenarios[index])
                cash.plot(x, y, color=colors[index], linewidth=2, label=names[index])
                low = min(y)
                cash.scatter(x[y.index(low)], low, color=colors[index], zorder=3)
            cash.legend(loc="best", frameon=False, fontsize=9)
            cash.set_xlabel(labels["month"])
            cash.set_ylabel(currency)
            cash.set_xticks(range(13))
            cash.yaxis.set_major_formatter(FuncFormatter(format_number))
            cash.grid(axis="y")
            fig.text(0.08, 0.035, labels["cash_note"], color=MUTED, fontsize=9)
            output.parent.mkdir(parents=True, exist_ok=True)
            fig.savefig(output, dpi=150, facecolor=fig.get_facecolor())
        finally:
            plt.close(fig)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("numbers")
    parser.add_argument("--out", type=Path, required=True, help="PNG path")
    parser.add_argument("--language", choices=LABELS, default="en")
    args = parser.parse_args(argv)
    if args.out.suffix.lower() != ".png":
        parser.error("--out must end with .png")
    try:
        render(load(args.numbers), args.out, args.language)
    except ImportError as error:
        print(f"Charts need Matplotlib 3.4+ in the Python environment: {error}", file=sys.stderr)
        return 2
    except (OSError, ValueError, ArithmeticError, AttributeError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
