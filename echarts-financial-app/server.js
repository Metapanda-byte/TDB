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

// Cache for performance
const cache = new Map();
const CACHE_TTL = 5 * 60 * 1000; // 5 minutes

// Helper function to get cached data
async function getCachedData(key, fetchFunction) {
  const cached = cache.get(key);
  if (cached && Date.now() - cached.timestamp < CACHE_TTL) {
    return cached.data;
  }
  
  const data = await fetchFunction();
  cache.set(key, { data, timestamp: Date.now() });
  return data;
}

// Get all companies with their info
app.get('/api/companies', async (req, res) => {
  try {
    const data = await getCachedData('companies', async () => {
      const { data: companies, error } = await supabase
        .from('companies')
        .select('*')
        .order('ticker');
      
      if (error) throw error;
      return companies;
    });
    
    res.json({ success: true, data });
  } catch (error) {
    console.error('Error fetching companies:', error);
    res.status(500).json({ success: false, error: error.message });
  }
});

// Get peer comparison data
app.post('/api/charts/peer-comparison', async (req, res) => {
  try {
    const { companies, metrics, period = 'ltm' } = req.body;
    
    if (!companies || companies.length === 0) {
      return res.status(400).json({ success: false, error: 'No companies specified' });
    }
    
    console.log('Peer comparison request:', { companies, metrics, period });
    
    // Use existing v_ltm_metrics_simple view
    const { data, error } = await supabase
      .from('v_ltm_metrics_simple')
      .select('*')
      .in('ticker', companies);
    
    if (error) {
      console.error('Database error:', error);
      throw error;
    }
    
    console.log('Retrieved data:', data?.length, 'records');
    
    // Format data for ECharts
    const chartData = formatPeerComparisonData(data, metrics);
    
    res.json({ success: true, data: chartData });
  } catch (error) {
    console.error('Error in peer comparison:', error);
    res.status(500).json({ success: false, error: error.message });
  }
});

// Get historical trends data
app.post('/api/charts/historical-trends', async (req, res) => {
  const startTime = Date.now();
  try {
    const { companies, metric, periodType = 'quarterly', years = 5 } = req.body;
    
    console.log('Historical trends request:', { companies, metric, periodType, years });
    
    const startDate = new Date();
    if (years < 1) {
      // For periods less than a year, use months
      startDate.setMonth(startDate.getMonth() - Math.round(years * 12));
    } else {
      startDate.setFullYear(startDate.getFullYear() - Math.floor(years));
    }
    
    let data, error;
    
    // Handle different metrics based on data availability
    if (['revenue', 'ebitda', 'net_income', 'eps', 'ebitda_margin', 'net_margin'].includes(metric)) {
      // Basic financial metrics from mv_financials_simple
      const columns = ['ticker', 'period_end', 'period_type', 'revenue', 'ebitda', 'net_income', 'eps'];
      
      const result = await supabase
        .from('mv_financials_simple')
        .select(columns.join(', '))
        .in('ticker', companies)
        .eq('period_type', periodType)
        .gte('period_end', startDate.toISOString().split('T')[0])
        .order('period_end', { ascending: true });
      
      data = result.data;
      error = result.error;
      
    } else if (['pe_ratio', 'ev_to_ebitda', 'enterprise_value', 'roe'].includes(metric)) {
      // Valuation metrics from pre-calculated computed_metrics table
      const result = await getComputedMetricsData(companies, metric, startDate);
      data = result.data;
      error = result.error;
      
    } else {
      // Try direct column access for other metrics
      const columns = ['ticker', 'period_end', 'period_type', metric];
      
      const result = await supabase
        .from('mv_financials_simple')
        .select(columns.join(', '))
        .in('ticker', companies)
        .eq('period_type', periodType)
        .gte('period_end', startDate.toISOString().split('T')[0])
        .order('period_end', { ascending: true });
      
      data = result.data;
      error = result.error;
    }
    
    if (error) {
      console.error('Database error:', error);
      throw error;
    }
    
    console.log('Retrieved historical data:', data?.length, 'records');
    
    // Calculate additional metrics if needed
    const enhancedData = data.map(record => {
      const base = { ...record };
      
      // Calculate margins
      if (record.revenue && record.revenue > 0) {
        base.ebitda_margin = record.ebitda ? (record.ebitda / record.revenue) * 100 : null;
        base.net_margin = record.net_income ? (record.net_income / record.revenue) * 100 : null;
      }
      
      return base;
    });
    
    const chartData = formatHistoricalData(enhancedData, metric);
    
    const queryTime = Date.now() - startTime;
    console.log(`Historical query completed in ${queryTime}ms`);
    
    res.json({ 
      success: true, 
      data: chartData,
      performance: {
        queryTime,
        recordCount: data.length,
        cacheHit: queryTime < 50 // Assume cache hit if very fast
      }
    });
  } catch (error) {
    console.error('Error in historical trends:', error);
    res.status(500).json({ success: false, error: error.message });
  }
});

