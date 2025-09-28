const express = require('express');
const { createClient } = require('@supabase/supabase-js');
const cors = require('cors');
require('dotenv').config();

const app = express();
const port = process.env.PORT || 3001;

// Supabase configuration
const supabase = createClient(
  process.env.SUPABASE_URL || 'https://oszqfdvozfojbvunerdw.supabase.co',
  process.env.SUPABASE_ANON_KEY || 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4'
);

// Middleware
app.use(cors());
app.use(express.json());
app.use(express.static('public'));

// Enhanced cache with different TTLs for different data types
const cache = new Map();
const CACHE_TTL = {
  STATIC: 24 * 60 * 60 * 1000,  // 24 hours for historical data
  DYNAMIC: 5 * 60 * 1000,        // 5 minutes for current data
  METADATA: 60 * 60 * 1000       // 1 hour for company metadata
};

// Helper function to get cached data with appropriate TTL
async function getCachedData(key, fetchFunction, ttlType = 'DYNAMIC') {
  const cached = cache.get(key);
  const ttl = CACHE_TTL[ttlType];
  
  if (cached && Date.now() - cached.timestamp < ttl) {
    return cached.data;
  }
  
  const data = await fetchFunction();
  cache.set(key, { data, timestamp: Date.now() });
  return data;
}

// Get all companies with their info - optimized
app.get('/api/companies', async (req, res) => {
  try {
    const data = await getCachedData('companies', async () => {
      const { data: companies, error } = await supabase
        .from('companies')
        .select('id, ticker, name, sector, industry, mkt_cap')
        .order('ticker');
      
      if (error) throw error;
      return companies;
    }, 'METADATA');
    
    res.json({ success: true, data });
  } catch (error) {
    console.error('Error fetching companies:', error);
    res.status(500).json({ success: false, error: error.message });
  }
});

// Optimized peer comparison using pre-computed views
app.post('/api/charts/peer-comparison', async (req, res) => {
  try {
    const { companies, metrics, period = 'ltm' } = req.body;
    
    if (!companies || companies.length === 0) {
      return res.status(400).json({ success: false, error: 'No companies specified' });
    }
    
    // Use the optimized view that already has all calculations
    const { data, error } = await supabase
      .from('v_ltm_metrics_simple')
      .select(`
        ticker,
        company_name,
        ltm_revenue,
        ltm_ebitda,
        ltm_net_income,
        ebitda_margin_ltm,
        net_margin_ltm,
        pe_ratio_ltm,
        mkt_cap,
        last_updated
      `)
      .in('ticker', companies);
    
    if (error) throw error;
    
    // Simple formatting without recalculation
    const chartData = {
      companies: data.map(d => d.ticker),
      series: metrics.map((metric, index) => ({
        name: formatMetricName(metric),
        type: 'bar',
        data: data.map(d => {
          switch (metric) {
            case 'revenue': return (d.ltm_revenue || 0) / 1e9;
            case 'ebitda': return (d.ltm_ebitda || 0) / 1e9;
            case 'ebitda_margin': return d.ebitda_margin_ltm || 0;
            case 'net_margin': return d.net_margin_ltm || 0;
            case 'pe_ratio_ltm': return d.pe_ratio_ltm || 0;
            default: return 0;
          }
        }),
        itemStyle: {
          borderRadius: [4, 4, 0, 0],
          color: getSeriesColor(index)
        }
      })),
      legendData: metrics.map(m => formatMetricName(m))
    };
    
    res.json({ success: true, data: chartData });
  } catch (error) {
    console.error('Error in peer comparison:', error);
    res.status(500).json({ success: false, error: error.message });
  }
});

