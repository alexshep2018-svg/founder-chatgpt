<img src="assets/founder-owl.png" width="104" alt="Founder owl with a ledger and magnifying glass">

# Founder for ChatGPT

Founder helps you decide what to test before committing money to a business idea. Use it to compare published offers, work out what a sale contributes, estimate how much cash you need, and design a small demand test.

Founder replies in English or Russian. Use either language in the same project, or ask for an English report and a Russian customer message. Figures, source dates, and currency stay tied to the business inputs.

## Download and use

1. Download [founder.zip](https://github.com/alexshep2018-svg/founder-chatgpt/raw/refs/heads/main/downloads/founder.zip). The ZIP includes the owl shown above, with both its plugin logo and chat icon configured.
2. Upload the ZIP using Plugin Creator in ChatGPT to create a private installation in your account. The same source includes a compatibility manifest for local Codex plugin installs.
3. Enable **Founder** and ask a business question in plain language. Install it once and use it in either language.

> Assess a basic bike tune-up as a service for an existing repair shop. Show which prices you verified, what the break-even point depends on, and one low-cost way to test demand.

> Оцени услугу базового обслуживания велосипедов для действующей мастерской. Покажи, какие цены ты проверил, при каком объёме работа окупается и как недорого проверить спрос.

## What you can ask for

| Task | What Founder returns |
| --- | --- |
| Assess an idea or offer | The buyer, the problem, a concrete offer, and the assumptions that could change the decision |
| Compare competitors | Local prices and service scope, customer alternatives, seasonal evidence, and data gaps |
| Price a service | Cost per sale and charts for break-even, monthly sensitivity, and the annual cash path |
| Prepare first sales | A customer segment, an outreach draft, and a pilot with a cost limit and stopping rule |
| Review a launch plan | Checks of evidence, finances, demand, operations, logic, and downside, followed by an arbiter's findings |

A focused question uses only the workflow it needs. For decisions about prices, launch, or spending, Founder distinguishes public facts, user inputs, estimates, and unknowns. Simulated buyers help surface objections. Paid demand requires observed orders. The audit scripts verify arithmetic and check the completeness of the review. Source verification depends on access to the original evidence.

## Launch engine (1.6.0)

Use `/founder-target` for reverse profit planning, `/founder-cash` for conditional delayed receipts, `/founder-first-sale` for pilot funnel economics, and `/founder-fast` for a concise review. See [launch workflows](skills/founder/references/launch-engine.md). The three sample inputs in `skills/founder/assets/launch-*.json` are illustrative, not observed demand. The original decision gate still requires verified cash timing; the new calendar does not automatically approve a launch.

## See a real-world example

The bike tune-up walkthrough compares two local shops, a lower-cost safety check and rental. It charts official park activity and models workshop cash needs. Both languages use the same data. The example explains why a small paid cohort gives a wide range for conversion. [English walkthrough](examples/bike-tune-up/README.md) · [Пример на русском](examples/bike-tune-up/README.ru.md)

## Build your own charts

With Matplotlib 3.4+ available in Python, run the chart script on a Founder financial model.

```sh
python3 skills/founder/scripts/charts.py examples/bike-tune-up/numbers.json --language en --out founder/economics.png
```

Set `--language ru` for Russian. The chart labels cash after costs and before receipts within the same month. For an observed sales cohort, the demand checker returns a 95% Wilson interval under binomial assumptions. The interval quantifies sampling uncertainty for that cohort. Changes in channel, season and customer mix need separate observations.

## Run the calculators locally

The scripts use the Python 3.8+ standard library. The chat can explain results in either language. Raw command-line reports and diagnostics use English. Machine-readable field names and status codes are shared across languages.

```sh
python3 skills/founder/scripts/unit_economics.py examples/bike-tune-up/numbers.json --json
python3 skills/founder/scripts/evidence_gate.py examples/bike-tune-up/demand-evidence.json
# This example returns BLOCKED (exit 1).
python3 skills/founder/scripts/audit_gate.py examples/bike-tune-up/audit-packet.json
python3 -m unittest discover -s skills/founder/tests
```

JSON uses a decimal point. For surveys saved with decimal commas, use `--decimal , --separator ';'` and set `--currency` to the actual ISO code. In currency-marked survey cells, the CLI accepts `$` for USD and `₽` for RUB. For other currencies use unmarked numeric cells. Rows with a currency symbol inconsistent with the selected code are excluded and counted.

Released under the [MIT license](LICENSE).