// Helper function to get pre-calculated metrics from computed_metrics table
async function getComputedMetricsData(companies, metric, startDate) {
  try {
    console.log('Getting computed metrics data for:', { companies, metric });
    
    // First get company IDs for the tickers
    const { data: companyData, error: compError } = await supabase
      .from('companies')
      .select('id, ticker')
      .in('ticker', companies);
    
    if (compError) throw compError;
    
    if (!companyData || companyData.length === 0) {
      return { data: [], error: null };
    }
    
    const companyIds = companyData.map(c => c.id);
    const tickerMap = {};
    companyData.forEach(c => {
      tickerMap[c.id] = c.ticker;
    });
    
    // Get computed metrics data
    console.log('Querying computed_metrics with:', {
      companyIds,
      metric,
      startDate: startDate.toISOString().split('T')[0]
    });
    
    const { data: metricsData, error: metricsError } = await supabase
      .from('computed_metrics')
      .select('company_id, date, value')
      .in('company_id', companyIds)
      .eq('metric_name', metric)
      .gte('date', startDate.toISOString().split('T')[0])
      .order('date');
    
    if (metricsError) throw metricsError;
    
    // Transform data to match expected format
    const transformedData = metricsData.map(record => ({
      ticker: tickerMap[record.company_id],
      period_end: record.date, // Use date as period_end for consistency
      period_type: 'daily', // Mark as daily data
      [metric]: record.value
    }));
    
    console.log('Computed metrics data retrieved:', transformedData.length, 'records');
    return { data: transformedData, error: null };
    
  } catch (error) {
    console.error('Error in getComputedMetricsData:', error);
    return { data: [], error };
  }
}

// Helper function to get historical valuation data requiring market prices
async function getHistoricalValuationData(companies, metric, periodType, startDate) {
  try {
    console.log('Getting historical valuation data for:', { companies, metric, periodType });
    
    // Get financial data for the periods
    const { data: financialData, error: finError } = await supabase
      .from('mv_financials_simple')
      .select('company_id, ticker, period_end, period_type, revenue, eps, ebitda')
      .in('ticker', companies)
      .eq('period_type', periodType)
      .gte('period_end', startDate.toISOString().split('T')[0])
      .order('period_end', { ascending: true });
    
    if (finError) throw finError;
    
    if (!financialData || financialData.length === 0) {
      return { data: [], error: null };
    }
    
    // Get unique company IDs for market data query
    const companyIds = [...new Set(financialData.map(d => d.company_id))];
    
    // Get corresponding market data (prices around period end dates)
    // For quarterly data, we'll match prices within 30 days of period end
    const marketDataPromises = financialData.map(async (finRecord) => {
      const periodEnd = new Date(finRecord.period_end);
      const priceStartDate = new Date(periodEnd);
      priceStartDate.setDate(priceStartDate.getDate() - 15); // 15 days before
      const priceEndDate = new Date(periodEnd);
      priceEndDate.setDate(priceEndDate.getDate() + 15); // 15 days after
      
      const { data: marketData } = await supabase
        .from('market_data')
        .select('company_id, date, close, volume')
        .eq('company_id', finRecord.company_id)
        .gte('date', priceStartDate.toISOString().split('T')[0])
        .lte('date', priceEndDate.toISOString().split('T')[0])
        .order('date', { ascending: true });
      
      // Find the closest price to the period end
      if (marketData && marketData.length > 0) {
        let closestPrice = marketData[0];
        let minDiff = Math.abs(new Date(marketData[0].date) - periodEnd);
        
        for (const price of marketData) {
          const diff = Math.abs(new Date(price.date) - periodEnd);
          if (diff < minDiff) {
            minDiff = diff;
            closestPrice = price;
          }
        }
        
        return {
          ...finRecord,
          price: closestPrice.close,
          price_date: closestPrice.date,
          volume: closestPrice.volume
        };
      }
      
      return finRecord; // Return without price if not found
    });
    
    const dataWithPrices = await Promise.all(marketDataPromises);
    
    // Calculate the requested valuation metric
    const calculatedData = dataWithPrices.map(record => {
      const result = { ...record };
      
      if (record.price && record.eps && metric === 'pe_ratio') {
        result.pe_ratio = record.price / record.eps;
      } else if (record.price && record.revenue && metric === 'price_to_sales') {
        // For P/S ratio, we need shares outstanding to calculate market cap first
        // For now, we'll approximate using a simple calculation
        result.price_to_sales = record.price; // This would need proper shares outstanding
      } else if (metric === 'market_cap' && record.price) {
        // Would need shares outstanding for proper market cap
        result.market_cap = record.price; // Placeholder
      }
      
      return result;
    });
    
    console.log('Historical valuation data calculated:', calculatedData.length, 'records');
    return { data: calculatedData, error: null };
    
  } catch (error) {
    console.error('Error in getHistoricalValuationData:', error);
    return { data: [], error };
  }
}

