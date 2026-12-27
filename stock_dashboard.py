"""Live stock dashboard in Python. Run: python stock_dashboard.py, then open http://127.0.0.1:8050"""
import base64
from datetime import timedelta

import pandas as pd
import plotly.graph_objects as go
from dash import ALL, Dash, Input, Output, State, ctx, dcc, html, no_update

from stock_tracker import (as_of, format_change, format_price, format_volume, get_stocks)

RANGES = {"1M": 30, "3M": 91, "6M": 182, "1Y": 365}
COLUMNS = [("ticker", "Stock"), ("name", "Name"), ("price", "Price"),
           ("changepct", "ChangePct"), ("volume", "Volume")]
NUMERIC = {"price", "changepct", "volume"}
INK, MUTED, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
BLUE, GREEN, RED = "#257de0", "#2f9e44", "#dc3c3d"

CSS = """
*{box-sizing:border-box}body{margin:0;background:#f9f9f9;color:#191919;font:15px/1.45 system-ui,-apple-system,"Segoe UI",sans-serif}
main{max-width:1160px;margin:auto;padding:28px 20px 40px}h1{font-size:26px;margin:0}h2{font-size:16px;margin:0 0 10px}
.muted{color:#666}.up{color:#006c10}.down{color:#c52b2c}
.filters{display:flex;flex-wrap:wrap;gap:12px 24px;align-items:center;margin:20px 0}
.ranges label{display:inline-block;margin-right:14px;cursor:pointer}.ranges input{margin-right:5px}
.pick{width:320px;max-width:100%}
.refresh{font:inherit;padding:7px 14px;border:1px solid #c2c2c2;border-radius:8px;background:#fff;cursor:pointer}
.card{background:#fff;border:1px solid #e7e7e7;border-radius:10px;padding:18px;min-width:0}
.tiles{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin-bottom:14px}.tiles b{display:block;font-size:25px;font-weight:600}
.charts{display:grid;grid-template-columns:3fr 2fr;gap:14px;margin-bottom:14px}
.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;min-width:760px}
th{border-bottom:1px solid #c2c2c2;text-align:left;padding:9px 12px}td{padding:8px 12px;font-variant-numeric:tabular-nums}
th button,td button{font:inherit;font-weight:700;border:0;background:none;padding:0;cursor:pointer;color:inherit}
.n{text-align:right}tbody tr:nth-child(even){background:#f5f7f5}tbody tr.on{background:#e6f0fc}td img{display:block}
@media(max-width:800px){.tiles{grid-template-columns:1fr 1fr}.charts{grid-template-columns:1fr}}
"""

app = Dash(__name__, title="Stock Market Tracker", update_title=None)
app.index_string = app.index_string.replace("{%css%}", "{%css%}<style>" + CSS + "</style>")


def layout():
    """Runs on each page load, so a new visit always starts with current prices."""
    stocks = get_stocks()
    return html.Main([
        dcc.Store(id="stocks", data=stocks),
        dcc.Store(id="sort", data={"key": None, "desc": False}),
        dcc.Interval(id="timer", interval=60_000),
        html.H1("Stock Market Tracker"),
        html.Div(status_text(), id="status", className="muted"),
        html.Div([
            dcc.RadioItems(list(RANGES), "1Y", id="range", inline=True, className="ranges"),
            dcc.Dropdown({s["ticker"]: f"{s['ticker']} - {s['name']}" for s in stocks},
                         stocks[0]["ticker"], id="pick", clearable=False, className="pick"),
            html.Button("Refresh prices", id="refresh", className="refresh"),
        ], className="filters"),
        html.Section(id="tiles", className="tiles"),
        html.Section([
            html.Div([html.H2(id="price-title"),
                      dcc.Graph(id="price", config={"displayModeBar": False})], className="card"),
            html.Div([html.H2(id="moves-title"),
                      dcc.Graph(id="moves", config={"displayModeBar": False})], className="card"),
        ], className="charts"),
        html.Section([
            html.H2("All stocks"),
            html.Div(id="table", className="scroll"),
            html.P("Trend columns show daily closes for the last 365 days, scaled from each "
                   "stock's lowest close to its highest.", className="muted"),
        ], className="card"),
    ])


def status_text():
    return f"Prices as of {as_of()}. Checks for new prices every minute."


def in_range(stock, period):
    """Closing prices for the chosen period, and the percentage change across it."""
    closes = pd.Series(stock["closes"], index=pd.to_datetime(stock["dates"]))
    closes = closes[closes.index >= closes.index[-1] - timedelta(days=RANGES[period])]
    return closes, (closes.iloc[-1] / closes.iloc[0] - 1) * 100


def tone(value):
    return "" if round(value, 2) == 0 else "up" if value > 0 else "down"


def style(fig, height=300):
    fig.update_layout(height=height, margin=dict(l=8, r=8, t=8, b=8), paper_bgcolor="white",
                      plot_bgcolor="white", showlegend=False,
                      font=dict(family="system-ui, sans-serif", size=12, color=MUTED),
                      hoverlabel=dict(bgcolor="white", bordercolor=AXIS, font=dict(color=INK, size=13)))
    return fig


