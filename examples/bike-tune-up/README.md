# Founder example — A $95 bicycle tune-up

[Русская версия](README.ru.md)

> Could a basic bicycle tune-up work as an add-on service for an existing repair shop? Check a real published offer and give me a small test before I spend money.

## Decision

Research first. A $95 tune-up can cover its costs in the model at 12 jobs per month, but the margin shrinks sharply if price, volume, and costs move together. Before buying equipment or paid ads, check the actual time needed per bike and whether customers accept a quote at that price.

## What the local market shows

Start with people near Bar Harbor who own a conventional bike and can leave it for a scheduled service. A visitor who only wants to ride that day, a rider who does their own maintenance, and an e-bike owner who needs a diagnostic have different alternatives. Study those groups separately.

The following public prices were checked on December 2, 2026. All prices are USD. Ask the shop about parts, tax, availability and turnaround before treating any listed price as a quote.

| Alternative | Published price and unit | What the customer gets |
| --- | ---: | --- |
| [Acadia Cycling Base Camp](https://acadiacyclingbasecamp.com/service) | $95 per Basic Tune | Brake and shifting adjustment, chain cleaning and lubrication, torque checks |
| [Bar Harbor Bicycle Shop](https://barharborbike.com/bike-repairs/) | $95 labor per Level 1 Tune-Up | 60-minute package, wheel truing, headset adjustment, external cleaning and lubrication, brake and shifting adjustment |
| [Bar Harbor Bicycle Shop](https://barharborbike.com/bike-repairs/) | $60 labor per Level 0 Safety Check | Walk-in 20-minute inspection and minor adjustments as needed |
| [Bar Harbor Bicycle Shop](https://barharborbike.com/booknow/) | $45 per day per basic rental bike | A day ride with a bike and helmet, with a same-day return deadline |

Two local shops advertise a $95 service. The second explicitly includes wheel truing, and the first lists that work under a separate or higher tier. A $95 entrant should explain precisely what is included and how quickly a quote or pickup can be confirmed. At the same price, a narrower service needs a reason for the customer to choose it, such as a genuinely easier booking or a better actual pickup slot. A rider with one issue may need only an adjustment or safety check. A visitor whose goal is to ride today can rent. Existing job counts, customer mix, and wait times remain unknown.

![Official monthly park recreation visit counts in 2025](acadia-visits.png)

**Season matters.** Acadia National Park registered 4,079,318 recreation visits in 2025. June through September accounted for about 72%. August recorded 844,268 visits and December 11,980. Those records count visits across activities and can include repeat visits. They show when to look for seasonal traffic. The workshop's reachable bike owners and paid orders still need to be counted. Run a peak-season and a shoulder-season test separately, and keep residents and visitors separate when they have different needs. [NPS monthly data](https://irma.nps.gov/Stats/MvcReportViewer.aspx?Park=ACAD&_15=True&_16=True&_18=True&_19=True&_34=False&_35=False&_39=880px&_m=Remote&_r=%2FIRMA+Prod%2FSTATS%2FPark+Specific+Reports%2FRecreation+Visitors+By+Month+%281979+-+Last+Calendar+Year%29) · [Data extract](acadia-visits-2025.csv)

## Scenario for an existing workshop

This model uses the listed price as a benchmark. The workshop already has the required tools, space, and mechanic. The cost and volume figures below are illustrative and do not describe the named business. The proposed buyer is a rider who wants an otherwise serviceable bike checked and adjusted. Quote replacement parts or larger repairs separately.

| Input | Assumption |
| --- | ---: |
| Mechanic time | 54 minutes × $30/hour = $27 per bike |
| Consumables | $5 per bike |
| Payment fee | 3% of sale price |
| Rework allowance | $5 per bike |
| Acquisition | $10 per bike |
| Allocated overhead | $400 per month |
| Setup | $250 once |
| Volume and capacity | 12 per month, capacity 20 per month |

Taxes, refunds, and actual payment schedules still need verification. The conservative reserve models costs paid before receipts within the same month.

| Result | Base scenario | Price −10%, volume −20%, unit costs +15% |
| --- | ---: | ---: |
| Monthly revenue | $1,140.00 | $820.80 |
| Contribution per job | $45.15 | $28.50 |
| Operating profit per month, before omitted costs | $141.80 | −$126.40 |
| Operating margin | 12.4% | −15.4% |
| Whole jobs per month to break even | 9 | 15 |
| Conservative cash reserve | $1,248.20 | $2,587.57 |

The separate decimal calculation agrees with the main model's key figures. At $95, 12 jobs cover $400 of overhead only if total variable costs stay below $61.67 per job. With the other base costs fixed, that leaves about 78 minutes of labor at $30/hour. The working estimate is 54 minutes.

![Charts for break-even, scenario profit, and the 12-month cash balance](economics.png)

**How to read the charts.** The top panel crosses zero between 8 and 9 jobs in the base case. Under combined stress, the threshold moves to 15 jobs. The middle panel makes the differences visible. Lower price alone leaves $31.22 a month, lower volume leaves $33.44, and higher variable costs leave $52.07. Combined, they lose $126.40. The bottom panel shows why a profitable month can still need cash. In the first base month, $250 of setup, $400 of overhead, and $598.20 of variable costs go out before $1,140 comes in. The modeled cash low is −$1,248.20.

A flat 12 jobs a month can understate the cash needed in this market. An illustrative January–December pattern of 4, 4, 5, 7, 10, 19, 20, 20, 19, 18, 12, and 6 jobs still totals 144 jobs. It leaves the same modeled year-end result after setup, $1,451.60, but raises the conservative reserve from **$1,248.20 to $2,242.65**. The low point comes before June receipts. This is a stress test of scheduling, with the monthly counts chosen for illustration.

## What Founder would test

- **Research option.** In one week, use existing workshop time and spend $0 on advertising or equipment. Time up to three routine services already booked by the shop. If owner approval and workshop capacity are in place, record responses to up to ten qualified quotes at $95 during routine customer conversations. The owner tracks price, segment, date, accepted quotes, completed paid jobs, labor minutes, fees, and full refunds.
- **Paid promotion option.** Delay it until there is a measured service time and at least some paid uptake. Paying to acquire customers before either is known makes it harder to tell whether the offer or acquisition channel caused a loss.
- **Decision rule.** Recalculate if jobs routinely take more than 54 minutes. If none of the first ten qualified quotes produces a paid order, review the offer or customer segment before buying traffic. If there are early sales, repeat the test in the same segment and a separate seasonal window before relying on its rate.

### How much demand would be enough?

If there are 30 eligible quotes per month, the base scenario needs **9 retained orders out of 30**, or 30%, to cover modeled monthly overhead. The combined downside needs **15 out of 30**, or 50%. Thirty quotes is a planning input. At six actual orders a month the base scenario loses $129.10, before omitted costs.

No paid cohort was available, so the probability of hitting either target is unknown. To show how sampling uncertainty works, **if** three of ten eligible quotes became retained orders, the observed rate would be 30% and the 95% Wilson interval would be roughly **11–60%**, assuming comparable and independent outcomes. That wide interval is a reason to collect more observations. Any convenience sample, repeated customers, or seasonal shift adds uncertainty beyond the interval.

**Executed checks.** The financial and separate decimal calculators agreed. The demand checker returned `UNVALIDATED`. The pilot gate returned `BLOCKED` with unavailable cash, unverified receipt timing, incomplete cost coverage, and no completed council review. No customer interviews, paid orders, or external actions were carried out. [Model inputs](numbers.json) · [Audit packet](audit-packet.json)

```sh
python3 skills/founder/scripts/charts.py examples/bike-tune-up/numbers.json --out /tmp/founder-economics.png
```