// Optimized historical trends - use database views instead of manual calculations
app.post('/api/charts/historical-trends', async (req, res) => {
  const startTime = Date.now();
  try {
    const { companies, metric, periodType = 'quarterly', years = 5 } = req.body;
    
    const startDate = new Date();
    startDate.setFullYear(startDate.getFullYear() - years);
    
    let query;
    
    // For metrics that are pre-computed daily
    if (['pe_ratio', 'ev_to_ebitda', 'enterprise_value', 'roe'].includes(metric)) {
      // Use computed_metrics table directly
      const { data: companyData, error: compError } = await supabase
        .from('companies')
        .select('id, ticker')
        .in('ticker', companies);
      
      if (compError) throw compError;
      
      const companyMap = {};
      companyData.forEach(c => { companyMap[c.id] = c.ticker; });
      
      const { data, error } = await supabase
        .from('computed_metrics')
        .select('company_id, date, value')
        .in('company_id', companyData.map(c => c.id))
        .eq('metric_name', metric)
        .gte('date', startDate.toISOString().split('T')[0])
        .order('date');
      
      if (error) throw error;
      
      // Transform to expected format
      const transformedData = data.map(d => ({
        ticker: companyMap[d.company_id],
        period_end: d.date,
        [metric]: d.value
      }));
      
      const chartData = formatHistoricalData(transformedData, metric);
      return res.json({ 
        success: true, 
        data: chartData,
        performance: {
          queryTime: Date.now() - startTime,
          recordCount: data.length,
          cacheHit: false
        }
      });
    }
    
    // For financial statement metrics, use the materialized view
    const columns = ['ticker', 'period_end', 'period_type'];
    
    // Map metrics to actual column names in the view
    const metricColumn = {
      'revenue': 'revenue',
      'ebitda': 'ebitda',
      'net_income': 'net_income',
      'eps': 'eps',
      'ebitda_margin': 'ebitda_margin',
      'net_margin': 'net_margin'
    };
    
    if (metricColumn[metric]) {
      columns.push(metricColumn[metric]);
    }
    
    const { data, error } = await supabase
      .from('mv_financials_simple')
      .select(columns.join(', '))
      .in('ticker', companies)
      .eq('period_type', periodType)
      .gte('period_end', startDate.toISOString().split('T')[0])
      .order('period_end', { ascending: true });
    
    if (error) throw error;
    
    const chartData = formatHistoricalData(data, metric);
    
    res.json({ 
      success: true, 
      data: chartData,
      performance: {
        queryTime: Date.now() - startTime,
        recordCount: data.length,
        cacheHit: false
      }
    });
  } catch (error) {
    console.error('Error in historical trends:', error);
    res.status(500).json({ success: false, error: error.message });
  }
});

// Simplified scatter plot using pre-computed metrics
app.post('/api/charts/ratio-scatter', async (req, res) => {
  try {
    const { xMetric, yMetric, companies = [], sector = null } = req.body;
    
    let query = supabase
      .from('v_ltm_metrics_simple')
      .select(`
        ticker,
        company_name,
        ${xMetric},
        ${yMetric},
        mkt_cap
      `);
    
    if (companies.length > 0) {
      query = query.in('ticker', companies);
    } else if (sector) {
      const { data: sectorCompanies } = await supabase
        .from('companies')
        .select('ticker')
        .eq('sector', sector);
      
      query = query.in('ticker', sectorCompanies.map(c => c.ticker));
    }
    
    const { data, error } = await query;
    if (error) throw error;
    
    const chartData = {
      data: data.map(record => ({
        value: [record[xMetric] || 0, record[yMetric] || 0],
        name: record.ticker,
        company: record.company_name,
        itemStyle: { color: getCompanyColor(record.ticker) }
      })),
      xAxis: formatMetricName(xMetric),
      yAxis: formatMetricName(yMetric)
    };
    
    res.json({ success: true, data: chartData });
  } catch (error) {
    console.error('Error in scatter plot:', error);
    res.status(500).json({ success: false, error: error.message });
  }
});

// Use database function for correlation calculation
app.post('/api/charts/correlation-matrix', async (req, res) => {
  try {
    const { companies, period = '1Y' } = req.body;
    
    // Call database function instead of calculating in Node.js
    const { data, error } = await supabase.rpc('calculate_returns_correlation', {
      p_tickers: companies.slice(0, 10),
      p_period: period
    });
    
    if (error) throw error;
    
    res.json({ 
      success: true, 
      data: {
        tickers: data.tickers,
        matrix: data.correlation_matrix
      }
    });
  } catch (error) {
    console.error('Error in correlation matrix:', error);
    res.status(500).json({ success: false, error: error.message });
  }
});

