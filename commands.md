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

## Commands inside each skill

Each skill runs a Python script in its own folder. You can run any of these directly from the
repo root, for example `python3 trader-scanner/scan.py daily`. Most commands also take
`--json` (machine-readable output), `--now "YYYY-MM-DD HH:MM"` (pin the clock, New York time)
and `--offline PATH` (read saved data instead of fetching).

### `/trader-scanner` (`trader-scanner/scan.py`)

| Command | What it does | Main options |
|---|---|---|
| `universe` | Downloads Nasdaq Trader's symbol lists into `trader/universe.txt` | `--out`, `--no-write` |
| `daily` | Pre-market scan of daily closes (20-day breakout, bull flag, 20-day average reclaim, oversold, oversold bounce) into `trader/watchlist.json` | `--symbols A,B` or `--watchlist FILE`, `--limit N`, `--min-price`, `--min-volume`, `--show N` |
| `orb` | Opening-range breakouts so far today, on 5-minute bars | same as `daily`, plus `--at HH:MM`, `--until`, `--or-minutes`, `--max-confirm` |

### `/trader-news` (`trader-news/news.py`)

No subcommands: one run pulls headlines, SEC filings and today's move.

| Option | What it does |
|---|---|
| `--tickers A B` | Tickers to check (default: watchlist + plan + portfolio) |
| `--hours N` | Ignore items older than N hours |
| `--all` | Show items already seen too |
| `--forms 8-K,...` | SEC forms to watch |
| `--no-sec` / `--no-moves` | Headlines only / skip the price line |
| `--move-pct N` | Flag a move at least this big |
| `--dry-run` | Don't update the seen-items state |

### `/trader-entry` (`trader-entry/entry.py`)

| Command | What it does | Main options |
|---|---|---|
| `check TICKER` | The setup's status right now: waiting, triggered or expired | `--setup orb\|level`, `--level X`, `--interval 5m\|1m`, `--or-minutes`, `--min-volume-x N`, `--side`, `--write` (saves `trader/entry.json`) |
| `watch TICKER` | Polls bar by bar until it triggers or expires | same as `check`, plus `--every SECS`, `--until HH:MM` |
| `watchlist` | Checks every hit in `trader/watchlist.json` | same as `check`, plus `--watchlist FILE` |

### `/trader-exit` (`trader-exit/exit.py`)

| Command | What it does | Main options |
|---|---|---|
| `plan` | Sets the stop and target before the entry, into `trader/plan.json` | `--stop or-mid\|or-low\|price:X\|pct:X\|atr:K`, `--target 2R\|1R\|price:X`, `--flat-by`, `--symbol --entry --or-high --or-low` (manual plan), `--write` |
| `show` | Prints the current plan | `--plan FILE` |

### `/trader-timemachine` (`trader-timemachine/timemachine.py`)

| Command | What it does | Main options |
|---|---|---|
| `run` | Replays the plan 10,000 times plus every past session the setup fired, and gives odds and a verdict | `--plan FILE` or `--symbol --date --entry --stop --target --entry-time`, `--until HH:MM`, `--replays N`, `--seed N`, `--window N`, `--write` (saves `trader/timemachine.json`) |
| `chart` | ASCII fan chart of the replays | same as `run`, plus `--from [FILE]` to chart a saved run |

### `/trader-budget` (`trader-budget/size.py`)

No subcommands: one run sizes the order.

| Option | What it does |
|---|---|
| `--budget N` | Override the budget in `trader/config.json` |
| `--limit [PRICE]` | Limit order at the plan's entry or at PRICE, instead of market |
| `--write [PATH]` | Write the order to `trader/orders.json` |
| `--weights A=40,B=60` / `--targets FILE` | Weights mode: split a budget across a list |
| `--top N`, `--whole-shares`, `--cents` | Weights-mode sizing controls |

### `/trader-risk` (`trader-risk/check.py`)

No subcommands: one run checks every order and prints PASS or BLOCK.

| Option | What it does |
|---|---|
| `--orders FILE` | Orders to check (default `trader/orders.json`) |
| `--config`, `--portfolio`, `--prices`, `--state` | Override the input files |
| `--today YYYY-MM-DD` | The trading day to check against |
| `--no-write` | Look without recording the verdicts |

### `/trader-broker` (`trader-broker/ticket.py`)

This script never places orders itself; it builds tickets and records your decisions.

| Command | What it does | Main options |
|---|---|---|
| `show` | Shows every ticket, READY or not | `--index N` |
| `approve` | Records your explicit yes for one order | `--index N --reply "yes"` |
| `decline` | Records a no | `--index N` |
| `result` | Records what happened after the broker card | `--index N --status placed\|denied\|failed`, `--broker-id`, `--filled-qty`, `--filled-price` |
| `fill` | Records a fill in `trader/portfolio.json` | `--symbol --side buy\|sell --qty --price` |
| `flatten` | Builds a sell ticket that closes a position by the flat-by time | `--symbol`, `--qty` |
| `log` | Today's decisions | `--all` |

### `/trader-alerts` (`trader-alerts/alerts.py`)

| Command | What it does | Main options |
|---|---|---|
| `clock` | Is the NYSE open, and when it next opens | |
| `quote [TICKERS]` | Latest delayed quotes | `--holdings`, `--source yahoo\|stooq`, `--write` (saves `trader/prices.json`) |
| `add` | Adds an alert rule | one of `--above X`, `--below X`, `--stop X`, `--target X`, `--pct N`, `--opening-bell`, `--at HH:MM`, `--from-plan`; plus `--symbol`, `--label`, `--before-close`, `--date`, `--rearm` |
| `check` | Checks every rule and rings what hit | `--no-write` |
| `list` | Lists the rules | |
| `reset ID` | Re-arms a rule that already rang | |

### `/trader-analyst` (`trader-analyst/facts.py`)

No subcommands: `python3 trader-analyst/facts.py TSLA NVDA`.

| Option | What it does |
|---|---|
| `TICKERS...` | Companies to read |
| `--cik CIK` | Use a CIK instead of a ticker (one company) |
| `--quarters N` | How many quarters to show |
| `--no-filings` | Skip the 8-K and 10-Q links |
| `--metrics FILE` | Merge a row per ticker into this JSON (e.g. `trader/metrics.json`) |

### `/trader-pelosi` (`trader-pelosi/ptr.py`)

| Command | What it does | Main options |
|---|---|---|
| `index` | Lists filings from the yearly House disclosure index | `--member NAME`, `--year YYYY`, `--since DATE`, `--type`, `--limit N` |
| `new` | Filings not seen at the last check | same as `index`, plus `--read` (read each PTR), `--tickers`, `--dry-run` |
| `fetch DOC_ID` | Downloads one PTR PDF and reads it | `--year`, `--filed DATE`, `--tickers` |
| `parse FILE` | Reads trade rows from `pdftotext -layout` text of a PTR | `--filed DATE`, `--tickers` |
