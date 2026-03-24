"""
CorrelApp — Python backend
- Real price data via yfinance
- Proper date-based alignment (handles mixed NSE/US calendars)
- Returns daily risk-free rate so frontend can compute proper CAPM alpha
- Auto-opens browser on launch. Bundle with PyInstaller via build.bat.
"""

import sys
import os
import threading
import webbrowser
import time

from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
import yfinance as yf
import numpy as np
import pandas as pd
from datetime import datetime, timedelta

# ── Path resolution ───────────────────────────────────────────────────────────
def resource_path(relative):
    if hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, relative)
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), relative)

app = Flask(__name__, static_folder=resource_path("."))
CORS(app)

PORT = 5000

INDEX_MAP = {
    "NIFTY50":     "^NSEI",
    "SENSEX":      "^BSESN",
    "NIFTYMIDCAP": "^NSEMDCP100",
    "NIFTYBANK":   "^NSEBANK",
    "NIFTYIT":     "^CNXIT",
    "SP500":       "^GSPC",
    "NASDAQ":      "^IXIC",
    "DOWJONES":    "^DJI",
}

GLOBAL_TICKERS = {
    "AAPL","MSFT","GOOGL","GOOG","AMZN","NVDA","META","TSLA","NFLX","AMD",
    "INTC","JPM","BAC","GS","WMT","JNJ","V","MA","UNH","PG","HD","ORCL",
    "PYPL","ADBE","CRM","QCOM","SBUX","DIS","KO","PEP","XOM","CVX","MRK",
    "PFE","ABT","TMO","COST","CSCO","VZ","T",
}

def to_yf_ticker(t: str) -> str:
    t = t.strip().upper()
    if "." in t or t.startswith("^"):
        return t
    if t in GLOBAL_TICKERS:
        return t
    return t + ".NS"

# ── Fetch: returns a date-indexed pandas Series of adjusted closes ────────────
def fetch_price_series(symbol: str, days: int) -> pd.Series:
    end   = datetime.today()
    start = end - timedelta(days=days + 90)   # extra buffer for holidays
    ticker = yf.Ticker(symbol)
    df = ticker.history(
        start=start.strftime("%Y-%m-%d"),
        end=end.strftime("%Y-%m-%d"),
        auto_adjust=True
    )
    if df.empty:
        raise ValueError(f"No data returned for {symbol}")
    series = df["Close"].dropna()
    # Normalise index to date only (strip time/timezone) for clean joining
    series.index = pd.to_datetime(series.index).normalize().tz_localize(None)
    if len(series) < 20:
        raise ValueError(f"Too few data points for {symbol} ({len(series)})")
    return series

# ── Date-based alignment: inner join on dates both series share ───────────────
def align_by_date(*series_list: pd.Series):
    """
    Return list of return arrays aligned on common trading dates.
    Uses inner join so only dates where ALL series have data are kept.
    This correctly handles mixed NSE/US calendars.
    """
    df = pd.concat(series_list, axis=1, join="inner")
    df = df.sort_index()
    # Compute returns on the aligned price DataFrame
    returns_df = df.pct_change().dropna()
    return [returns_df.iloc[:, i].values.tolist() for i in range(returns_df.shape[1])], returns_df.index.tolist()

def aggregate(returns: list, freq: str) -> list:
    if freq == "daily":
        return returns
    step = 5 if freq == "weekly" else 21
    arr  = np.array(returns)
    result = []
    for i in range(0, len(arr) - step + 1, step):
        result.append(float(arr[i:i+step].sum()))
    return result

# ── Routes ────────────────────────────────────────────────────────────────────
@app.route("/")
def index():
    return send_from_directory(resource_path("."), "app.html")

@app.route("/api/ping")
def ping():
    return jsonify({"status": "ok"})

@app.route("/api/fetch", methods=["POST"])
def api_fetch():
    body      = request.get_json()
    index_key = body.get("index", "NIFTY50")
    tickers   = body.get("tickers", [])
    weights   = body.get("weights", [])
    days      = int(body.get("days", 365))
    freq      = body.get("freq", "daily")
    # Risk-free rate: annualised %, sent from frontend (default 7% for India)
    rf_annual = float(body.get("rf_rate", 7.0))

    if not tickers:
        return jsonify({"error": "No tickers provided"}), 400

    index_symbol = INDEX_MAP.get(index_key, "^NSEI")
    errors = {}

    # Fetch index price series
    try:
        idx_series = fetch_price_series(index_symbol, days)
    except Exception as e:
        return jsonify({"error": f"Failed to fetch index ({index_symbol}): {e}"}), 500

    # Fetch each stock price series
    stock_series = {}
    for ticker in tickers:
        yf_sym = to_yf_ticker(ticker)
        try:
            stock_series[ticker] = fetch_price_series(yf_sym, days)
        except Exception as e:
            errors[ticker] = str(e)

    if not stock_series:
        return jsonify({"error": "All tickers failed", "details": errors}), 400

    valid_tickers = list(stock_series.keys())

    # ── Date-based alignment ──────────────────────────────────────────────────
    all_series = [idx_series] + [stock_series[t] for t in valid_tickers]
    aligned_returns, common_dates = align_by_date(*all_series)

    idx_returns_raw    = aligned_returns[0]
    stocks_returns_raw = {t: aligned_returns[i+1] for i, t in enumerate(valid_tickers)}

    # ── Aggregate by frequency ────────────────────────────────────────────────
    idx_agg    = aggregate(idx_returns_raw, freq)
    stocks_agg = {t: aggregate(r, freq) for t, r in stocks_returns_raw.items()}

    # After aggregation lengths may differ by 1 — trim to same length
    min_len = min(len(idx_agg), min(len(v) for v in stocks_agg.values()))
    idx_final    = idx_agg[-min_len:]
    stocks_final = {t: stocks_agg[t][-min_len:] for t in valid_tickers}

    # ── Convert annual risk-free rate to per-period rate ──────────────────────
    ann_periods = {"daily": 252, "weekly": 52, "monthly": 12}
    periods_per_year = ann_periods.get(freq, 252)
    rf_per_period = (rf_annual / 100) / periods_per_year  # e.g. 7% / 252

    stock_stats = []
    for t in valid_tickers:
        w = weights[tickers.index(t)] if t in tickers else 1
        stock_stats.append({
            "ticker":  t,
            "weight":  w,
            "returns": stocks_final[t],
        })

    return jsonify({
        "index_symbol":    index_symbol,
        "index_returns":   idx_final,
        "stocks":          stock_stats,
        "errors":          errors,
        "n_points":        min_len,
        "freq":            freq,
        "rf_per_period":   rf_per_period,      # daily/weekly/monthly rf rate
        "rf_annual":       rf_annual,
        "common_dates":    len(common_dates),   # for diagnostics
    })

# ── Launch ────────────────────────────────────────────────────────────────────
def open_browser():
    time.sleep(1.5)
    webbrowser.open(f"http://localhost:{PORT}")

if __name__ == "__main__":
    print("\n" + "=" * 52)
    print(f"  CorrelApp  →  http://localhost:{PORT}")
    print("  Close this window to stop the app.")
    print("=" * 52 + "\n")
    threading.Thread(target=open_browser, daemon=True).start()
    app.run(port=PORT, debug=False, use_reloader=False)
