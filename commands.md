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

Each skill runs a Python script in its own folder. The slash command runs it for you, but you
can also run any of these yourself from the repo root. Options shared by most commands:

- `--json` prints machine-readable output instead of the report.
- `--now "YYYY-MM-DD HH:MM"` pins the clock to a New York time, so you can replay a past day.
- `--offline PATH` reads saved data files instead of fetching from Yahoo, SEC or Nasdaq.
- `--no-write` (or `--dry-run`) looks without saving anything to `trader/`.

All examples use the same sample trade: a TSLA opening-range breakout on 19 Oct 2026, entry
364.18, stop 358.32 (the opening-range midpoint), target 370.04 (1R), flat by 3:55 PM.

---

### `/trader-scanner` (`trader-scanner/scan.py`)

#### `universe`
Downloads Nasdaq Trader's two symbol directories (`nasdaqlisted.txt`, `otherlisted.txt`) and
keeps the US-listed common stocks, ordinary shares and ADRs (about 5,900 tickers). Writes one
`SYMBOL|Name` per line to `trader/universe.txt`, which `daily` and `orb` scan. Run it once a day,
or whenever the file is missing.

- `--out FILE` writes somewhere else. `--no-write` only counts.

```bash
python3 trader-scanner/scan.py universe
```

#### `daily`
The pre-market scan. Reads the last few months of daily closes and flags five setups: a 20-day
closing-high breakout, a bull flag, a reclaim of the 20-day average, oversold, and an oversold
bounce. Writes the hits to `trader/watchlist.json` for `/trader-news` and `/trader-entry`.

- `--symbols A,B` or `--watchlist FILE` scans only those names instead of the whole universe.
- `--limit N` scans the first N names. `--min-price` (default 5) and `--min-volume` (default 1,000,000) filter out thin stocks.
- `--show N` prints the top N hits.

```bash
python3 trader-scanner/scan.py daily                          # whole universe, before 9:30 AM ET
python3 trader-scanner/scan.py daily --symbols TSLA,NVDA,AMD  # just these three
```

#### `orb`
The intraday opening-range breakout scan, on 5-minute bars. The opening range is the high and
low of the first 15 minutes. It first screens the universe cheaply, then confirms up to 200 of the
most traded candidates bar by bar. Run it after about 9:50 AM ET. Writes `trader/watchlist.json`.

- `--at HH:MM` cuts the clock at that time (for example only bars up to 10:15).
- `--or-minutes N` changes the range length (default 15). `--max-confirm N` changes how many candidates are confirmed (0 checks them all).
- Accepts the same `--symbols`, `--watchlist`, `--min-price` and `--min-volume` as `daily`.

```bash
python3 trader-scanner/scan.py orb --at 10:15
python3 trader-scanner/scan.py orb --watchlist trader/watchlist.json --json
```

---

### `/trader-news` (`trader-news/news.py`)

One command, no subcommands. Pulls the latest Yahoo headlines and SEC filings (8-K by default:
earnings, CEO changes, deals, restatements, bankruptcy) for every ticker you watch, plus today's
price move. It remembers what it already showed you (in `trader/state/news.json`), so each run
shows only new items. Exit code 1 means nothing new.

- `--tickers A B` checks these tickers. The default is the watchlist, the plan and the portfolio together.
- `--hours N` ignores items older than N hours. `--all` shows items already seen too.
- `--forms 8-K,10-Q` picks the SEC forms. `--no-sec` gives headlines only. `--no-moves` skips the price line. `--move-pct N` flags a move at least that big.
- `--user-agent "Name email"` sets the contact string SEC asks for.

```bash
python3 trader-news/news.py                          # everything you watch
python3 trader-news/news.py --tickers TSLA --hours 12
```

---

### `/trader-entry` (`trader-entry/entry.py`)

#### `check TICKER`
Tells you the setup's status right now: waiting, triggered or expired. The trigger is the first
completed bar after the opening range that closes above the level; a wick above it does not count.
With `--write` (or when it triggers) it saves the entry to `trader/entry.json` for `/trader-exit`.

- `--setup orb` (default) uses the opening-range high as the level. `--setup level --level X` uses your price.
- `--interval 5m|1m` picks the bar size. `--or-minutes N` sets the range length (default 15).
- `--min-volume-x N` also requires the trigger bar's volume to be N times the average.

```bash
python3 trader-entry/entry.py check TSLA
python3 trader-entry/entry.py check TSLA --setup level --level 371.20 --write
```

#### `watch TICKER`
Polls bar by bar and prints one line per closed bar, until the setup triggers or expires (entries
close at 3:30 PM by default). With `--now` or `--offline` it replays the day instantly on a
simulated clock.

- Takes the same setup options as `check`, plus `--every SECS` (how often to poll) and `--until HH:MM` (when to stop).

```bash
python3 trader-entry/entry.py watch TSLA --every 30 --until 15:30
```

#### `watchlist`
Runs `check` on every hit in `trader/watchlist.json` and prints a status line for each one, so you
see which scanner hits have triggered.

```bash
python3 trader-entry/entry.py watchlist
```

---

