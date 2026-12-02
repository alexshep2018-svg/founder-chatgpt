# Founder 1.2.0 — audit changes

Baseline: 1.1.0, 11 passing tests. Added regression tests reproduced four assertion failures and three errors (including missing audit module). Fixed missing capacity and startup-loss verdicts, noninteger operating days, misleading zero-startup payback under annual loss, high-rate stress test failure, and margin label. Added six domain review roles and arbiter, frozen-packet SHA-256 binding, veto and completeness checks, separate Decimal arithmetic, explicit cost scope, cash budget and evidence checks, and integration into compiled reports. The audit packet is declarative; it cannot establish source authenticity or prove that independent agents ran. Scale is never approved by the automated gate. All 11 legacy route aliases retained.

Verification: 31 unittest cases, including 500 deterministic randomized financial inputs (base arithmetic and five sensitivity scenarios per input). Python compilation and example model CLI checked. Independent model/agent behavior tests and external security audit not performed. The tool does not verify that all omitted real-world costs are disclosed, source contents are genuine, or that reviewer statements are true. Delayed receipts require a separate cash calendar; simple cash model is same-month only. No external actions or publication authorized.

## 1.3.0 — follow-up audit

Re-ran the previous 31 tests and added 21 regression tests for debate, role conflicts, source report changes, malformed packets, local lesson persistence/replay, and conservative cash reserves. Ran 2,580 deterministic malformed-field mutations of a synthetic packet without an unhandled exception. The 500 randomized financial models and 2,500 stress scenario calculations are included in the existing tests. No live multi-agent behavior tests or external security audit were performed. Public release must exclude private project records and personal email. The journal and audit attestations do not prove independent agent activity or truth; corrections require actual verification. See references/deliberation.md.

## 1.5.0 — charts, local market research and uncertainty

The standard-library suite passed 58 tests. New coverage checks the 95% Wilson
interval for zero, all and refunded orders, prevents interval claims for
simulations, and compares plotted cash lows with the audited model across a
capacity-limited seasonal ramp. Rendered English and Russian charts with
Matplotlib 3.10.8. The bicycle example returned UNVALIDATED for demand and
BLOCKED for pilot readiness, with agreement between both arithmetic paths.
Reviewed the release archive and the public download. Chat UI rendering and
the real business's private records are outside this run.