// Segment analysis - optimized
app.post('/api/charts/segment-analysis', async (req, res) => {
  try {
    const { company, years = 3 } = req.body;
    
    const startDate = new Date();
    startDate.setFullYear(startDate.getFullYear() - years);
    
    const { data, error } = await supabase
      .from('segment_data')
      .select(`
        segment_name,
        segment_type,
        period_end,
        revenue,
        operating_income
      `)
      .eq('ticker', company)
      .gte('period_end', startDate.toISOString().split('T')[0])
      .order('period_end, segment_name');
    
    if (error) throw error;
    
    if (!data || data.length === 0) {
      return res.json({ 
        success: false, 
        error: 'No segment data available',
        fallbackChart: 'revenue-breakdown'
      });
    }
    
    // Group by period and segment
    const periods = [...new Set(data.map(d => d.period_end))].sort();
    const segments = [...new Set(data.map(d => d.segment_name))];
    
    const series = segments.map(segment => ({
      name: segment,
      type: 'line',
      stack: 'total',
      areaStyle: {},
      emphasis: { focus: 'series' },
      data: periods.map(period => {
        const record = data.find(d => d.period_end === period && d.segment_name === segment);
        return record ? record.revenue / 1e9 : 0;
      })
    }));
    
    res.json({ success: true, data: { periods, series } });
  } catch (error) {
    console.error('Error in segment analysis:', error);
    res.status(500).json({ success: false, error: error.message });
  }
});

// Performance ranking using database aggregation
app.post('/api/charts/performance-ranking', async (req, res) => {
  try {
    const { metric = 'revenue_growth', sector = null, limit = 20 } = req.body;
    
    // Use database function for ranking calculation
    const { data, error } = await supabase.rpc('get_performance_ranking', {
      p_metric: metric,
      p_sector: sector,
      p_limit: limit
    });
    
    if (error) throw error;
    
    const chartData = {
      companies: data.map(d => d.ticker),
      values: data.map(d => d.value),
      metric: formatMetricName(metric)
    };
    
    res.json({ success: true, data: chartData });
  } catch (error) {
    console.error('Error in performance ranking:', error);
    res.status(500).json({ success: false, error: error.message });
  }
});

// Simplified EV/EBITDA rolling chart
app.post('/api/charts/ev-ebitda-rolling', async (req, res) => {
  try {
    const { companies, days = 252 } = req.body;
    
    const startDate = new Date();
    startDate.setDate(startDate.getDate() - days);
    
    const { data, error } = await supabase
      .from('computed_metrics')
      .select(`
        company_id,
        date,
        value,
        companies!inner(ticker)
      `)
      .in('companies.ticker', companies)
      .eq('metric_name', 'ev_to_ebitda')
      .gte('date', startDate.toISOString().split('T')[0])
      .order('date');
    
    if (error) throw error;
    
    // Group by ticker
    const seriesMap = {};
    data.forEach(record => {
      const ticker = record.companies.ticker;
      if (!seriesMap[ticker]) {
        seriesMap[ticker] = {
          name: ticker,
          type: 'line',
          smooth: true,
          data: []
        };
      }
      seriesMap[ticker].data.push([record.date, record.value]);
    });
    
    res.json({ 
      success: true, 
      data: {
        series: Object.values(seriesMap),
        dates: [...new Set(data.map(d => d.date))].sort()
      }
    });
  } catch (error) {
    console.error('Error in EV/EBITDA rolling:', error);
    res.status(500).json({ success: false, error: error.message });
  }
});

// Forward P/E trends - simplified
app.post('/api/charts/forward-pe', async (req, res) => {
  try {
    const { companies, years = 2 } = req.body;
    
    const startDate = new Date();
    startDate.setFullYear(startDate.getFullYear() - years);
    
    const { data, error } = await supabase
      .from('analyst_estimates')
      .select(`
        ticker,
        estimate_date,
        eps_estimate,
        period_end
      `)
      .in('ticker', companies)
      .gte('estimate_date', startDate.toISOString().split('T')[0])
      .order('estimate_date');
    
    if (error) throw error;
    
    // Get current prices
    const { data: priceData, error: priceError } = await supabase
      .from('companies')
      .select('ticker, price')
      .in('ticker', companies);
    
    if (priceError) throw priceError;
    
    const priceMap = {};
    priceData.forEach(p => { priceMap[p.ticker] = p.price; });
    
    // Calculate forward P/E
    const seriesMap = {};
    data.forEach(est => {
      if (!seriesMap[est.ticker]) {
        seriesMap[est.ticker] = {
          name: est.ticker,
          type: 'line',
          smooth: true,
          data: []
        };
      }
      
      const price = priceMap[est.ticker];
      if (price && est.eps_estimate) {
        const forwardPE = price / est.eps_estimate;
        seriesMap[est.ticker].data.push([est.estimate_date, forwardPE]);
      }
    });
    
    res.json({ 
      success: true, 
      data: {
        series: Object.values(seriesMap),
        dates: [...new Set(data.map(e => e.estimate_date))].sort()
      }
    });
  } catch (error) {
    console.error('Error in forward P/E:', error);
    res.status(500).json({ success: false, error: error.message });
  }
});

