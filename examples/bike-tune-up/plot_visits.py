"""Regenerate the two charts from the dated NPS extract in this folder."""
import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter


def main():
    directory = Path(__file__).parent
    with (directory / "acadia-visits-2025.csv").open(newline="", encoding="utf-8") as file:
        values = [int(row["recreation_visits"]) for row in csv.DictReader(file)]
    configs = (
        ("", "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(),
         "Acadia National Park · Recreation visits in 2025",
         "Source: U.S. National Park Service, IRMA. Visits include all activities."),
        (".ru", "Янв Фев Мар Апр Май Июн Июл Авг Сен Окт Ноя Дек".split(),
         "Национальный парк Акадия · Посещения в 2025 г.",
         "Источник: Служба национальных парков США, IRMA. Учтены все виды посещений."),
    )
    for suffix, months, title, footnote in configs:
        fig, ax = plt.subplots(figsize=(10, 4))
        fig.patch.set_facecolor("#F5F7FA")
        fig.subplots_adjust(left=0.09, right=0.96, bottom=0.19, top=0.81)
        fig.text(0.09, 0.885, title, fontsize=18, weight="bold", color="#20334C")
        ax.bar(months, values, color=["#196874" if 5 <= i <= 8 else "#8CA5B8" for i in range(12)])
        ax.yaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{value:,.0f}".replace(",", " ") if suffix else f"{value:,.0f}"))
        ax.set_ylim(0, 960_000)
        ax.tick_params(colors="#49617C")
        ax.grid(axis="y", alpha=0.25)
        ax.set_axisbelow(True)
        ax.spines[["top", "right"]].set_visible(False)
        fig.text(0.09, 0.058, footnote, fontsize=9, color="#49617C")
        fig.savefig(directory / f"acadia-visits{suffix}.png", dpi=150, facecolor=fig.get_facecolor())
        plt.close(fig)


if __name__ == "__main__":
    main()