@app.callback(Output("stocks", "data"), Output("status", "children"),
              Input("timer", "n_intervals"), Input("refresh", "n_clicks"), prevent_initial_call=True)
def refresh(_, __):
    try:
        return get_stocks(), status_text()
    except Exception as error:  # keep the last good prices on screen and say so
        app.logger.warning("Price refresh failed: %s", error)
        return no_update, "Could not get new prices. Showing the last ones loaded."


@app.callback(Output("pick", "value"), Input({"stock": ALL}, "n_clicks"), Input("moves", "clickData"),
              prevent_initial_call=True)
def choose(clicks, bar):
    if ctx.triggered_id == "moves":
        return bar["points"][0]["y"] if bar else no_update
    return ctx.triggered_id["stock"] if ctx.triggered_id and any(clicks) else no_update


@app.callback(Output("sort", "data"), Input({"sort": ALL}, "n_clicks"), State("sort", "data"),
              prevent_initial_call=True)
def change_sort(clicks, sort):
    if not ctx.triggered_id or not any(clicks):
        return no_update
    key = ctx.triggered_id["sort"]
    return {"key": key, "desc": not sort["desc"] if key == sort["key"] else key in NUMERIC}


@app.callback(Output("tiles", "children"), Output("price", "figure"), Output("price-title", "children"),
              Output("moves", "figure"), Output("moves-title", "children"),
              Input("stocks", "data"), Input("pick", "value"), Input("range", "value"))
def draw_charts(stocks, ticker, period):
    stock = next(s for s in stocks if s["ticker"] == ticker)
    closes, move = in_range(stock, period)

    def tile(label, value, note, note_class="muted", value_class=""):
        return html.Div([html.Span(label, className="muted"), html.B(value, className=value_class),
                         html.Span(note, className=note_class)], className="card")

    tiles = [
        tile("Price", format_price(stock["price"]),
             f"{format_change(stock['changepct'])} since previous close", tone(stock["changepct"]) or "muted"),
        tile(f"Change over {period}", format_change(move), f"From {format_price(closes.iloc[0])}",
             value_class=tone(move)),
        tile("Highest and lowest close", format_price(closes.max()), f"Low {format_price(closes.min())}"),
        tile("Volume", format_volume(stock["volume"]), "Latest trading day"),
    ]

    price = style(go.Figure(go.Scatter(x=closes.index, y=closes, mode="lines", line=dict(color=BLUE, width=2),
                                       hovertemplate="<b>$%{y:,.2f}</b><extra></extra>")))
    price.update_layout(hovermode="x unified")
    price.update_xaxes(showgrid=False, linecolor=AXIS, hoverformat="%b %-d, %Y")
    price.update_yaxes(gridcolor=GRID, zeroline=False, tickprefix="$", nticks=6)

    moves = sorted(((s["ticker"], in_range(s, period)[1]) for s in stocks), key=lambda m: m[1])
    names, values = zip(*moves)
    bars = style(go.Figure(go.Bar(
        x=values, y=names, orientation="h", width=0.5, cliponaxis=False,
        marker=dict(color=[GREEN if v >= 0 else RED for v in values], cornerradius=4),
        text=[format_change(v) for v in values], textposition="outside", textfont=dict(color=INK),
        hovertemplate="<b>%{text}</b> %{y}<extra></extra>")))
    low, high = min(0, *values), max(0, *values)
    room = (high - low or 1) * 0.28  # space for the labels past each bar end
    bars.update_xaxes(visible=False, range=[low - (room if low < 0 else 0), high + (room if high > 0 else 0)])
    bars.update_yaxes(ticksuffix="  ", tickvals=names,
                      ticktext=[f"<b>{n}</b>" if n == ticker else n for n in names])
    bars.add_vline(x=0, line=dict(color=AXIS, width=1))
    return tiles, price, f"{stock['name']}: closing price, {period}", bars, f"Price change, {period}"


@app.callback(Output("table", "children"), Input("stocks", "data"), Input("pick", "value"),
              Input("sort", "data"))
def draw_table(stocks, ticker, sort):
    key, desc = sort["key"], sort["desc"]
    if key:
        stocks = sorted(stocks, key=lambda s: s[key], reverse=desc)
    arrow = " ↓" if desc else " ↑"
    head = [html.Th(html.Button(label + (arrow if k == key else ""), id={"sort": k}),
                    className="n" if k in NUMERIC else "") for k, label in COLUMNS]
    rows = [html.Tr([
        html.Td(html.Button(s["ticker"], id={"stock": s["ticker"]})),
        html.Td(s["name"]),
        html.Td(format_price(s["price"]), className="n"),
        html.Td(format_change(s["changepct"]), className=f"n {tone(s['changepct'])}"),
        html.Td(format_volume(s["volume"]), className="n"),
        html.Td(html.Img(src="data:image/svg+xml;base64," + base64.b64encode(s["spark"].encode()).decode(),
                         alt=f"{s['name']} 1-year price trend")),
    ], className="on" if s["ticker"] == ticker else "") for s in stocks]
    return html.Table([html.Thead(html.Tr(head + [html.Th("1-year trend")])), html.Tbody(rows)])


app.layout = layout

if __name__ == "__main__":
    app.run(debug=False, port=8050)