// Helper functions - simplified
function formatHistoricalData(data, metric) {
  const companiesData = {};
  data.forEach(record => {
    if (!companiesData[record.ticker]) {
      companiesData[record.ticker] = [];
    }
    companiesData[record.ticker].push(record);
  });
  
  const dates = [...new Set(data.map(d => d.period_end))].sort();
  
  const series = Object.entries(companiesData).map(([ticker, records], index) => {
    const values = dates.map(date => {
      const record = records.find(r => r.period_end === date);
      if (!record) return null;
      
      let value = record[metric];
      
      // Convert to appropriate units
      if (['revenue', 'ebitda', 'net_income', 'enterprise_value'].includes(metric)) {
        value = value ? value / 1e9 : null;
      }
      
      return value;
    });
    
    return {
      name: ticker,
      type: 'line',
      smooth: true,
      data: values,
      connectNulls: true,
      lineStyle: { color: getSeriesColor(index), width: 2 },
      symbol: 'circle',
      symbolSize: 4
    };
  });
  
  return { dates, series };
}

function formatMetricName(metric) {
  const names = {
    'revenue': 'Revenue ($B)',
    'ebitda': 'EBITDA ($B)',
    'net_income': 'Net Income ($B)',
    'ebitda_margin': 'EBITDA Margin (%)',
    'net_margin': 'Net Margin (%)',
    'pe_ratio': 'P/E Ratio',
    'pe_ratio_ltm': 'P/E Ratio (LTM)',
    'ev_to_ebitda': 'EV/EBITDA',
    'ev_ebitda_ltm': 'EV/EBITDA (LTM)',
    'enterprise_value': 'Enterprise Value ($B)',
    'roe': 'Return on Equity (%)',
    'eps': 'Earnings Per Share ($)',
    'market_cap': 'Market Cap ($B)',
    'revenue_growth': 'Revenue Growth (%)',
    'ebitda_growth': 'EBITDA Growth (%)'
  };
  
  return names[metric] || metric.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
}

function getSeriesColor(index) {
  const colors = [
    '#5470c6', '#91cc75', '#fac858', '#ee6666', '#73c0de',
    '#3ba272', '#fc8452', '#9a60b4', '#ea7ccc', '#8085e9'
  ];
  return colors[index % colors.length];
}

function getCompanyColor(ticker) {
  const colors = {
    'AAPL': '#A8DADC', 'GOOGL': '#457B9D', 'MSFT': '#1D3557',
    'AMZN': '#F1FAEE', 'META': '#E63946', 'NVDA': '#2A9D8F',
    'TSLA': '#E76F51', 'TSM': '#264653', 'JPM': '#F4A261', 'BRK.B': '#E9C46A'
  };
  
  return colors[ticker] || '#' + Math.floor(Math.random()*16777215).toString(16);
}