### `/trader-exit` (`trader-exit/exit.py`)

#### `plan`
Sets the stop and the target before you enter, and writes `trader/plan.json`, which the time
machine, the budget and the alerts read. By default it reads `trader/entry.json` and uses a stop
at the opening-range midpoint and a target at 2R (twice the risk). It refuses a stop at or above the
entry, a target at or below it, a stop that is too tight to survive the spread, and shorts.

- `--stop or-mid|or-low|price:X|pct:X|atr:K` picks the stop rule. `atr:1.5` puts it 1.5 x the 14-bar ATR under the entry.
- `--target 2R|1R|1.5R|price:X` picks the target.
- `--flat-by HH:MM` sets the time you must be out (default 15:55).
- `--symbol --entry --or-high --or-low` builds a plan by hand, without `entry.json`.
- `--write` saves the plan.

```bash
python3 trader-exit/exit.py plan --stop or-mid --target 1R --write   # the sample trade
python3 trader-exit/exit.py plan --symbol TSLA --entry 364.18 --or-high 362.18 --or-low 354.47
```

#### `show`
Prints the current `trader/plan.json` in plain words: entry, stop, target, risk per share,
reward:risk and flat-by time.

```bash
python3 trader-exit/exit.py show
```

---

### `/trader-timemachine` (`trader-timemachine/timemachine.py`)

#### `run`
Replays the plan before you risk money. It rebuilds the rest of the day 10,000 times from the
stock's own 5-minute bars over the last 60 days, and re-runs the same rule on every past session.
It prints the odds of hitting the target first, the stop first, or neither by the close, the
average R, the history, and a one-line verdict. The default seed is 19, so any run can be repeated.

- Reads `trader/plan.json`, or takes a plan with `--symbol --date --entry --stop --target --entry-time`.
- `--until HH:MM` ends each replay at your flat-by time. `--replays N`, `--seed N` and `--window N` tune the simulation.
- `--write` saves the result to `trader/timemachine.json`.

```bash
python3 trader-timemachine/timemachine.py run --until 15:55 --write
python3 trader-timemachine/timemachine.py run --symbol TSLA --date 2026-10-19 \
    --entry 364.18 --stop 358.32 --target 370.04 --entry-time "10:15 AM"
```

#### `chart`
Draws an ASCII fan chart of the replays: the spread of simulated prices through the rest of the
day.

- `--from [FILE]` charts a saved run (default `trader/timemachine.json`) instead of running again.

```bash
python3 trader-timemachine/timemachine.py chart --from
```

---

### `/trader-budget` (`trader-budget/size.py`)

One command, no subcommands. Sizes the order so that being stopped out loses no more than your max
loss per trade, within your budget and your cash. Reads `trader/plan.json` and
`trader/config.json`, and with `--write` saves the proposed order to `trader/orders.json` for
`/trader-risk`.

- `--budget N` overrides the budget in the config.
- `--limit [PRICE]` makes a limit order at the plan's entry, or at PRICE, instead of a market order.
- Weights mode splits one budget across a list: `--weights AAPL=40,KO=60` or `--targets FILE`, with `--top N`, `--whole-shares` and `--cents`.

```bash
python3 trader-budget/size.py --budget 5000 --write        # with a $50 max loss in the config: 8 TSLA shares
python3 trader-budget/size.py --weights AAPL=40,KO=60 --budget 1000
```

---

### `/trader-risk` (`trader-risk/check.py`)

One command, no subcommands. Checks every order in `trader/orders.json` against your limits and
prints PASS or BLOCK for each. A BLOCK is final: that order never reaches you for a yes. The checks
cover format, asset type, short sales, blocked tickers, order and position size, cash, a required
stop, max loss per trade, reward:risk, daily loss, trades per day, the entry time window, the
pattern-day-trader rule and duplicates. An exit that only reduces a position can only be blocked for
format, asset or a short sale, so getting out is always possible. Verdicts are recorded in
`trader/state/risk.json`.

- `--orders FILE` checks another file. `--config`, `--portfolio`, `--prices` and `--state` override the other inputs.
- `--today YYYY-MM-DD` sets the trading day. `--no-write` checks without recording.

```bash
python3 trader-risk/check.py
python3 trader-risk/check.py --no-write --now "2026-10-19 10:15"
```

---

### `/trader-broker` (`trader-broker/ticket.py`)

This script never places an order itself. It shows tickets and records your decisions. An order
only reaches your broker (Alpaca or Interactive Brokers, paper by default) when trader-risk passed
it today, you typed yes for that one order, and you clicked Allow once on Claude's approval card.

#### `show`
Shows every ticket in plain words, marked READY, NOT READY or BLOCKED. Only READY tickets go to you
for a yes.

- `--index N` shows one ticket.

```bash
python3 trader-broker/ticket.py show
```

#### `approve`
Records your explicit yes for one order. Your exact reply is stored with it.

```bash
python3 trader-broker/ticket.py approve --index 1 --reply "yes"
```

#### `decline`
Records a no for one order, so it is not offered again.

```bash
python3 trader-broker/ticket.py decline --index 1 --reply "no"
```

