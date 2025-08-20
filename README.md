# Financial Charts App - Natural Language Interface

A simple web application that generates financial charts from natural language queries using data from our Supabase financial database.

## Features

- **Natural Language Input**: Type queries in plain English to generate charts
- **Multiple Chart Types**: Automatically detects appropriate chart type (line, bar, scatter, area)
- **Smart Metric Detection**: Recognizes financial metrics like revenue, EBITDA, margins, P/E ratios
- **Company Recognition**: Identifies company tickers mentioned in queries
- **Time Period Handling**: Supports LTM, quarterly, and historical data views
- **Data Quality Notes**: Alerts users to data limitations or conversions (e.g., TSM TWD→USD)

## Getting Started

1. Install dependencies:
   ```bash
   npm install
   ```

2. Start the server:
   ```bash
   npm start
   ```

3. Open your browser to: http://localhost:3000

## Example Queries

Try these natural language queries:

- "Show historical EBITDA bar chart for AAPL, MSFT, GOOGL"
- "Plot PE ratio vs EBITDA margin for all companies"
- "Compare quarterly revenue trends for tech companies"
- "Show TSM valuation metrics"
- "Market cap bar chart for financial sector"
- "Historical net margin trends for AMZN and MSFT"
- "Scatter plot of revenue vs net income for all companies"

## How It Works

1. **Query Parsing**: The app analyzes your natural language input to extract:
   - Chart type preferences (bar, line, scatter, etc.)
   - Financial metrics (revenue, EBITDA, margins, ratios)
   - Company tickers or sectors
   - Time periods (LTM, quarterly, historical)

2. **Data Fetching**: Queries the Supabase database using:
   - `v_ltm_metrics_simple` for current metrics
   - `mv_financials_simple` for historical data
   - Pre-calculated ratios and margins

3. **Chart Generation**: Uses Chart.js to create interactive visualizations

## Supported Metrics

- **Financial Metrics**: revenue, EBITDA, net income, EPS
- **Margins**: EBITDA margin, net margin
- **Valuation**: P/E ratio, market cap, EV/EBITDA
- **Other**: price, volume

## Available Companies

All 21 companies in the database including:
- **Tech**: AAPL, AMZN, CRM, GOOGL, META, MSFT, NFLX, NVDA, TSM
- **Financial**: BRK.B, GS, JPM, MA
- **Industrial**: BA, CAT, HD
- **Consumer**: DIS, KO, PG
- **Energy**: CVX
- **Healthcare**: JNJ

## Data Notes

- TSM financial data has been converted from TWD to USD (÷30)
- All metrics are normalized to USD for comparison
- LTM calculations based on last 4 quarters
- Data quality validation ensures accuracy

## Architecture

```
Frontend (HTML/JS)
    ↓
Express API Server
    ↓
Supabase Database
    ├── mv_financials_simple (materialized view)
    ├── v_ltm_metrics_simple (LTM calculations)
    └── companies (metadata)
```

## Future Enhancements

- AI-powered query understanding (GPT integration)
- More chart types (candlestick, heatmaps)
- Export functionality (PNG, CSV)
- Saved queries and dashboards
- Real-time data updates
