# CorrelApp — Index Correlation Engine

A local desktop app for analysing the correlation between a stock index (Nifty 50, Sensex, S&P 500, etc.) and any stock or portfolio of stocks. Pulls **real price data** from Yahoo Finance.

## Features

- **Any ticker** — NSE stocks (BEL, RELIANCE, ZOMATO…), US stocks (AAPL, NVDA…), anything Yahoo Finance knows
- **Portfolio mode** — add multiple stocks with custom weights
- **Proper CAPM alpha** — subtracts configurable risk-free rate (default India 10Y ~7%)
- **Date-aligned series** — inner join on common trading dates, handles mixed NSE/US calendars correctly
- **Key metrics** — Pearson Correlation (ρ), Beta (β), R², Jensen's Alpha, Tracking Error
- **Charts** — Rolling correlation, return scatter plot with regression line, cumulative return comparison
- **Monthly heatmap** — see how correlation shifts month by month
- **Multiple indices** — Nifty 50, Sensex, Nifty Bank, Nifty IT, S&P 500, NASDAQ, Dow Jones
- **Flexible periods** — 3 months to 5 years, daily/weekly/monthly returns

---

## Quick Start

### Option A — Run directly with Python

**1. Install dependencies**
```bash
pip install -r requirements.txt
```

**2. Start the server**
```bash
python server.py
```

Your browser opens automatically at `http://localhost:5000`.

---

### Option B — Build a standalone `.exe` (Windows)

Double-click `build.bat`. It installs everything and builds `dist\CorrelApp.exe`.
After that, just double-click the `.exe` — no Python needed.

---

## How It Works

| File | Role |
|---|---|
| `server.py` | Flask server — fetches & date-aligns prices via `yfinance`, exposes `/api/fetch` |
| `app.html` | Frontend — all charts and UI (Chart.js, vanilla JS) |
| `correlai.spec` | PyInstaller config for building the `.exe` |
| `build.bat` | One-click Windows build script |

The HTML frontend calls `POST /api/fetch` with your selected tickers, index, period, frequency, and risk-free rate. The Python backend fetches adjusted close prices from Yahoo Finance, aligns all series on **common trading dates** (inner join), and returns the data along with the per-period risk-free rate. All the maths (correlation, beta, alpha, etc.) runs in the browser.

---

## Ticker Format

| What you type | What gets fetched |
|---|---|
| `RELIANCE` | `RELIANCE.NS` (NSE) |
| `BEL` | `BEL.NS` (NSE) |
| `AAPL` | `AAPL` (NASDAQ) |
| `BEL.BO` | `BEL.BO` (BSE — add suffix yourself) |

---

## Methodology & Metric Accuracy

### Correlation (ρ) — ✅ High confidence
Pearson correlation computed on real daily/weekly/monthly returns from Yahoo Finance adjusted close prices. If it says 0.82, it is 0.82 for that period. No approximations.

### Beta (β) — ✅ High confidence
Computed as `Cov(Rp − Rf, Ri − Rf) / Var(Ri − Rf)` on excess returns (i.e. returns minus the risk-free rate). This is the correct CAPM beta formulation. A beta of 1.3 means the stock's excess return historically moved 1.3× the index's excess return during the selected period.

### R-Squared — ✅ High confidence
Simply `ρ²`. Represents the fraction of the stock/portfolio's variance explained by index movements. Mathematically exact.

### Alpha (α) — ✅ High confidence (proper CAPM)
Alpha is computed using the full Jensen's alpha formula:

```
α = (Rp − Rf) − β × (Ri − Rf)
```

Where:
- `Rp` = portfolio return
- `Ri` = index return
- `Rf` = risk-free rate (configurable, default 7% p.a. for India)
- `β`  = beta computed on excess returns

This is then annualised. A +5% alpha means the portfolio returned 5% more per year than CAPM predicts given its beta and the risk-free rate. The risk-free rate can be changed in the UI — use India 10Y (~7%), US T-Bill (~4.5%), or set to 0 to turn it off.

**Remaining caveats:**
- Alpha is **backward-looking** — past alpha says nothing about future returns
- Alpha is **period-sensitive** — results vary across different time windows
- This is a **single-factor model** — it does not account for other risk factors (size, value, momentum) as multi-factor models like Fama-French would

### Tracking Error — ✅ High confidence
Annualised standard deviation of daily excess returns (portfolio minus index). Mathematically correct given the aligned series. Only meaningful if the portfolio weights you entered match your actual holdings.

---

## Date Alignment

All series are aligned using an **inner join on common trading dates**. This means only dates where every series — the index and all stocks — has a price are included. This correctly handles:

- **Mixed NSE + US portfolios** — Indian and US markets have different holiday calendars. The inner join discards days where one market is closed and the other is not, ensuring all returns are computed over the same actual calendar days
- **Missing data** — any gaps in individual tickers are handled cleanly

The number of common dates used is shown in the server log as `common_dates`.

---

## Known Limitations

### Single-factor model
Alpha and beta use only the chosen index as the single risk factor. Multi-factor models (Fama-French 3-factor, Carhart 4-factor) would give more precise attribution but are not implemented.

### Data source
All price data comes from Yahoo Finance via `yfinance`. Data quality is generally good but Yahoo Finance occasionally has:
- Missing data points for illiquid stocks
- Split/dividend adjustment errors for older historical data
- Delayed or incorrect data for some NSE tickers

Always cross-check important findings against a primary data source (NSE website, Bloomberg, etc.).

### Survivorship bias
You can only analyse tickers that currently exist on Yahoo Finance. Delisted or merged companies won't be fetchable.

### Past performance
All metrics are descriptive statistics for the chosen historical period — not predictive. Correlation, beta, and alpha can change significantly across different time windows or market regimes.

---

## Requirements

- Python 3.8+
- See `requirements.txt`

## License

MIT

---

## Advanced Analytics

### CVaR — Conditional Value at Risk (Expected Shortfall)

CVaR at 95% confidence answers: *"On my worst 5% of days, what is my average loss?"*

This is computed by:
1. Sorting all daily returns from worst to best
2. Taking the bottom 5% of days
3. Averaging their returns

CVaR is considered superior to VaR (which just gives you the threshold, not the average beyond it). Both 95% and 99% CVaR are shown. Red bars in the return distribution chart highlight the tail.

**Confidence:** ✅ High — pure math on real returns. Only caveat: based on historical distribution, which may not capture future tail events (black swans).

### Active Share

Active Share measures how different your portfolio is from the index:

```
Active Share = (1/2) × Σ|portfolio_weight_i − index_weight_i|
```

- **0%** = you're holding the index exactly (closet indexer)
- **100%** = no overlap with the index at all

**Important:** Index weights used are approximate (based on typical Nifty 50 / S&P 500 market-cap weights). For exact active share you would need live index constituent weights from NSE/Bloomberg.

**Confidence:** ⚠️ Medium — formula is correct, but the index weights are approximations. Treat as a directional indicator rather than a precise number.

### Rolling Beta

Plots how beta changes over the selected period using a sliding window (20D / 60D / 120D). Overlaid with rolling correlation on a dual Y-axis.

The "Current Rolling Beta" card shows the most recent window's beta — useful for seeing if a stock is becoming more or less correlated with the market over time.

**Confidence:** ✅ High — same math as regular beta, applied on a rolling window.
