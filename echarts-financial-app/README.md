# ECharts Financial Analytics Dashboard

A comprehensive web application for financial data visualization and database stress testing using ECharts and Supabase.

## Features

### Chart Types

1. **Peer Comparison**
   - Revenue comparison across peers
   - Margin analysis (EBITDA and Net margins)
   - Valuation multiples (P/E and EV/EBITDA)
   - Growth metrics comparison

2. **Historical Analysis**
   - Revenue trends over time
   - Profitability evolution
   - Key ratios historical view
   - Quarterly performance metrics

3. **Scatter Analysis**
   - P/E vs Growth rates
   - Margin vs Market Cap
   - EV/EBITDA vs ROE
   - Asset efficiency metrics

4. **Advanced Analytics**
   - Correlation matrix for stock returns
   - Segment revenue breakdown
   - Performance ranking by metrics
   - Rolling valuation trends (daily EV/EBITDA)

### Database Stress Testing

The app includes a comprehensive stress testing feature that tests:
- Large peer comparisons (50+ companies)
- Historical data queries (1000+ records)
- Complex join operations
- Aggregation queries
- Time series data retrieval

## Installation

1. Clone the repository and navigate to the app directory:
```bash
cd echarts-financial-app
```

2. Install dependencies:
```bash
npm install
```

3. Create a `.env` file based on `.env.example`:
```bash
cp .env.example .env
```

4. Update the `.env` file with your Supabase credentials (optional, defaults are provided)

## Running the Application

### Development mode:
```bash
npm run dev
```

### Production mode:
```bash
npm start
```

The application will be available at `http://localhost:3001`

## Usage

1. **Select Companies**: Click on company chips to select/deselect. Use the buttons to select all, clear all, or select by sector.

2. **Choose Chart Type**: Click on any chart suggestion card to generate that visualization.

3. **View Performance Metrics**: Monitor query time, data points, cache hits, and total queries at the bottom of the page.

4. **Run Stress Test**: Click the "Run Stress Test" button to execute comprehensive database performance tests.

5. **Export Charts**: Use the Export PNG button to save any chart as an image.

6. **Fullscreen Mode**: Toggle fullscreen view for better chart visibility.

## Technical Stack

- **Frontend**: ECharts 5.4.3, Tailwind CSS
- **Backend**: Node.js, Express
- **Database**: Supabase (PostgreSQL)
- **Caching**: In-memory cache with 5-minute TTL

## API Endpoints

- `GET /api/companies` - List all companies
- `POST /api/charts/peer-comparison` - Peer comparison data
- `POST /api/charts/historical-trends` - Historical trends data
- `POST /api/charts/ratio-scatter` - Scatter plot data
- `POST /api/charts/valuation-trends` - Valuation trends over time
- `POST /api/charts/segment-analysis` - Company segment breakdown
- `POST /api/charts/performance-ranking` - Top performers by metric
- `POST /api/charts/correlation-matrix` - Stock correlation data
- `POST /api/charts/ev-ebitda-rolling` - Rolling EV/EBITDA data
- `POST /api/charts/forward-pe` - Forward P/E trends
- `GET /api/chart-suggestions` - Available chart types
- `GET /api/stress-test` - Run database stress tests

## Performance Optimization

The app includes several optimization features:
- Server-side caching for frequently accessed data
- Efficient database queries with proper indexing
- Data aggregation at the database level
- Responsive chart rendering with ECharts
- Lazy loading and pagination for large datasets

## Chart Customization

All charts include:
- Interactive tooltips
- Zoom and pan capabilities
- Export functionality
- Responsive design
- Professional styling with gradients and animations
- Watermark for branding [[memory:6619552]]
