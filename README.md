# Stock Market Tracker

I built a tracker that collects prices for eight technology stocks and shows a full year of them inside the table. AMD more than doubled over the year, while Oracle lost over a third.

[View the project page](https://gambal2.github.io/stock-market-tracker/)

![Stock Market Tracker](Stock_Market_Tracker_Thumbnail.png)

## The project

The brief puts you at a fast-growing tech startup, where a financial analyst has been looking up stock prices by hand. It takes too long, so the job is to automate it and present the results to management and investors.

The assignment was written for Google Sheets and its `GOOGLEFINANCE` function. I did it in Python, where that function doesn't exist, so I wrote my own version that takes the same inputs and gets its data from Yahoo Finance. Each task in the notebook also shows the matching Google Sheets formula.

The trend column turned out to be the useful part. On December 24, 2026, NVIDIA was up 0.72% for the day, which looks fine on its own. Its chart shows something else: the stock closed at $239.24 on October 6 and $119.22 on December 15, about half.

There are two dashboards as well. One is a single HTML file that opens in any browser, with the prices saved inside it. The other is a Dash app that checks for new prices every minute.

**Tools:** Python, pandas, yfinance, Matplotlib, Plotly, Dash, HTML, CSS, JavaScript

## Objectives, tasks and how I solved them

### Objective 1: Get the real-time stock data

**Create a "Stock" column with 5-10 technology tickers**<br>
I went with eight: Apple, Microsoft, NVIDIA, Alphabet, Meta, Broadcom, AMD and Oracle.

**Add a "Price" column with the current price**<br>
My `googlefinance()` function takes a ticker and the name of what you want, the same way the Sheets one does. I checked its prices, and the volumes too, against Yahoo's own quotes and they matched.

**Add "Name", "ChangePct" and "Volume" with one formula**<br>
In Sheets, `=GOOGLEFINANCE($A2, C$1)` works in every cell because the dollar signs lock the ticker column and the header row. My Python loop uses the same idea and passes each column header to the function.

**Format the data as a table with alternating row colors**<br>
I styled the odd and even rows in pandas, with a green header.

![Stock table with the formula for the selected cell](screenshots/03_objective_1_stock_data.png)

**What I found:** One formula fills the whole table.

### Objective 2: Apply strategic formatting

**Format "Price" as currency with two decimals**<br>
345.670013 became $345.67.

**Show "Volume" in millions without changing the value**<br>
Apple's volume reads 12.93M, but the table still holds 12,929,900. I printed both to be sure. In Sheets, the format is `0.00,,"M"`, where each comma hides three digits.

**Give "ChangePct" a % sign, colors and a dash for zero**<br>
Gains are green with a plus sign, losses are red, and zero shows as a dash. The numbers are already percentages, so I added the % as text. A normal percent format would have multiplied them by 100.

**Bonus: make the green less bright**<br>
The default green is hard to read on a white table. I switched to a darker one.

![Stored values next to the formatted ones](screenshots/04_objective_2_formatting.png)

**What I found:** The table is much easier to read, and none of the numbers underneath changed.

### Objective 3: Visualize the 1-year trend

**Get the first stock's price for the last 365 days**<br>
Apple came back with 250 rows, because markets close on weekends and holidays.

**Return only the "Close" column**<br>
The chart only needs prices, so I dropped the dates.

**Create a sparkline from the close prices**<br>
I drew a small line chart with no axes, sized to fit in a cell.

**Turn the sparkline into a green column chart**<br>
I wrote a `sparkline()` function that draws one column per trading day, then used it for all eight stocks. Each chart runs from that stock's lowest close to its highest. You can compare the shapes, but not the heights from one stock to the next.

![One year of AMD closing prices as green columns](screenshots/05_objective_3_trend.png)

**What I found:** Four stocks finished the year higher and four finished lower. AMD gained 123.13% and Oracle lost 38.56%.

### Final question

**What function did we use to create the 1-year trend chart?**<br>
`SPARKLINE`

## Files

- `Stock_Market_Tracker.ipynb`: every task, with the code and results
- `index.html`: the project page
- `stock_dashboard.html`: the dashboard that opens in a browser
- `stock_dashboard.py`: the live Dash version
- `stock_tracker.py`: the functions the notebook and dashboards share
- `dashboard_template.html`: the layout used to build the HTML dashboard
- `screenshots/`: images of the project page

## Run it yourself

1. Download this repository and keep the files in one folder.
2. Install the libraries with `pip install jupyter -r requirements.txt`.
3. Open `Stock_Market_Tracker.ipynb` and run the cells. This also updates `stock_dashboard.html` with the latest prices.
4. For the live dashboard, run `python stock_dashboard.py` and open http://127.0.0.1:8050.

Prices on the project page are from December 24, 2026. Yahoo Finance data can lag the market a little. This is a learning project, not investment advice.
