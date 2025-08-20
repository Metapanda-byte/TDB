const express = require('express');
const cors = require('cors');
const { createClient } = require('@supabase/supabase-js');
const path = require('path');

const app = express();
const PORT = process.env.PORT || 3000;

// Supabase configuration
const SUPABASE_URL = 'https://oszqfdvozfojbvunerdw.supabase.co';
const SUPABASE_KEY = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4';

const supabase = createClient(SUPABASE_URL, SUPABASE_KEY);

app.use(cors());
app.use(express.json());
app.use(express.static('public'));

// Natural language to chart parser
function parseChartRequest(prompt) {
  const lowerPrompt = prompt.toLowerCase();
  
  // Detect chart type
  let chartType = 'line'; // default
  if (lowerPrompt.includes('bar') || lowerPrompt.includes('column')) {
    chartType = 'bar';
  } else if (lowerPrompt.includes('scatter') || lowerPrompt.includes('plot')) {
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
      companies.push('BRK.B', 'GS', 'JPM', 'MA');
    } else if (lowerPrompt.includes('industrial')) {
      companies.push('BA', 'CAT', 'HD');
    } else if (lowerPrompt.includes('consumer')) {
      companies.push('DIS', 'KO', 'PG', 'AMZN');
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
      // Check if we have segment data
      const { data: segmentData, error: segmentError } = await supabase
        .from('segment_data')
        .select('*')
        .eq('company_id', '(SELECT id FROM companies WHERE ticker = \'' + parsed.companies[0] + '\')')
        .limit(1);
      
      if (!segmentData || segmentData.length === 0) {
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
    }
    
    let data;
    let chartConfig;
    
    // Handle different chart requests
    if (parsed.period === 'ltm' || parsed.metrics.some(m => m.includes('ratio') || m.includes('margin'))) {
      // Get LTM metrics
      const { data: ltmData, error } = await supabase
        .from('v_ltm_metrics_simple')
        .select('*')
        .in('ticker', parsed.companies);
      
      if (error) throw error;
      
      // Format for chart
      if (parsed.chartType === 'scatter' && parsed.metrics.length >= 2) {
        // Scatter plot with two metrics
        chartConfig = {
          type: 'scatter',
          data: {
            datasets: [{
              label: `${parsed.metrics[0]} vs ${parsed.metrics[1]}`,
              data: ltmData.map(company => ({
                x: company[parsed.metrics[0] + '_ltm'] || company[parsed.metrics[0]] || 0,
                y: company[parsed.metrics[1] + '_ltm'] || company[parsed.metrics[1]] || 0,
                company: company.ticker
              })),
              backgroundColor: 'rgba(54, 162, 235, 0.5)',
              borderColor: 'rgba(54, 162, 235, 1)',
              pointRadius: 8,
              pointHoverRadius: 10
            }]
          },
          options: {
            responsive: true,
            plugins: {
              title: {
                display: true,
                text: parsed.originalPrompt
              },
              tooltip: {
                callbacks: {
                  label: function(context) {
                    const point = context.raw;
                    return `${point.company}: (${point.x?.toFixed(2)}, ${point.y?.toFixed(2)})`;
                  }
                }
              }
            },
            scales: {
              x: {
                title: {
                  display: true,
                  text: parsed.metrics[0].replace('_', ' ').toUpperCase()
                }
              },
              y: {
                title: {
                  display: true,
                  text: parsed.metrics[1].replace('_', ' ').toUpperCase()
                }
              }
            }
          }
        };
      } else {
        // Bar/Line chart for single metric
        const metric = parsed.metrics[0];
        const values = ltmData.map(company => {
          let value = company[metric + '_ltm'] || company[metric] || 0;
          // Convert to billions for large numbers
          if (metric.includes('revenue') || metric.includes('ebitda') || metric.includes('market_cap')) {
            value = value / 1e9;
          }
          // Convert margins to percentages
          if (metric.includes('margin')) {
            value = value * 100;
          }
          return value;
        });
        
        chartConfig = {
          type: parsed.chartType,
          data: {
            labels: ltmData.map(c => c.ticker),
            datasets: [{
              label: metric.replace('_', ' ').toUpperCase() + (metric.includes('margin') ? ' (%)' : metric.includes('revenue') || metric.includes('ebitda') ? ' ($B)' : ''),
              data: values,
              backgroundColor: parsed.chartType === 'bar' ? 
                'rgba(54, 162, 235, 0.5)' : 
                'rgba(54, 162, 235, 0.2)',
              borderColor: 'rgba(54, 162, 235, 1)',
              borderWidth: 2,
              fill: parsed.chartType === 'area'
            }]
          },
          options: {
            responsive: true,
            plugins: {
              title: {
                display: true,
                text: parsed.originalPrompt
              }
            }
          }
        };
      }
      
      // Add data quality notes
      const notes = [];
      if (ltmData.length < parsed.companies.length) {
        notes.push(`Data available for ${ltmData.length} of ${parsed.companies.length} requested companies`);
      }
      
      const tsmData = ltmData.find(c => c.ticker === 'TSM');
      if (tsmData) {
        notes.push('TSM data has been converted from TWD to USD');
      }
      
      res.json({
        success: true,
        chartConfig,
        parsed,
        notes,
        dataCount: ltmData.length
      });
      
    } else if (parsed.period === 'historical' || parsed.period === 'quarterly') {
      // Get historical data
      const { data: historicalData, error } = await supabase
        .from('mv_financials_simple')
        .select('*')
        .in('ticker', parsed.companies)
        .eq('statement_type', 'income')
        .eq('period_type', 'quarter')
        .order('period_end', { ascending: true })
        .limit(40); // Last 10 years quarterly
      
      if (error) throw error;
      
      // Group by company for time series
      const companySeries = {};
      historicalData.forEach(record => {
        if (!companySeries[record.ticker]) {
          companySeries[record.ticker] = {
            label: record.ticker,
            data: [],
            borderColor: `hsl(${Object.keys(companySeries).length * 40}, 70%, 50%)`,
            backgroundColor: `hsla(${Object.keys(companySeries).length * 40}, 70%, 50%, 0.1)`,
            borderWidth: 2,
            fill: false
          };
        }
        
        let value = record[parsed.metrics[0]] || 0;
        // Convert to billions for large numbers
        if (parsed.metrics[0].includes('revenue') || parsed.metrics[0].includes('ebitda')) {
          value = value / 1e9;
        }
        
        companySeries[record.ticker].data.push({
          x: record.period_end,
          y: value
        });
      });
      
      chartConfig = {
        type: 'line',
        data: {
          datasets: Object.values(companySeries)
        },
        options: {
          responsive: true,
          plugins: {
            title: {
              display: true,
              text: parsed.originalPrompt
            },
            legend: {
              display: true
            }
          },
          scales: {
            x: {
              type: 'time',
              time: {
                unit: 'quarter'
              },
              title: {
                display: true,
                text: 'Date'
              }
            },
            y: {
              title: {
                display: true,
                text: parsed.metrics[0].replace('_', ' ').toUpperCase() + 
                      (parsed.metrics[0].includes('revenue') || parsed.metrics[0].includes('ebitda') ? ' ($B)' : '')
              }
            }
          }
        }
      };
      
      res.json({
        success: true,
        chartConfig,
        parsed,
        notes: [`Showing quarterly data for ${Object.keys(companySeries).length} companies`],
        dataCount: historicalData.length
      });
    }
    
  } catch (error) {
    console.error('Error:', error);
    res.status(500).json({
      success: false,
      error: error.message,
      parsed: parseChartRequest(req.body.prompt)
    });
  }
});

// Get available metrics and companies
app.get('/api/info', async (req, res) => {
  try {
    const { data: companies } = await supabase
      .from('companies')
      .select('ticker, name, sector, market_currency, reporting_currency')
      .order('ticker');
    
    res.json({
      companies,
      availableMetrics: [
        'revenue', 'ebitda', 'net_income', 'eps',
        'ebitda_margin', 'net_margin', 'pe_ratio',
        'market_cap', 'price', 'volume'
      ],
      chartTypes: ['line', 'bar', 'scatter', 'area'],
      examplePrompts: [
        'Show me historical EBITDA bar chart for AAPL, MSFT, GOOGL',
        'Plot PE ratio vs EBITDA margin for all tech companies',
        'Compare quarterly revenue trends for AMZN and MSFT',
        'Show market cap bar chart for all companies',
        'Historical net margin trends for financial sector'
      ]
    });
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

app.listen(PORT, () => {
  console.log(`Server running on http://localhost:${PORT}`);
});