// Get scatter plot data for ratio analysis
app.post('/api/charts/ratio-scatter', async (req, res) => {
  try {
    const { xMetric, yMetric, companies = [], sector = null } = req.body;
    
    let query = supabase
      .from('v_ltm_metrics_with_ratios')
      .select('*');
    
    if (companies.length > 0) {
      query = query.in('ticker', companies);
    } else if (sector) {
      // Get companies by sector
      const { data: sectorCompanies } = await supabase
        .from('companies')
        .select('ticker')
        .eq('sector', sector);
      
      const tickers = sectorCompanies.map(c => c.ticker);
      query = query.in('ticker', tickers);
    }
    
    const { data, error } = await query;
    if (error) throw error;
    
    const chartData = formatScatterData(data, xMetric, yMetric);
    
    res.json({ success: true, data: chartData });
  } catch (error) {
    console.error('Error in ratio scatter:', error);
    res.status(500).json({ success: false, error: error.message });
  }
});

// Get valuation multiples over time
app.post('/api/charts/valuation-trends', async (req, res) => {
  try {
    const { companies, metric = 'pe_ratio', years = 3 } = req.body;
    
    const startDate = new Date();
    startDate.setFullYear(startDate.getFullYear() - years);
    
    // Get daily market data for valuation ratios
    const { data: marketData, error: marketError } = await supabase
      .from('market_data')
      .select('ticker, date, close_price, volume, market_cap')
      .in('ticker', companies)
      .gte('date', startDate.toISOString().split('T')[0])
      .order('date', { ascending: true });
    
    if (marketError) throw marketError;
    
    // Get financial data for calculations
    const { data: financialData, error: finError } = await supabase
      .from('v_company_financials')
      .select('*')
      .in('ticker', companies)
      .gte('period_end', startDate.toISOString().split('T')[0]);
    
    if (finError) throw finError;
    
    const chartData = calculateValuationTrends(marketData, financialData, metric);
    
    res.json({ success: true, data: chartData });
  } catch (error) {
    console.error('Error in valuation trends:', error);
    res.status(500).json({ success: false, error: error.message });
  }
});

// Get segment analysis data
app.post('/api/charts/segment-analysis', async (req, res) => {
  try {
    const { company, periodType = 'annual', years = 3 } = req.body;
    
    const startDate = new Date();
    startDate.setFullYear(startDate.getFullYear() - years);
    
    const { data, error } = await supabase
      .from('segment_data')
      .select(`
        *,
        companies!inner(ticker)
      `)
      .eq('companies.ticker', company)
      .gte('period_end', startDate.toISOString().split('T')[0])
      .order('period_end', { ascending: true });
    
    if (error) throw error;
    
    if (!data || data.length === 0) {
      return res.json({ 
        success: false, 
        error: 'No segment data available for this company',
        fallbackChart: 'revenue-breakdown'
      });
    }
    
    const chartData = formatSegmentData(data);
    
    res.json({ success: true, data: chartData });
  } catch (error) {
    console.error('Error in segment analysis:', error);
    res.status(500).json({ success: false, error: error.message });
  }
});

