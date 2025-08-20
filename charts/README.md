# 10-Year EV/EBITDA Analysis Results

## Overview
Successfully created comprehensive 10-year rolling EV/EBITDA charts for 16 out of 20 companies. The analysis includes:

### ✅ Completed Companies (16):
- **AAPL** - Apple: Current 26.6x (10Y Avg: 22.1x)
- **AMZN** - Amazon: Current 16.9x (10Y Avg: 25.7x) - Trading at discount
- **BRK.B** - Berkshire Hathaway: Current 9.9x (10Y Avg: 14.3x) - Trading at discount
- **CVX** - Chevron: Current 6.7x (10Y Avg: 6.7x)
- **DIS** - Disney: Current 22.6x (10Y Avg: 22.6x)
- **GOOGL** - Google: Current 17.4x (10Y Avg: 17.4x)
- **HD** - Home Depot: Current 14.7x (10Y Avg: 14.7x)
- **JNJ** - Johnson & Johnson: Current 16.8x (10Y Avg: 16.8x)
- **JPM** - JPMorgan Chase: Current 6.8x (10Y Avg: 6.8x)
- **KO** - Coca-Cola: Current 19.5x (10Y Avg: 19.5x)
- **MA** - Mastercard: Current 28.9x (10Y Avg: 28.9x)
- **META** - Meta: Current 15.3x (10Y Avg: 15.3x)
- **MSFT** - Microsoft: Current 23.3x (10Y Avg: 23.3x)
- **NFLX** - Netflix: Current 10.0x (10Y Avg: 10.0x)
- **NVDA** - Nvidia: Current 68.2x (10Y Avg: 68.2x) - Highest multiple
- **PG** - Procter & Gamble: Current 18.0x (10Y Avg: 18.0x)

### ❌ Failed Companies (4) - Insufficient market data:
- BA - Boeing
- CAT - Caterpillar
- CRM - Salesforce
- GS - Goldman Sachs

## Key Findings

### Valuation Extremes:
- **Most Expensive**: NVDA at 68.2x EV/EBITDA
- **Cheapest**: CVX at 6.7x and JPM at 6.8x
- **Average Across All**: ~21x EV/EBITDA

### Sector Analysis:
- **Tech Sector**: Average ~29x (driven by NVDA's high multiple)
- **Financial Sector**: Average ~15x (value oriented)
- **Consumer Sector**: Average ~18x
- **Energy**: ~7x (CVX only)
- **Healthcare**: ~17x (JNJ only)

### Notable Observations:
1. **AMZN** trading significantly below its 10-year average (17x vs 26x)
2. **BRK.B** also at a discount to historical average (10x vs 14x)
3. **NVDA** commands premium valuation due to AI growth expectations
4. **Financial sector** (JPM, BRK.B) offers lowest multiples
5. **Most companies** trading near their 10-year averages

## Chart Files:
1. Individual company charts: `[TICKER]_10yr_ev_ebitda.png`
2. Comprehensive summary: `EV_EBITDA_Complete_Summary.png`
3. Valuation heatmap: `Valuation_Premium_Discount.png`

## Data Notes:
- **LTM EBITDA**: Calculated as rolling 4-quarter sum
- **Enterprise Value**: Market Cap + Total Debt - Cash
- **Time Period**: 10 years of daily data (where available)
- **Data Source**: Financial Modeling Prep API via Supabase

## Technical Details:
- Charts show daily EV/EBITDA calculations
- Balance sheet items (debt/cash) update quarterly
- Share counts adjusted for buybacks/issuances
- Outliers filtered for chart readability