#### `result`
Records what happened after the broker's approval card: placed, denied or failed, with the broker's
order id and the fill.

```bash
python3 trader-broker/ticket.py result --index 1 --status placed --broker-id ID \
    --filled-qty 8 --filled-price 364.20
```

#### `fill`
Records a fill in `trader/portfolio.json`, such as the target or stop filling later.

```bash
python3 trader-broker/ticket.py fill --symbol TSLA --side sell --qty 8 --price 370.04
```

#### `flatten`
Builds a market sell ticket that closes a position by the flat-by time, so nothing is held
overnight. It replaces `trader/orders.json`; the ticket still goes through `/trader-risk` and your
yes.

```bash
python3 trader-broker/ticket.py flatten --symbol TSLA --qty 8
```

#### `log`
Shows today's decisions: approvals, declines and results.

- `--all` shows every day, not just today.

```bash
python3 trader-broker/ticket.py log
```

---

### `/trader-alerts` (`trader-alerts/alerts.py`)

Each alert rings once, so you are not spammed. It knows NYSE hours, the 2026 and 2027 holidays and
the 1:00 PM early closes.

#### `clock`
Says whether the NYSE is open right now, and when it next opens or closes.

```bash
python3 trader-alerts/alerts.py clock
```

#### `quote [TICKERS]`
Fetches the latest free delayed quotes from Yahoo (or Stooq).

- `--holdings` quotes every ticker in your portfolio and plan.
- `--source yahoo|stooq` picks the source. `--write` saves them to `trader/prices.json` for sizing and the risk check.

```bash
python3 trader-alerts/alerts.py quote TSLA --write
python3 trader-alerts/alerts.py quote --holdings --write
```

#### `add`
Adds an alert rule. Pick one kind per rule:

- `--from-plan` adds three at once from `trader/plan.json`: the stop, the target and "flat by close".
- `--above X`, `--below X`, `--stop X`, `--target X` ring at a price (with `--symbol`).
- `--pct N` rings on an N percent move from the previous close.
- `--at HH:MM` rings at a time of day. `--opening-bell` rings at 9:30.
- Extras: `--label`, `--before-close`, `--date` (that day only), `--rearm`, `--id`.

```bash
python3 trader-alerts/alerts.py add --from-plan
python3 trader-alerts/alerts.py add --symbol KO --pct 3
python3 trader-alerts/alerts.py add --at 15:55 --label "flat by close" --before-close
```

#### `check`
Checks every rule against fresh quotes and the clock, and rings what hit. Exit code 0 means
something rang.

```bash
python3 trader-alerts/alerts.py check
```

#### `list`
Lists every rule and whether it has rung.

```bash
python3 trader-alerts/alerts.py list
```

#### `reset ID`
Re-arms a rule that already rang, so it can ring again.

```bash
python3 trader-alerts/alerts.py reset tsla-plan-stop
```

---

### `/trader-analyst` (`trader-analyst/facts.py`)

One command, no subcommands. Reads each company's reported numbers from SEC EDGAR (XBRL facts from
its 10-Qs and 10-Ks, plus the latest earnings 8-K) and sums up revenue, gross, operating and net
margins, net income and diluted EPS, quarter by quarter, each against the same quarter a year
earlier, with the trailing twelve months.

- `TICKERS...` the companies to read.
- `--quarters N` how many quarters to show (`8` is two years). `--cik CIK` reads a company with no ticker.
- `--no-filings` skips the 8-K and 10-Q links. `--metrics FILE` merges one row per ticker into a JSON file.

```bash
python3 trader-analyst/facts.py TSLA
python3 trader-analyst/facts.py TSLA NVDA AMD --quarters 8 --metrics trader/metrics.json
```

---

### `/trader-pelosi` (`trader-pelosi/ptr.py`)

Reads the stock-trade disclosures (Periodic Transaction Reports, PTRs) that House members file.
They are public filings, often made weeks after the trade.

#### `index`
Lists filings from the House's yearly disclosure index.

- `--member NAME` filters by member. `--since DATE` and `--year YYYY` filter by date. `--limit N` caps the list.

```bash
python3 trader-pelosi/ptr.py index --member pelosi
python3 trader-pelosi/ptr.py index --since 2026-10-01
```

#### `new`
Shows only the PTRs not seen at the last check (the first run shows the last 45 days) and records
them in `trader/state/pelosi.json`. Exit code 1 means nothing new.

- `--read` downloads and reads each new PTR. `--tickers` or `--portfolio` flags trades in stocks you hold. `--dry-run` doesn't record them.

```bash
python3 trader-pelosi/ptr.py new --member pelosi --read
```

#### `fetch DOC_ID`
Downloads one PTR PDF by its document id and reads the trades in it.

```bash
python3 trader-pelosi/ptr.py fetch 20035143
```

#### `parse FILE`
Reads the trade rows from a PTR that you already turned into text with `pdftotext -layout`.

- `--filed DATE` sets the filing date, used to work out how late the disclosure was.

```bash
python3 trader-pelosi/ptr.py parse ptr.txt --filed 2026-08-21 --json
```
