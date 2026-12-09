# Case study: Personal Finance ETL

**Role:** sole developer and user. A personal project that applies the same practices I use for regulatory reporting
at a bank (repeatable ETL, reconciliation, audit trail) to a household budget.

## Context

I wanted to know, any day of the month, how much I had spent, on what, and whether I would reach payday with money
left. My banks only offer PDF statements and a monthly e-statement by e-mail; budgeting apps don't support them.

## What made it hard

| Challenge | How it was solved |
|---|---|
| **Overlapping downloads.** Each download covers a different date range, and the same transaction appears in several files. | Each transaction is identified by its bank sequence number; when it appears more than once, the most detailed source wins. |
| **Silent misreads.** PDF table extraction can drop or merge a row without any error. | Every file must pass a running-balance check (previous balance + amount = new balance) before it is loaded. |
| **Missing detail.** The monthly e-statement has no counterparty, so it cannot be classified by name. | Its rows fill gaps as *Pending detail* and are replaced automatically when a detailed statement arrives. |
| **Not every movement is spending.** Transfers to my own USD account, refunds, money friends pay back. | Non-operating and netting categories, person detection for QR transfers, and one-off overrides by date and amount. |
| **Two currencies and an FX reset.** Part of the savings is in US dollars; the official rate moved from 6.86 to about 12 in mid-2026. | Every amount is stored in both currencies at the central bank's month-end rate ([bcb-rates-scraper](https://github.com/apardoblacutt/bcb-rates-scraper)). |
| **Rules must be maintainable.** | Rules live in a TOML file, not in code; each transaction records the rule that classified it, and a review queue lists what needs a new rule. |

## Results

- From a new PDF to an updated dashboard in seconds, with a folder watcher; no manual reconciliation.
- A month-end close and forecast view (cash today, bills still due, expected spending, projected balance), refreshed daily in the private version.
- On the synthetic demo: 1,791 rows read from 27 files, 455 duplicates removed, 98.1% classified automatically.

## What I would do next

- A text classifier for the long tail, trained on the rule-labeled history.
- Alerts when a category runs far above its usual level.
