# Detailed market and financial report

Use this workflow for a detailed evaluation, pricing decision, launch plan, or
an explicit request for charts. For a narrow question, answer the question
and add a chart only if it clarifies a material tradeoff.

## Market evidence

1. Define one buyer, location or delivery radius, service and time window.
2. Compare direct competitors, substitutes and doing nothing. Start with
   first-party sources and use public statistics for context. Try to find
   three to five comparable offers. A smaller verified set is acceptable
   when data is sparse. State what was searched and what remains missing.
3. For each price, show the date, currency, unit, work included, and the most
   relevant conditions (parts, tax, lead time or service area). Keep different
   service tiers visible. Define a price range only for comparable offers.
4. Look for an observable demand signal, such as paid orders, a matched
   conversion cohort, or seasonal counts. Name its denominator and what it
   represents. Footfall, search interest and public prices can suggest where
   and when to test. They do not measure orders or willingness to pay.
5. Explain the buyer's alternatives, why they might choose this offer, what
   could make them leave, and which claim would change the decision. For
   multiple segments or seasons, design separate measurements for each.

## Uncertainty and probability

Show retained first paid orders over unique contacts from the same
source, timeframe and offer. Use `scripts/evidence_gate.py` for the
reported cohort. Its `observed_cohort_interval` is a 95% Wilson binomial
interval, conditional on independent, comparable outcomes. Include
both counts. Discuss selection, repeat customers, season, acquisition
channel, refunds, and sample size before generalizing. Repeat a cohort
when behavior may vary across periods or channels. A confidence interval
does not measure the probability that a plan is profitable. Do not assign
a numerical probability to a scenario without a measured and defensible
model. When there are no observed counts, show what would have to be true
to reach break-even, plus one experiment that can measure it.

Start with base, adverse and favorable assumptions when supported. Show
their source or rationale, time period, and caps. The standard calculator
also supports a fixed sensitivity sweep of price, volume and costs.
Compare individual and combined changes. Include the lowest cash point,
price floor or order threshold, and the input to measure first. Do not
attach likelihoods to illustrative scenarios.

## Charts

Take chart data from the same verified inputs and calculations as the report.
Label both axes, scale, currency and period. Mark the zero line and capacity
where applicable. Distinguish observed series from simulations. A bar chart
of comparable prices or a seasonal series may be more helpful than an extra
financial chart. Include a sentence below each chart explaining the decision.
Give the exact values behind the chart in text or a compact table.

For financials, the chart command below creates one standalone PNG with
profit against order volume, monthly sensitivity, and the year's cash path.
Use the same language as the report. It requires local Matplotlib 3.4+.
The calculators and audit scripts still run with the Python standard library.

```sh
python3 "<skill>/scripts/charts.py" founder/numbers.json --language en --out founder/economics.png
```

Set `--language ru` for Russian. When a plotting tool is available in chat,
use it to render financial charts or a chart of measured demand. If plotting
is unavailable, include precise chart values and a short plain-text comparison.
Never imply that a chart was rendered if it was not.

## Deliver the decision

Lead with the decision and what could change it. Then show the customer and
market, the reasons the offer might work or fail, and the numbers behind the
charts. End with the strongest unresolved issue, a test with an owner, period
and maximum spend, and conditions for proceeding or stopping. On follow-up,
compare new observations against the previous test without pooling unlike
cohorts. Record only verified corrections in the project journal under the
existing deliberation rules.
