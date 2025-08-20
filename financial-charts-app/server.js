const express = require('express');
const { createClient } = require('@supabase/supabase-js');
require('dotenv').config();

const app = express();
const port = process.env.PORT || 3000;

// Supabase configuration
const supabase = createClient(
  process.env.SUPABASE_URL || 'https://oszqfdvozfojbvunerdw.supabase.co',
  process.env.SUPABASE_ANON_KEY || 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4'
);

// Middleware
app.use(express.json());
app.use(express.static('public'));

// Helper function to parse chart requests
function parseChartRequest(prompt) {
  const lowerPrompt = prompt.toLowerCase();
  
  // Detect chart type
  let chartType = 'bar'; // default
  if (lowerPrompt.includes('line') || lowerPrompt.includes('trend') || lowerPrompt.includes('over time')) {
    chartType = 'line';
  } else if (lowerPrompt.includes('scatter') || lowerPrompt.includes('plot') || lowerPrompt.includes('vs')) {
    chartType = 'scatter';
  } else if (lowerPrompt.includes('pie')) {
    chartType = 'pie';
  } else if (lowerPrompt.includes('area')) {
    chartType = 'area';
  }
  
  // Detect metrics
  const metrics = [];
  let isSegmentRequest = false;
  
  if (lowerPrompt.includes('segment')) {
    isSegmentRequest = true;
    metrics.push('segment_revenue');
  } else if (lowerPrompt.includes('revenue')) {
    metrics.push('revenue');
  }
  if (lowerPrompt.includes('ebitda')) metrics.push('ebitda');
  if (lowerPrompt.includes('net income') || lowerPrompt.includes('profit')) metrics.push('net_income');
  if (lowerPrompt.includes('margin')) {
    if (lowerPrompt.includes('ebitda')) metrics.push('ebitda_margin');
    else if (lowerPrompt.includes('net')) metrics.push('net_margin');
    else metrics.push('ebitda_margin', 'net_margin');
  }
  if (lowerPrompt.includes('p/e') || lowerPrompt.includes('pe ratio')) metrics.push('pe_ratio');
  if (lowerPrompt.includes('market cap')) metrics.push('market_cap');
  if (lowerPrompt.includes('ev/ebitda')) metrics.push('ev_ebitda');
  
  // Detect time period
  let period = 'ltm'; // default to LTM
  if (lowerPrompt.includes('historical') || lowerPrompt.includes('history')) {
    period = 'historical';
  } else if (lowerPrompt.includes('quarterly') || lowerPrompt.includes('quarter')) {
    period = 'quarterly';
  } else if (lowerPrompt.includes('annual') || lowerPrompt.includes('yearly')) {
    period = 'annual';
  } else if (lowerPrompt.match(/\d+\s*year/)) {
    // If mentions number of years, treat as annual historical
    period = 'annual';
  }
  
  // Extract years if mentioned
  const yearMatch = lowerPrompt.match(/(\d+)\s*year/);
  const years = yearMatch ? parseInt(yearMatch[1]) : 5; // default to 5 years
  
  // Detect companies
  const companies = [];
  const allCompanies = ['AAPL', 'AMZN', 'BA', 'BRK.B', 'CAT', 'CRM', 'CVX', 'DIS', 'GOOGL', 'GS', 
                        'HD', 'JNJ', 'JPM', 'KO', 'MA', 'META', 'MSFT', 'NFLX', 'NVDA', 'PG', 'TSM', 'PFE', 'TSLA', 'UNH', 'V', 'WMT', 'XOM'];
  
  // Check for specific company mentions
  allCompanies.forEach(ticker => {
    // Use word boundaries to avoid false matches (e.g., 'ba' in 'bar')
    const regex = new RegExp(`\\b${ticker.toLowerCase()}\\b`);
    if (regex.test(lowerPrompt)) {
      companies.push(ticker);
    }
  });
  
  // If no specific companies, check for sector/all
  if (companies.length === 0) {
    if (lowerPrompt.includes('all') || lowerPrompt.includes('compare')) {
      companies.push(...allCompanies);
    } else if (lowerPrompt.includes('tech')) {
      companies.push('AAPL', 'AMZN', 'CRM', 'GOOGL', 'META', 'MSFT', 'NFLX', 'NVDA', 'TSM');
    } else if (lowerPrompt.includes('financial')) {
      companies.push('BRK.B', 'GS', 'JPM', 'MA', 'V');
    } else if (lowerPrompt.includes('industrial')) {
      companies.push('BA', 'CAT', 'HD');
    } else if (lowerPrompt.includes('consumer')) {
      companies.push('DIS', 'KO', 'PG', 'AMZN', 'WMT', 'TSLA');
    } else if (lowerPrompt.includes('healthcare')) {
      companies.push('JNJ', 'PFE', 'UNH');
    } else if (lowerPrompt.includes('energy')) {
      companies.push('CVX', 'XOM');
    }
  }
  
  // Default to top companies if none specified
  if (companies.length === 0) {
    companies.push('AAPL', 'MSFT', 'GOOGL', 'AMZN', 'META');
  }
  
  // Default metric if none specified
  if (metrics.length === 0) {
    metrics.push('revenue');
  }
  
  return {
    chartType,
    metrics,
    period,
    years,
    companies,
    isSegmentRequest,
    originalPrompt: prompt
  };
}

