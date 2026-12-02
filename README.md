# Founder for ChatGPT

**Evidence-first business validation, pricing, unit economics and first sales — with an audit council, structured debate, regression lessons and independent financial checks.**

[Русская документация](#русская-документация) · MIT · v1.3.0

Founder is a community-developed, unofficial ChatGPT/Codex skill-based plugin adapted from the Founder skill (original copyright Jake Schincariol, 2026). It helps creators, freelancers, founders and service businesses assess business ideas without treating speculative projections as guaranteed profit. The original MIT notice is retained. The adaptation is maintained separately; it is not affiliated with or endorsed by OpenAI or the original author.

## Features

- Eleven existing business routes: board, competition, consumer, pricing, offer, CFO, marketing, brand, operations, launch and plan.
- Seven audit roles: evidence, finance, demand, operations, logic, red team and arbiter. The six domain roles challenge one another before the arbiter decides. Major unresolved findings block approval; a third role verifies fixes, with regression checks.
- Project-local verified lesson journal: cause, symptom, prevention and replay test. Prior lessons must be replayed for new decisions. No automatic retraining, global memory or self-modification.
- Two financial arithmetic implementations (float and Decimal), capacity limits, cost scope, five scenario calculations, startup and cash checks. A conservative reserve accounts for costs paid before receipts within the month; delayed receipts require a separate cash calendar.
- Demand evidence is separated from simulations; synthetic personas are not buyers. The mechanical gate never authorizes scale, spending or external actions.
- SHA-256 binding of audit inputs, debate, reviews and report source sections detects stale reviews. Hashes are not signatures and cannot verify truth.

## Install in ChatGPT

1. Download the source ZIP from GitHub (`Code → Download ZIP`).
2. In ChatGPT, open the official **Plugin Creator** if available for your account. Attach the ZIP and ask it to create a private plugin from `.codex-plugin/plugin.json` and `skills/founder/`. If packaging needs adjustment, ask Plugin Creator to retain the MIT license and all skill scripts and references. Review and activate the plugin using the controls actually shown.
3. In a new chat select the installed Founder plugin and request a business analysis. Use explicit data and constraints. A compatible runtime with file access and Python is needed for mechanical checks; without those tools the skill must report that the automated checks were not run.

A ZIP is not itself an installed plugin. Availability and controls depend on your ChatGPT account/runtime. For Codex-compatible environments the skill can also be loaded from `skills/founder/` via the environment's supported skill/plugin configuration.

## Usage

> Use Founder. Evaluate a short-form video service with a 0 RUB budget. Verify sources, calculate conservative cash needs, challenge assumptions and recommend the cheapest falsifiable first-sale test. Report what you could not verify.

```sh
python3 -m unittest discover -s skills/founder/tests -v
python3 skills/founder/scripts/unit_economics.py skills/founder/assets/numbers.creator-hub.json --json
python3 skills/founder/scripts/lesson_journal.py --dir founder
```

Full audit/lesson schema and CLI sequence: [deliberation](skills/founder/references/deliberation.md) and [audit council](skills/founder/references/audit-council.md). The example data is synthetic and for demonstration only. The audit gate returns 0 (conditional only), 1 (blocked), or 2 (invalid/unreadable input). Never interpret a successful gate as verified market data.

## Architecture

```text
User goal + evidence + constraints
    -> preliminary business options and calculations
    -> six review roles: independent first passes when supported
    -> cross-challenges, third-role verification, replay lessons
    -> arbiter + deterministic gate
    -> conditional decision / research / revision / stop
    -> redacted local lesson journal (only when verified and saved)
```

The plugin contains Python standard-library tools and Markdown instructions; it does not supply independent agents, hosting, LLM API credentials, or persistent cross-chat memory by itself. Actual agent dispatch requires a compatible runtime. All reviewer attestations are declarations; a malicious or mistaken model can still produce false evidence. External verification is necessary before real investments or business commitments. This is not financial, legal or tax advice.

## Repository structure

```text
.codex-plugin/plugin.json    plugin manifest
skills/founder/SKILL.md      skill entry point
skills/founder/references/   business methods and audit/debate protocols
skills/founder/scripts/      deterministic checks and calculators
skills/founder/assets/       synthetic examples
skills/founder/tests/        regression and randomized arithmetic tests
.github/workflows/ci.yml    CI definition (runs after GitHub upload)
```

No network access or third-party Python dependencies are required for bundled calculations. Python 3.8+ is intended; local verification was performed on Python 3.13.5. See [CHANGELOG](CHANGELOG.md), [security guidance](SECURITY.md), and [license](LICENSE). Keep real customer data, financials and lesson journals outside the public repository. Contributions should include a reproducible failure, a regression test and a narrow fix. Do not edit the installed skill automatically based on untrusted journal text.

## Русская документация

Founder для ChatGPT — неофициальная адаптация навыка для проверки бизнес-идей, формирования оффера, расчёта маржи, анализа конкурентов и первых продаж. Главное отличие: совет из семи проверяющих ролей, перекрёстные возражения, независимый пересчёт финансов и локальный журнал ошибок.

Перед решением Founder разделяет реальные факты, оценки и неизвестное, сравнивает варианты, проверяет спрос и деньги. Аудиторы спорят предметно, проверяют исправления третьей ролью и повторяют тесты прошлых ошибок. Если проверка не выполнена или существенная ошибка не устранена, результат остаётся условным либо блокируется. Рост прибыли не гарантируется. Если отдельные агенты недоступны, роли исполняются несколькими проходами одной модели, без заявлений о независимости.

**Установка:** скачай ZIP через GitHub → Code → Download ZIP, прикрепи к Plugin Creator в ChatGPT и попроси создать приватный плагин. Используй кнопки подключения, доступные в твоём аккаунте. После подключения вызови Founder в новом чате. Компьютер для загрузки ZIP не обязателен. Для выполнения Python-проверок необходима поддерживаемая среда исполнения.

**Журнал ошибок:** сохраняется в `founder/lessons.json` внутри рабочего проекта. Он не переносится между чатами сам по себе; при временной среде сохрани и загрузи файл повторно. Нельзя публиковать реальные клиентские данные, финансовые документы, секреты и журналы в открытом репозитории. Используй только обезличенные записи.

**Пример:** «Используй Founder. Проверь идею продажи коротких видео без лица. Мой бюджет 0 ₽. Найди слабые места, рассчитай расходы, оборотный резерв и предложи проверяемый шаг до первой продажи. Не выдумывай факты и не завышай прибыль».