// Get performance ranking data
app.post('/api/charts/performance-ranking', async (req, res) => {
  try {
    const { metric = 'revenue_growth', sector = null, limit = 20 } = req.body;
    
    let query = supabase
      .from('v_company_performance_ranking')
      .select('*')
      .order(metric, { ascending: false })
      .limit(limit);
    
    if (sector) {
      query = query.eq('sector', sector);
    }
    
    const { data, error } = await query;
    if (error) throw error;
    
    const chartData = formatRankingData(data, metric);
    
    res.json({ success: true, data: chartData });
  } catch (error) {
    console.error('Error in performance ranking:', error);
    res.status(500).json({ success: false, error: error.message });
  }
});

// Get correlation matrix data
app.post('/api/charts/correlation-matrix', async (req, res) => {
  try {
    const { companies, metric = 'returns', period = '1Y' } = req.body;
    
    // Get price data for correlation calculation
    const endDate = new Date();
    const startDate = new Date();
    
    switch (period) {
      case '1M': startDate.setMonth(startDate.getMonth() - 1); break;
      case '3M': startDate.setMonth(startDate.getMonth() - 3); break;
      case '6M': startDate.setMonth(startDate.getMonth() - 6); break;
      case '1Y': startDate.setFullYear(startDate.getFullYear() - 1); break;
      case '3Y': startDate.setFullYear(startDate.getFullYear() - 3); break;
    }
    
    const { data, error } = await supabase
      .from('market_data')
      .select('ticker, date, close_price')
      .in('ticker', companies)
      .gte('date', startDate.toISOString().split('T')[0])
      .lte('date', endDate.toISOString().split('T')[0])
      .order('date', { ascending: true });
    
    if (error) throw error;
    
    const correlationMatrix = calculateCorrelationMatrix(data);
    
    res.json({ success: true, data: correlationMatrix });
  } catch (error) {
    console.error('Error in correlation matrix:', error);
    res.status(500).json({ success: false, error: error.message });
  }
});

// Get EV/EBITDA rolling chart data
app.post('/api/charts/ev-ebitda-rolling', async (req, res) => {
  try {
    const { companies, period = 'daily', days = 252 } = req.body;
    
    const { data, error } = await supabase
      .from('v_ev_ebitda_' + period)
      .select('*')
      .in('ticker', companies)
      .order('date', { ascending: true })
      .limit(days);
    
    if (error) throw error;
    
    const chartData = formatEvEbitdaData(data);
    
    res.json({ success: true, data: chartData });
  } catch (error) {
    console.error('Error in EV/EBITDA rolling:', error);
    res.status(500).json({ success: false, error: error.message });
  }
});

// Get forward P/E trends
app.post('/api/charts/forward-pe', async (req, res) => {
  try {
    const { companies, years = 2 } = req.body;
    
    const startDate = new Date();
    startDate.setFullYear(startDate.getFullYear() - years);
    
    const { data: estimates, error: estError } = await supabase
      .from('analyst_estimates')
      .select('*')
      .in('ticker', companies)
      .gte('estimate_date', startDate.toISOString().split('T')[0])
      .order('estimate_date', { ascending: true });
    
    if (estError) throw estError;
    
    const { data: prices, error: priceError } = await supabase
      .from('market_data')
      .select('ticker, date, close_price')
      .in('ticker', companies)
      .gte('date', startDate.toISOString().split('T')[0]);
    
    if (priceError) throw priceError;
    
    const chartData = calculateForwardPE(estimates, prices);
    
    res.json({ success: true, data: chartData });
  } catch (error) {
    console.error('Error in forward P/E:', error);
    res.status(500).json({ success: false, error: error.message });
  }
});

