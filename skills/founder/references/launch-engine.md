# Lean launch / Быстрый запуск

## Routing and decision safety

Use `scripts/launch_engine.py` with one JSON input file per mode. It is a
standard-library Python 3.8+ calculator. Do not mix currencies. Use one canonical
set of cost assumptions from the existing unit-economics model; do not enter
fees, refunds or acquisition twice. All results are conditional arithmetic,
not authorizations, verified tax advice, evidence of demand, or independent
review. For material decisions keep the existing evidence and audit gates.
Report any unavailable runtime checks. Raw CLI diagnostics are in English;
explain them in the user's requested language. Do not overwrite project records.

## Target profit / Целевая прибыль

Use [target example](../assets/launch-target.example.json). Price and variable
cost are per sale, fee_rate is a fraction of revenue (0.06 means 6%), fixed and
target_profit are monthly operating amounts; capacity is a whole number of
orders per month or null if unknown. Include all relevant costs and distinguish
startup spending from operating profit. Calculate required whole orders as
ceil((target + fixed)/contribution) when contribution is positive. Show the
capacity status, margin and source of all costs. The target is not a forecast.
When contribution is nonpositive, revise the offer instead of assuming more sales
will cure the loss. For a zero target and zero fixed cost, zero orders may meet
the target without proving any viable operation.

## Cash calendar / Кассовый календарь

Use [cash example](../assets/launch-cash.example.json). Opening cash and startup
are explicit amounts. Each monthly row has sales (invoiced amount, not receipts)
and costs (all cash outflows due that month). Receipt delay is a single integer
from 0 to 12 months. Costs are paid before receipts; the calendar continues until
all modeled receipts arrive. The tail has no NEW costs unless included as explicit
additional monthly rows. Include any due taxes, debt, subscriptions, refunds and
other obligations as costs. Check opening balance and invoices against records.
Mixed deposits, staggered receipts, bad debts and different payment terms are
not modeled: use a verified event-level calendar instead. Reserve is additional
cash beyond the stated opening balance, rounded upward to two decimal places.
The existing audit gate remains conservative; this model does not unlock pilot
approval for delayed receipts. Show cash separately from accounting profit.

## First sale / Первая продажа

Use [funnel example](../assets/launch-funnel.example.json). One cohort of unique
contacts; replies are qualified replies; orders are first paid orders, refunds
are fully refunded orders. Define acquisition cost separately from retained-order
contribution and unrecovered refund loss. A refund loss includes only the real
unrecovered cost, not the already excluded sale revenue. With no retained order,
CAC is undefined; do not report zero. A simulation or assumption is never
observed demand. Observed counts require a dated source reference; authenticate
that source separately and use `evidence_gate.py` for uncertainty intervals.

Seven-day low-cost test: day 1 choose a reachable buyer and a specific paid offer;
day 2 prepare a short message and one demo; days 3–5 contact a small authorized
cohort through one channel; day 6 follow up once where appropriate; day 7 log
replies, retained payments, refund costs, acquisition cost, time and objections.
Default illustrative threshold: ten unique contacts, two qualified replies and
one retained payment; agree a budget and stop rule first. Do not claim a test ran
until evidence is present. No external contact or publication without permission.
If the test fails, diagnose offer, channel, price, or delivery constraints and
change one variable. If it passes, repeat with another cohort before scaling.

## Compact mobile output

For `/founder-fast`, show decision or unknown, three relevant figures with
currency, most material uncertainty, and one next step including budget and
stop rule. A detailed material decision still uses the original audit protocol.
For promotion, one experiment must have a target buyer, message, channel, cap,
measurement window and decision criterion. For short videos include a two-second
hook, narration, shots, timing and one CTA when requested. Avoid claims of
virality, guaranteed profits, automatic agent independence or self-training.

Run from the actual installed skill path:

```bash
python3 scripts/launch_engine.py assets/launch-target.example.json
python3 scripts/launch_engine.py assets/launch-cash.example.json
python3 scripts/launch_engine.py assets/launch-funnel.example.json
python3 -m unittest discover -s tests -p test_launch_engine.py
```