// API endpoint to get chart data
app.post('/api/chart', async (req, res) => {
  try {
    const { prompt } = req.body;
    const parsed = parseChartRequest(prompt);
    
    console.log('Parsed request:', parsed);
    
    // Check if this is a segment request
    if (parsed.isSegmentRequest) {
      return res.json({
        success: false,
        error: 'Segment data not available',
        message: 'Revenue by segment data is not currently loaded in the database. Available metrics include total revenue, EBITDA, margins, and valuation ratios.',
        parsed,
        suggestions: [
          'Show GOOGL revenue trend over time',
          'Show GOOGL EBITDA margins quarterly',
          'Compare GOOGL revenue with other tech companies'
        ]
      });
    }
    
    let data;
    let chartConfig;
    
    // Handle different chart requests
    if (parsed.period === 'annual' || parsed.period === 'quarterly' || parsed.period === 'historical') {
      // Get historical data
      const periodType = parsed.period === 'quarterly' ? 'quarterly' : 'annual';
      
      // Calculate date range
      const endDate = new Date();
      const startDate = new Date();
      startDate.setFullYear(startDate.getFullYear() - parsed.years);
      
      // Get clean historical data with duplicate removal
      const { data: rawData, error } = await supabase
        .from('mv_financials_simple')
        .select('ticker, period_end, period_type, revenue, ebitda, net_income, reporting_currency')
        .in('ticker', parsed.companies)
        .eq('period_type', periodType)
        .gte('period_end', startDate.toISOString().split('T')[0])
        .order('period_end', { ascending: true });
      
      if (error) throw error;
      
      // Remove duplicates and nulls
      const cleanData = [];
      const seen = new Set();
      
      rawData.forEach(record => {
        const key = `${record.ticker}-${record.period_end}-${record.period_type}`;
        if (!seen.has(key) && record.revenue !== null) {
          // Apply FX conversion for TWD
          if (record.reporting_currency === 'TWD') {
            record.revenue = record.revenue / 30.0;
            record.ebitda = record.ebitda ? record.ebitda / 30.0 : null;
            record.net_income = record.net_income ? record.net_income / 30.0 : null;
          }
          seen.add(key);
          cleanData.push(record);
        }
      });
      
      data = cleanData;
      chartConfig = generateHistoricalChart(data, parsed);
    } else {
      // Get LTM metrics from view
      const { data: ltmData, error } = await supabase
        .from('v_ltm_metrics_simple')
        .select('ticker, ltm_revenue, ltm_ebitda, ltm_net_income, pe_ratio_ltm, ebitda_margin_ltm, net_margin_ltm, price_to_sales_ltm, mkt_cap')
        .in('ticker', parsed.companies);
      
      if (error) throw error;
      
      data = ltmData;
      chartConfig = generateLTMChart(data, parsed);
    }
    
    res.json({
      success: true,
      chartConfig,
      parsed,
      dataCount: data?.length || 0
    });
    
  } catch (error) {
    console.error('API Error:', error);
    res.status(500).json({
      success: false,
      error: error.message
    });
  }
});

// Generate chart config for LTM data
function generateLTMChart(data, parsed) {
  const labels = data.map(d => d.ticker);
  const datasets = [];
  
  parsed.metrics.forEach(metric => {
    const values = data.map(d => {
      if (metric.includes('margin') || metric.includes('ratio')) {
        return d[metric] || 0;
      } else {
        // Convert to billions for readability
        return (d[metric] || 0) / 1e9;
      }
    });
    
    datasets.push({
      label: formatMetricLabel(metric),
      data: values,
      backgroundColor: getColor(datasets.length),
      borderColor: getColor(datasets.length),
      borderWidth: 1
    });
  });
  
  return {
    type: parsed.chartType === 'scatter' ? 'scatter' : 'bar',
    data: {
      labels,
      datasets
    },
    options: {
      responsive: true,
      plugins: {
        title: {
          display: true,
          text: `${parsed.metrics.map(m => formatMetricLabel(m)).join(' vs ')} - LTM`
        },
        legend: {
          display: parsed.metrics.length > 1
        }
      },
      scales: {
        y: {
          beginAtZero: true,
          ticks: {
            callback: function(value) {
              if (parsed.metrics[0].includes('margin') || parsed.metrics[0].includes('ratio')) {
                return value.toFixed(1);
              } else {
                return '$' + value.toFixed(1) + 'B';
              }
            }
          }
        }
      }
    }
  };
}