// Format functions for different chart types
function formatPeerComparisonData(data, metrics) {
  console.log('Formatting data for metrics:', metrics);
  console.log('Sample data record:', data[0]);
  
  const companies = data.map(d => d.ticker);
  const series = [];
  
  metrics.forEach(metric => {
    console.log('Processing metric:', metric);
    
    const values = data.map(d => {
      let value = 0;
      
      // Map metric names to actual column names in v_ltm_metrics_simple
      if (metric === 'revenue') {
        value = d.ltm_revenue || 0;
        value = value / 1e9; // Convert to billions
      } else if (metric === 'ebitda_margin') {
        value = (d.ebitda_margin_ltm || 0) * 100; // Convert to percentage
      } else if (metric === 'pe_ratio_ltm') {
        value = d.pe_ratio_ltm || 0;
      } else if (metric === 'ev_ebitda_ltm') {
        // Calculate EV/EBITDA using market cap as proxy for EV
        if (d.ltm_ebitda && d.mkt_cap) {
          value = d.mkt_cap / d.ltm_ebitda;
        }
      } else {
        // Try direct column access
        value = d[metric] || d[metric + '_ltm'] || 0;
        
        // Convert to billions for large numbers
        if (['ltm_revenue', 'ltm_ebitda', 'mkt_cap'].includes(metric)) {
          value = value / 1e9;
        }
        // Convert margins to percentages
        if (metric.includes('margin')) {
          value = value * 100;
        }
      }
      
      return value;
    });
    
    console.log('Values for', metric, ':', values);
    
    series.push({
      name: formatMetricName(metric),
      type: 'bar',
      data: values,
      itemStyle: {
        borderRadius: [4, 4, 0, 0],
        color: getSeriesColor(series.length)
      }
    });
  });
  
  return {
    companies,
    series,
    legendData: series.map(s => s.name)
  };
}

// Get color for series
function getSeriesColor(index) {
  const colors = [
    '#5470c6', '#91cc75', '#fac858', '#ee6666', '#73c0de',
    '#3ba272', '#fc8452', '#9a60b4', '#ea7ccc', '#8085e9'
  ];
  return colors[index % colors.length];
}

function formatHistoricalData(data, metric) {
  console.log('Formatting historical data for metric:', metric);
  console.log('Sample historical record:', data[0]);
  
  // Group by company
  const companiesData = {};
  data.forEach(record => {
    if (!companiesData[record.ticker]) {
      companiesData[record.ticker] = [];
    }
    companiesData[record.ticker].push(record);
  });
  
  // Get unique dates
  const dates = [...new Set(data.map(d => d.period_end))].sort();
  console.log('Historical dates found:', dates.length, 'periods');
  
  const series = Object.entries(companiesData).map(([ticker, records], index) => {
    const values = dates.map(date => {
      const record = records.find(r => r.period_end === date);
      if (!record) return null;
      
      let value = record[metric];
      
      // Handle different metric types
      if (value === null || value === undefined) {
        return null;
      }
      
      // Convert to appropriate units based on metric type
      if (['revenue', 'ebitda', 'net_income'].includes(metric)) {
        value = value / 1e9; // Convert to billions
      } else if (metric.includes('margin')) {
        // Margins are already calculated as percentages in the data processing
        value = value;
      } else if (['pe_ratio', 'price_to_sales'].includes(metric)) {
        // Valuation ratios - use as is
        value = value;
      } else if (metric === 'eps') {
        // EPS - use as is (already in dollars)
        value = value;
      } else if (metric === 'market_cap') {
        // Market cap - convert to billions if it's large
        value = value > 1e9 ? value / 1e9 : value;
      } else {
        // Default - use raw value
        value = value || 0;
      }
      
      return value;
    });
    
    console.log(`Historical data for ${ticker}:`, values.filter(v => v !== null).length, 'data points');
    
    return {
      name: ticker,
      type: 'line',
      smooth: true,
      data: values,
      connectNulls: true,
      lineStyle: {
        color: getSeriesColor(index),
        width: 2
      },
      symbol: 'circle',
      symbolSize: 4
    };
  });
  
  return { dates, series };
}

function formatScatterData(data, xMetric, yMetric) {
  const scatterData = data.map(record => {
    let xValue = record[xMetric] || record[xMetric + '_ltm'] || 0;
    let yValue = record[yMetric] || record[yMetric + '_ltm'] || 0;
    
    // Handle percentage conversions
    if (xMetric.includes('margin') || xMetric.includes('ratio')) {
      xValue = xValue * (xMetric.includes('margin') ? 100 : 1);
    }
    if (yMetric.includes('margin') || yMetric.includes('ratio')) {
      yValue = yValue * (yMetric.includes('margin') ? 100 : 1);
    }
    
    return {
      value: [xValue, yValue],
      name: record.ticker,
      company: record.company_name || record.ticker,
      itemStyle: {
        color: getCompanyColor(record.ticker)
      }
    };
  });
  
  return {
    data: scatterData,
    xAxis: formatMetricName(xMetric),
    yAxis: formatMetricName(yMetric)
  };
}

