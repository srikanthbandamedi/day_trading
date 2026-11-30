# Installed skill commands

This repo ships 11 Claude Code skills, one folder each (`trader-*/SKILL.md`). Installed as
the `day-trader-skill` plugin they appear as `/day-trader-skill:trader-<name>`; copied into
`~/.claude/skills/` they appear as plain `/trader-<name>`. Every skill writes its output to
the `trader/` folder in your working directory.

## Command list

| Command | What it does | Arguments |
|---|---|---|
| `/trader-scanner` | Chart Scanner. Scans US stocks for setups (20-day breakouts, bull flags, oversold bounces, opening-range breakouts) and writes `trader/watchlist.json`. | `[universe \| daily \| orb] [--at HH:MM]` |
| `/trader-news` | News Monitor. Pulls headlines, SEC 8-Ks and today's move for every watched ticker and flags what moves it. | `[tickers]` |
| `/trader-entry` | Entry Timer. Watches a setup bar by bar and says waiting, triggered or expired. | `[TICKER] [--setup orb\|level] [--interval 5m\|1m]` |
| `/trader-exit` | Exit Planner. Sets the stop and target before you enter and writes `trader/plan.json`. | `[--stop or-mid\|or-low\|price:X\|pct:X\|atr:K] [--target 2R\|1R\|price:X]` |
| `/trader-timemachine` | Time Machine. Replays the plan 10,000 times plus every past time the setup fired, and gives the odds and a verdict. | `[path to plan.json, or TICKER]` |
| `/trader-budget` | Budget Manager. Sizes the position to your budget and max loss per trade, writes `trader/orders.json`. | `[budget in dollars]` |
| `/trader-risk` | Risk Manager. Checks each order against your limits and returns PASS or BLOCK. | `[path to orders.json]` |
| `/trader-broker` | Order Executor. Shows order tickets in plain words and sends approved ones to your broker (paper by default, never without your yes). | `[order number]` |
| `/trader-alerts` | Price Alerts. Rings on a price, stop, target, percent move, time of day or the opening bell; also quotes prices and tells NYSE hours. | `[ticker] [price]` |
| `/trader-analyst` | Earnings Analyst. Reads SEC EDGAR filings and sums up revenue, margins, net income and EPS against a year earlier. | `[tickers]` |
| `/trader-pelosi` | Pelosi Tracker. Reads House members' stock-trade disclosures (PTRs) as they are filed. | `[member name] [--read]` |

## Typical day, in order

`/trader-scanner` → `/trader-news` → `/trader-entry` → `/trader-exit` → `/trader-timemachine`
→ `/trader-budget` → `/trader-risk` → `/trader-broker` → `/trader-alerts`

## Script subcommands behind each skill

Each skill runs a Python script in its folder. Run them directly with `python3 trader-<name>/<script>.py`.

- **trader-scanner** (`scan.py`): `universe`, `daily [--symbols A,B \| --watchlist FILE \| --limit N]`, `orb [--at HH:MM] [--watchlist FILE]`. Flags: `--min-price`, `--min-volume`, `--or-minutes`, `--max-confirm`, `--now`, `--offline`, `--no-write`, `--show N`, `--json`.
- **trader-news** (`news.py`): `[--tickers A B] [--hours N] [--no-sec] [--json]`.
- **trader-entry** (`entry.py`): `check TICKER [--write] [--setup orb\|level --level X] [--interval 1m] [--min-volume-x N]`, `watch TICKER [--until HH:MM] [--every SECS]`, `watchlist`.
- **trader-exit** (`exit.py`): `plan [--stop ...] [--target ...] [--write] [--symbol --entry --or-high --or-low]`, `show`.
- **trader-timemachine** (`timemachine.py`): `run [--write] [--until HH:MM] [--json] [--symbol --date --entry --stop --target --entry-time]`, `chart --from`. Flags: `--replays N`, `--seed N`, `--window N`, `--offline FILE`, `--now`.
- **trader-budget** (`size.py`): `[--write] [--limit [PRICE]] [--json] [--weights A=40,B=60] [--config FILE]`.
- **trader-risk** (`check.py`): `[--json] [--no-write] [--now "YYYY-MM-DD HH:MM"]`.
- **trader-broker** (`ticket.py`): `show`, `approve --index N --reply "yes"`, `result --index N --status ... --broker-id ... --filled-qty --filled-price`, `fill --symbol --side --qty --price`, `flatten --symbol [--qty N]`, `log`.
- **trader-alerts** (`alerts.py`): `clock`, `add` (`--from-plan`, `--opening-bell`, `--symbol X --stop/--target/--pct N`, `--at HH:MM --label ... [--before-close]`), `check`, `quote TICKER\|--holdings [--write]`, `list`, `reset ID`.
- **trader-analyst** (`facts.py`): `TICKERS... [--metrics FILE] [--quarters N] [--json] [--cik CIK]`. See `--help`.
- **trader-pelosi** (`ptr.py`): `index [--member NAME] [--since DATE] [--year YYYY]`, `new --member NAME [--read]`, `fetch DOC_ID`, `parse FILE [--filed DATE] [--json]`.