// Stress test endpoint - optimized to use database functions
app.get('/api/stress-test', async (req, res) => {
  const tests = [];
  const startTime = Date.now();
  
  try {
    // Test 1: Large peer comparison using view
    const test1Start = Date.now();
    const { data: peerData, error: peerError } = await supabase
      .from('v_ltm_metrics_simple')
      .select('ticker, ltm_revenue, ebitda_margin_ltm, pe_ratio_ltm')
      .limit(50);
    
    tests.push({
      name: 'Large Peer Comparison (View)',
      duration: Date.now() - test1Start,
      rowCount: peerData?.length || 0,
      status: peerError ? 'error' : 'success',
      error: peerError?.message
    });
    
    // Test 2: Historical data using materialized view
    const test2Start = Date.now();
    const { data: histData, error: histError } = await supabase
      .from('mv_financials_simple')
      .select('ticker, period_end, revenue, ebitda')
      .eq('period_type', 'quarterly')
      .gte('period_end', '2022-01-01')
      .limit(500);
    
    tests.push({
      name: 'Historical Data (Materialized View)',
      duration: Date.now() - test2Start,
      rowCount: histData?.length || 0,
      status: histError ? 'error' : 'success',
      error: histError?.message
    });
    
    // Test 3: Computed metrics
    const test3Start = Date.now();
    const { data: metricsData, error: metricsError } = await supabase
      .from('computed_metrics')
      .select('company_id, date, metric_name, value')
      .eq('metric_name', 'pe_ratio')
      .gte('date', '2023-01-01')
      .limit(250);
    
    tests.push({
      name: 'Computed Metrics Query',
      duration: Date.now() - test3Start,
      rowCount: metricsData?.length || 0,
      status: metricsError ? 'error' : 'success',
      error: metricsError?.message
    });
    
    const totalDuration = Date.now() - startTime;
    const avgDuration = totalDuration / tests.length;
    const successCount = tests.filter(t => t.status === 'success').length;
    
    res.json({
      success: true,
      totalDuration,
      tests,
      summary: {
        totalTests: tests.length,
        successCount,
        avgDuration: avgDuration.toFixed(2),
        totalRows: tests.reduce((sum, t) => sum + t.rowCount, 0),
        performance: avgDuration < 100 ? 'excellent' : avgDuration < 200 ? 'good' : 'needs optimization'
      }
    });
    
  } catch (error) {
    res.status(500).json({
      success: false,
      error: error.message,
      tests,
      duration: Date.now() - startTime
    });
  }
});

// Chart suggestions - static data with proper caching
app.get('/api/chart-suggestions', async (req, res) => {
  const suggestions = await getCachedData('chart-suggestions', async () => {
    return [
      {
        category: 'Peer Comparison',
        charts: [
          { id: 'peer-revenue', name: 'Revenue Comparison', description: 'Compare revenue across peers' },
          { id: 'peer-margins', name: 'Margin Analysis', description: 'EBITDA and Net margins comparison' },
          { id: 'peer-valuation', name: 'Valuation Multiples', description: 'P/E and EV/EBITDA ratios' },
          { id: 'peer-growth', name: 'Growth Metrics', description: 'Revenue and EBITDA growth rates' }
        ]
      },
      {
        category: 'Historical Analysis',
        charts: [
          { id: 'hist-revenue', name: 'Revenue Trends', description: 'Historical revenue over time' },
          { id: 'hist-profitability', name: 'Profitability Trends', description: 'Margins and profits evolution' },
          { id: 'hist-ratios', name: 'Ratio Evolution', description: 'Key ratios over time' },
          { id: 'hist-quarterly', name: 'Quarterly Performance', description: 'Quarter-over-quarter metrics' }
        ]
      },
      {
        category: 'Scatter Analysis',
        charts: [
          { id: 'scatter-pe-growth', name: 'P/E vs Growth', description: 'Valuation vs growth rates' },
          { id: 'scatter-margin-size', name: 'Margin vs Size', description: 'Profitability vs market cap' },
          { id: 'scatter-ev-performance', name: 'EV/EBITDA vs ROE', description: 'Valuation vs performance' },
          { id: 'scatter-efficiency', name: 'Asset Efficiency', description: 'Revenue/Assets vs ROA' }
        ]
      },
      {
        category: 'Advanced Analytics',
        charts: [
          { id: 'correlation-matrix', name: 'Correlation Matrix', description: 'Stock price correlations' },
          { id: 'segment-breakdown', name: 'Segment Analysis', description: 'Revenue by business segment' },
          { id: 'ranking-performance', name: 'Performance Ranking', description: 'Top performers by metric' },
          { id: 'rolling-valuation', name: 'Rolling Valuations', description: 'Daily EV/EBITDA trends' }
        ]
      }
    ];
  }, 'STATIC');
  
  res.json({ success: true, suggestions });
});

app.listen(port, () => {
  console.log(`🚀 Optimized ECharts Financial App running on http://localhost:${port}`);
  console.log('✅ Using pre-computed database views');
  console.log('✅ Eliminated redundant calculations');
  console.log('✅ Implemented smart caching strategy');
});










