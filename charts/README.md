# Uptrend charts

Self-contained HTML chart pages built from Robinhood daily bars. Open either file in a browser; no server or internet connection is needed except for the web font.

| File | What it shows |
|---|---|
| `uptrend-all-5B-2026-12-07.html` | Every stock passing the uptrend scan on Dec 7, 2026 (488 names), ranked by distance to its support trendline |
| `EL-2026-12-07.html` | Estée Lauder on its own |

**Scan rules:** price above the 200-day SMA, 50-day SMA above the 200-day, 50-day average volume over 500K, and market cap over $5B. No index filter and no distance-to-support filter.

**On each chart:** long-term support and resistance trendlines (solid), short-term lines from the last 60 bars (dashed), a horizontal level, 20/50/200-day SMAs, Bollinger Bands (20, 2), VWAP anchored at the year's low, a visible-range volume profile, and monthly classic pivots. RSI 14, MACD 12/26/9, ADX 14 with +DI/−DI, ATR 14 and Ultimate Oscillator (7, 14, 28) and WaveTrend (10, 21) with cross dots appear in panels below. Every ticker links to Finviz.

**Filters:** market cap, 50-day average volume, relative volume, P/E, forward P/E, price vs the 20- and 50-day SMAs, 20-day volatility, RSI, ATR ($ and % of price), distance above the support line, sector, and recent WaveTrend crosses. Only matching stocks appear in the table and charts, and the page remembers your filters.

**Zoom:** use the 1M, 3M, 6M, 1Y and + / − buttons above each chart, or hold Ctrl (⌘ on Mac) or Shift and scroll over a chart. Drag to pan, and double-click to reset.

`src/build5.py` turns saved Robinhood historicals and scan results into the data block, and `src/tpl5.html` is the page template. The input paths in the script point at the working folders used to build these files. Not investment advice.
