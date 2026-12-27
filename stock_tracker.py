"""Shared code for the stock tracker: prices, number formats, sparklines, HTML export.

Run `python stock_tracker.py` to rebuild stock_dashboard.html with the latest prices.
"""
import json
import time
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import yfinance as yf

TICKERS = ["AAPL", "MSFT", "NVDA", "GOOGL", "META", "AVGO", "AMD", "ORCL"]
HERE = Path(__file__).parent
CACHE_SECONDS = 50  # the live dashboard refreshes every 60 seconds
_cache = {}


def _load(ticker):
    """Return (daily prices for the last 365 days, quote details), cached briefly."""
    hit = _cache.get(ticker)
    if hit and time.time() - hit[0] < CACHE_SECONDS:
        return hit[1], hit[2]
    stock = yf.Ticker(ticker)
    history = stock.history(start=date.today() - timedelta(days=365), auto_adjust=False)
    history = history.dropna(subset=["Close"])
    if len(history) < 2:
        raise RuntimeError(f"No price data returned for {ticker}. Check the ticker and your connection.")
    details = stock.history_metadata
    _cache[ticker] = (time.time(), history, details)
    return history, details


def googlefinance(ticker, attribute="price"):
    """Python stand-in for =GOOGLEFINANCE(ticker, attribute).

    attribute: "name", "price", "changepct", "volume" (single values) or
    "close" (Date and Close for the last 365 days). Not case-sensitive.
    As in Google Sheets, changepct is in percentage points: 1.5 means 1.5%.
    """
    history, details = _load(ticker)
    close = history["Close"]
    match attribute.lower():
        case "name":
            return details.get("longName") or details.get("shortName") or ticker
        case "price":
            return float(close.iloc[-1])
        case "changepct":
            return float((close.iloc[-1] / close.iloc[-2] - 1) * 100)
        case "volume":
            return int(history["Volume"].iloc[-1])
        case "close":
            table = close.reset_index()
            table["Date"] = table["Date"].dt.tz_localize(None)
            return table
    raise ValueError(f"Unknown attribute: {attribute}")


def quote_time(ticker):
    """Time of the latest trade, in the exchange's time zone."""
    return pd.Timestamp(_load(ticker)[1]["regularMarketTime"])


# Number formats: these change how a value is shown, never the value itself.

def format_price(value):
    return f"${value:,.2f}"


def format_volume(value):
    return f"{value / 1e6:,.2f}M"


def format_change(value):
    rounded = round(value, 2)
    return "-" if rounded == 0 else f"{rounded:+.2f}%"


def sparkline(closes, color="#2f9e44", width=180, height=36):
    """SVG column chart. Columns run from the lowest close to the highest."""
    closes = list(closes)
    low, high = min(closes), max(closes)
    span = (high - low) or 1
    step = width / len(closes)
    path = ""
    for i, value in enumerate(closes):
        bar = 1.5 + (value - low) / span * (height - 1.5)
        path += f"M{i * step:.2f} {height}v-{bar:.1f}h{step * 0.85:.2f}v{bar:.1f}z"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="0 0 {width} {height}"><path fill="{color}" d="{path}"/></svg>')


def get_stocks(tickers=TICKERS):
    """Everything the dashboards need, as a list of plain dictionaries."""
    stocks = []
    for ticker in tickers:
        table = googlefinance(ticker, "close")
        stocks.append({
            "ticker": ticker,
            "name": googlefinance(ticker, "name"),
            "price": googlefinance(ticker, "price"),
            "changepct": googlefinance(ticker, "changepct"),
            "volume": googlefinance(ticker, "volume"),
            "dates": table["Date"].dt.strftime("%Y-%m-%d").tolist(),
            "closes": table["Close"].round(4).tolist(),
            "spark": sparkline(table["Close"]),
        })
    return stocks


def as_of(tickers=TICKERS):
    latest = max(quote_time(t) for t in tickers)
    return f"{latest:%b} {latest.day}, {latest.year}, {latest.hour % 12 or 12}:{latest:%M %p} ET"


def build_html(output="stock_dashboard.html", tickers=TICKERS):
    """Write a self-contained dashboard that opens offline in any browser."""
    data = json.dumps({"asOf": as_of(tickers), "stocks": get_stocks(tickers)}).replace("</", "<\\/")
    template = (HERE / "dashboard_template.html").read_text(encoding="utf-8")
    path = HERE / output
    path.write_text(template.replace("__DATA__", data), encoding="utf-8")
    return path


if __name__ == "__main__":
    print("Saved", build_html())