function formatSegmentData(data) {
  // Group by period for stacked area chart
  const periods = [...new Set(data.map(d => d.period_end))].sort();
  const segments = [...new Set(data.map(d => d.segment_name))];
  
  const series = segments.map(segment => {
    const values = periods.map(period => {
      const record = data.find(d => d.period_end === period && d.segment_name === segment);
      return record ? record.revenue / 1e9 : 0;
    });
    
    return {
      name: segment,
      type: 'line',
      stack: 'total',
      areaStyle: {},
      emphasis: { focus: 'series' },
      data: values
    };
  });
  
  return { periods, series };
}

function formatRankingData(data, metric) {
  const companies = data.map(d => d.ticker);
  const values = data.map(d => {
    let value = d[metric] || 0;
    if (metric.includes('growth')) {
      value = value * 100; // Convert to percentage
    } else if (['revenue', 'ebitda', 'market_cap'].includes(metric)) {
      value = value / 1e9;
    }
    return value;
  });
  
  return {
    companies,
    values,
    metric: formatMetricName(metric)
  };
}

function calculateCorrelationMatrix(priceData) {
  // Group by ticker
  const tickerData = {};
  priceData.forEach(record => {
    if (!tickerData[record.ticker]) {
      tickerData[record.ticker] = [];
    }
    tickerData[record.ticker].push({
      date: record.date,
      price: record.close_price
    });
  });
  
  // Calculate returns
  const returns = {};
  Object.entries(tickerData).forEach(([ticker, data]) => {
    returns[ticker] = [];
    for (let i = 1; i < data.length; i++) {
      const ret = (data[i].price - data[i-1].price) / data[i-1].price;
      returns[ticker].push(ret);
    }
  });
  
  // Calculate correlation matrix
  const tickers = Object.keys(returns);
  const matrix = [];
  
  tickers.forEach((ticker1, i) => {
    tickers.forEach((ticker2, j) => {
      const corr = calculateCorrelation(returns[ticker1], returns[ticker2]);
      matrix.push([i, j, corr]);
    });
  });
  
  return { tickers, matrix };
}

function calculateCorrelation(arr1, arr2) {
  const n = Math.min(arr1.length, arr2.length);
  let sum1 = 0, sum2 = 0, sum1Sq = 0, sum2Sq = 0, pSum = 0;
  
  for (let i = 0; i < n; i++) {
    sum1 += arr1[i];
    sum2 += arr2[i];
    sum1Sq += arr1[i] * arr1[i];
    sum2Sq += arr2[i] * arr2[i];
    pSum += arr1[i] * arr2[i];
  }
  
  const num = pSum - (sum1 * sum2 / n);
  const den = Math.sqrt((sum1Sq - sum1 * sum1 / n) * (sum2Sq - sum2 * sum2 / n));
  
  return den === 0 ? 0 : num / den;
}

function formatEvEbitdaData(data) {
  // Group by ticker
  const series = {};
  
  data.forEach(record => {
    if (!series[record.ticker]) {
      series[record.ticker] = {
        name: record.ticker,
        type: 'line',
        smooth: true,
        data: []
      };
    }
    
    series[record.ticker].data.push([
      record.date,
      record.ev_ebitda_ltm || record.ev_ebitda
    ]);
  });
  
  return {
    series: Object.values(series),
    dates: [...new Set(data.map(d => d.date))].sort()
  };
}