// Generate chart config for historical data
function generateHistoricalChart(data, parsed) {
  // Remove duplicates by keeping only records with the highest revenue for each company/date
  const uniqueData = [];
  const seen = new Set();
  
  data.forEach(record => {
    const key = `${record.ticker}-${record.period_end}`;
    if (!seen.has(key)) {
      seen.add(key);
      uniqueData.push(record);
    }
  });
  
  // Group data by company
  const companiesData = {};
  parsed.companies.forEach(ticker => {
    companiesData[ticker] = uniqueData.filter(d => d.ticker === ticker);
  });
  
  // Get unique dates
  const dates = [...new Set(uniqueData.map(d => d.period_end))].sort();
  
  const datasets = [];
  
  if (parsed.companies.length === 1) {
    // Single company, multiple metrics
    parsed.metrics.forEach(metric => {
      const values = dates.map(date => {
        const record = companiesData[parsed.companies[0]].find(d => d.period_end === date);
        if (!record) return null;
        
        if (metric.includes('margin') || metric.includes('ratio')) {
          return record[metric];
        } else {
          return (record[metric] || 0) / 1e9;
        }
      });
      
      datasets.push({
        label: formatMetricLabel(metric),
        data: values,
        borderColor: getColor(datasets.length),
        backgroundColor: getColor(datasets.length, 0.1),
        fill: parsed.chartType === 'area'
      });
    });
  } else {
    // Multiple companies, single metric
    parsed.companies.forEach((ticker, idx) => {
      const values = dates.map(date => {
        const record = companiesData[ticker].find(d => d.period_end === date);
        if (!record) return null;
        
        const metric = parsed.metrics[0];
        if (metric.includes('margin') || metric.includes('ratio')) {
          return record[metric];
        } else {
          return (record[metric] || 0) / 1e9;
        }
      });
      
      datasets.push({
        label: ticker,
        data: values,
        borderColor: getColor(idx),
        backgroundColor: getColor(idx, 0.1),
        fill: parsed.chartType === 'area'
      });
    });
  }
  
  return {
    type: parsed.chartType === 'bar' ? 'bar' : 'line',
    data: {
      labels: dates.map(d => new Date(d).toLocaleDateString()),
      datasets
    },
    options: {
      responsive: true,
      plugins: {
        title: {
          display: true,
          text: `${parsed.metrics.map(m => formatMetricLabel(m)).join(', ')} - ${parsed.period}`
        }
      },
      scales: {
        y: {
          beginAtZero: true,
          ticks: {
            callback: function(value) {
              const metric = parsed.metrics[0];
              if (metric.includes('margin') || metric.includes('ratio')) {
                return value.toFixed(1);
              } else {
                return '$' + value.toFixed(1) + 'B';
              }
            }
          }
        }
      }
    }
  };
}

// Format metric labels
function formatMetricLabel(metric) {
  const labels = {
    'revenue': 'Revenue ($B)',
    'ebitda': 'EBITDA ($B)',
    'net_income': 'Net Income ($B)',
    'ebitda_margin': 'EBITDA Margin (%)',
    'net_margin': 'Net Margin (%)',
    'pe_ratio': 'P/E Ratio',
    'ev_ebitda': 'EV/EBITDA',
    'market_cap': 'Market Cap ($B)'
  };
  return labels[metric] || metric;
}

// Get color for charts
function getColor(index, alpha = 1) {
  const colors = [
    `rgba(59, 130, 246, ${alpha})`,  // blue
    `rgba(16, 185, 129, ${alpha})`,  // green
    `rgba(251, 146, 60, ${alpha})`,  // orange
    `rgba(244, 63, 94, ${alpha})`,   // red
    `rgba(147, 51, 234, ${alpha})`,  // purple
    `rgba(236, 72, 153, ${alpha})`,  // pink
    `rgba(14, 165, 233, ${alpha})`,  // sky
    `rgba(34, 197, 94, ${alpha})`,   // emerald
    `rgba(251, 191, 36, ${alpha})`,  // amber
    `rgba(168, 85, 247, ${alpha})`   // violet
  ];
  return colors[index % colors.length];
}

app.listen(port, () => {
  console.log(`Server running on http://localhost:${port}`);
});