function calculateForwardPE(estimates, prices) {
  // Match estimates with prices
  const series = {};
  
  estimates.forEach(est => {
    if (!series[est.ticker]) {
      series[est.ticker] = {
        name: est.ticker,
        type: 'line',
        smooth: true,
        data: []
      };
    }
    
    // Find corresponding price
    const priceRecord = prices.find(p => 
      p.ticker === est.ticker && 
      p.date === est.estimate_date
    );
    
    if (priceRecord && est.eps_estimate) {
      const forwardPE = priceRecord.close_price / est.eps_estimate;
      series[est.ticker].data.push([est.estimate_date, forwardPE]);
    }
  });
  
  return {
    series: Object.values(series),
    dates: [...new Set(estimates.map(e => e.estimate_date))].sort()
  };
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
    'ev_ebitda': 'EV/EBITDA',
    'ev_ebitda_ltm': 'EV/EBITDA (LTM)',
    'market_cap': 'Market Cap ($B)',
    'enterprise_value': 'Enterprise Value ($B)',
    'revenue_growth': 'Revenue Growth (%)',
    'ebitda_growth': 'EBITDA Growth (%)',
    'price_to_sales': 'Price/Sales',
    'price_to_book': 'Price/Book',
    'debt_to_equity': 'Debt/Equity',
    'roe': 'ROE (%)',
    'roa': 'ROA (%)'
  };
  
  return names[metric] || metric.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
}

function getCompanyColor(ticker) {
  const colors = {
    'AAPL': '#A8DADC',
    'GOOGL': '#457B9D',
    'MSFT': '#1D3557',
    'AMZN': '#F1FAEE',
    'META': '#E63946',
    'NVDA': '#2A9D8F',
    'TSLA': '#E76F51',
    'TSM': '#264653',
    'JPM': '#F4A261',
    'BRK.B': '#E9C46A'
  };
  
  return colors[ticker] || '#' + Math.floor(Math.random()*16777215).toString(16);
}

// Chart suggestions endpoint
app.get('/api/chart-suggestions', async (req, res) => {
  const suggestions = [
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
  
  res.json({ success: true, suggestions });
});

// Database stress test endpoint
app.get('/api/stress-test', async (req, res) => {
  const tests = [];
  const startTime = Date.now();
  
  try {
    // Test 1: Large peer comparison
    const test1Start = Date.now();
    const { data: peerData } = await supabase
      .from('v_ltm_metrics_simple')
      .select('*')
      .limit(50);
    tests.push({
      name: 'Large Peer Comparison',
      duration: Date.now() - test1Start,
      rowCount: peerData?.length || 0,
      status: 'success'
    });
    
    // Test 2: Historical data query
    const test2Start = Date.now();
    const { data: histData } = await supabase
      .from('financial_statements')
      .select('ticker, period_end, financial_data')
      .eq('period_type', 'quarterly')
      .gte('period_end', '2020-01-01')
      .limit(1000);
    tests.push({
      name: 'Historical Data Query',
      duration: Date.now() - test2Start,
      rowCount: histData?.length || 0,
      status: 'success'
    });
    
    // Test 3: Complex join query
    const test3Start = Date.now();
    const { data: joinData } = await supabase
      .from('companies')
      .select(`
        ticker,
        name,
        financial_statements!inner(
          period_end,
          financial_data
        )
      `)
      .eq('financial_statements.period_type', 'annual')
      .limit(100);
    tests.push({
      name: 'Complex Join Query',
      duration: Date.now() - test3Start,
      rowCount: joinData?.length || 0,
      status: 'success'
    });
    
    // Test 4: Aggregation query
    const test4Start = Date.now();
    const { data: aggData } = await supabase
      .rpc('get_sector_aggregates');
    tests.push({
      name: 'Sector Aggregation',
      duration: Date.now() - test4Start,
      rowCount: aggData?.length || 0,
      status: 'success'
    });
    
    // Test 5: Time series query
    const test5Start = Date.now();
    const { data: tsData } = await supabase
      .from('market_data')
      .select('date, close_price, volume')
      .eq('ticker', 'AAPL')
      .gte('date', '2023-01-01')
      .order('date');
    tests.push({
      name: 'Time Series Query',
      duration: Date.now() - test5Start,
      rowCount: tsData?.length || 0,
      status: 'success'
    });
    
    const totalDuration = Date.now() - startTime;
    
    res.json({
      success: true,
      totalDuration,
      tests,
      summary: {
        totalTests: tests.length,
        avgDuration: totalDuration / tests.length,
        totalRows: tests.reduce((sum, t) => sum + t.rowCount, 0)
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

app.listen(port, () => {
  console.log(`ECharts Financial App running on http://localhost:${port}`);
});
