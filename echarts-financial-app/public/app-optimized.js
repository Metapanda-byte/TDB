// Optimized client-side application
// Global state
let chartInstance = null;
let selectedCompanies = new Set(['AAPL', 'GOOGL', 'MSFT', 'AMZN', 'META']);
let currentChartType = null;
let companies = [];
let queryCount = 0;
let chartSuggestions = {};

// Client-side cache with IndexedDB for historical data
const clientCache = {
  memory: new Map(),
  
  async init() {
    // Initialize IndexedDB for persistent caching
    return new Promise((resolve, reject) => {
      const request = indexedDB.open('FinancialDataCache', 1);
      
      request.onerror = () => reject(request.error);
      request.onsuccess = () => {
        this.db = request.result;
        resolve();
      };
      
      request.onupgradeneeded = (event) => {
        const db = event.target.result;
        if (!db.objectStoreNames.contains('historicalData')) {
          db.createObjectStore('historicalData', { keyPath: 'cacheKey' });
        }
        if (!db.objectStoreNames.contains('companyData')) {
          db.createObjectStore('companyData', { keyPath: 'ticker' });
        }
      };
    });
  },
  
  async get(key, isHistorical = false) {
    // Check memory cache first
    const memCached = this.memory.get(key);
    if (memCached && Date.now() - memCached.timestamp < 5 * 60 * 1000) {
      return memCached.data;
    }
    
    // For historical data, check IndexedDB
    if (isHistorical && this.db) {
      return new Promise((resolve) => {
        const transaction = this.db.transaction(['historicalData'], 'readonly');
        const store = transaction.objectStore('historicalData');
        const request = store.get(key);
        
        request.onsuccess = () => {
          const result = request.result;
          if (result && Date.now() - result.timestamp < 24 * 60 * 60 * 1000) {
            // Cache hit - update memory cache too
            this.memory.set(key, { data: result.data, timestamp: result.timestamp });
            resolve(result.data);
          } else {
            resolve(null);
          }
        };
        
        request.onerror = () => resolve(null);
      });
    }
    
    return null;
  },
  
  async set(key, data, isHistorical = false) {
    // Always update memory cache
    this.memory.set(key, { data, timestamp: Date.now() });
    
    // For historical data, also store in IndexedDB
    if (isHistorical && this.db) {
      const transaction = this.db.transaction(['historicalData'], 'readwrite');
      const store = transaction.objectStore('historicalData');
      store.put({ cacheKey: key, data, timestamp: Date.now() });
    }
  }
};

// Debounce function for company selection
function debounce(func, wait) {
  let timeout;
  return function executedFunction(...args) {
    const later = () => {
      clearTimeout(timeout);
      func(...args);
    };
    clearTimeout(timeout);
    timeout = setTimeout(later, wait);
  };
}

// Initialize the application
document.addEventListener('DOMContentLoaded', async () => {
  await clientCache.init();
  await loadCompanies();
  await loadChartSuggestions();
  setupEventListeners();
  updateCompanySelection();
});

// Load companies with caching
async function loadCompanies() {
  try {
    // Check cache first
    const cached = await clientCache.get('companies');
    if (cached) {
      companies = cached;
      renderCompanyList();
      return;
    }
    
    const response = await fetch('/api/companies');
    const result = await response.json();
    
    if (result.success) {
      companies = result.data;
      await clientCache.set('companies', companies);
      renderCompanyList();
    }
  } catch (error) {
    console.error('Error loading companies:', error);
  }
}

// Lazy load chart suggestions
async function loadChartSuggestions() {
  try {
    const cached = await clientCache.get('chart-suggestions');
    if (cached) {
      chartSuggestions = cached.reduce((acc, category) => {
        acc[category.category.toLowerCase().replace(/\s+/g, '-')] = category;
        return acc;
      }, {});
      renderChartSuggestions('peer-comparison');
      return;
    }
    
    const response = await fetch('/api/chart-suggestions');
    const result = await response.json();
    
    if (result.success) {
      await clientCache.set('chart-suggestions', result.suggestions);
      chartSuggestions = result.suggestions.reduce((acc, category) => {
        acc[category.category.toLowerCase().replace(/\s+/g, '-')] = category;
        return acc;
      }, {});
      renderChartSuggestions('peer-comparison');
    }
  } catch (error) {
    console.error('Error loading suggestions:', error);
  }
}

// Virtual scrolling for company list (if more than 50 companies)
function renderCompanyList() {
  const container = document.getElementById('companyList');
  container.innerHTML = '';
  
  // For now, render all companies, but this could be optimized with virtual scrolling
  // for very large lists
  companies.forEach(company => {
    const chip = document.createElement('button');
    chip.className = `company-chip px-3 py-1 rounded-full text-sm font-medium border ${
      selectedCompanies.has(company.ticker) 
        ? 'bg-blue-600 text-white border-blue-600' 
        : 'bg-white text-gray-700 border-gray-300 hover:border-gray-400'
    }`;
    chip.textContent = company.ticker;
    chip.onclick = () => toggleCompany(company.ticker);
    container.appendChild(chip);
  });
}

// Debounced chart update
const debouncedChartUpdate = debounce(() => {
  if (currentChartType && selectedCompanies.size > 0) {
    const chartName = document.getElementById('chartTitle').textContent;
    loadChart(currentChartType, chartName);
  }
}, 300);

// Toggle company selection with debouncing
function toggleCompany(ticker) {
  if (selectedCompanies.has(ticker)) {
    selectedCompanies.delete(ticker);
  } else {
    selectedCompanies.add(ticker);
  }
  updateCompanySelection();
  
  const autoUpdate = document.getElementById('autoUpdateCharts');
  if (autoUpdate && autoUpdate.checked) {
    debouncedChartUpdate();
  }
}

// Update company selection UI efficiently
function updateCompanySelection() {
  requestAnimationFrame(() => {
    document.querySelectorAll('.company-chip').forEach(chip => {
      const ticker = chip.textContent;
      const isSelected = selectedCompanies.has(ticker);
      chip.className = `company-chip px-3 py-1 rounded-full text-sm font-medium border ${
        isSelected 
          ? 'bg-blue-600 text-white border-blue-600' 
          : 'bg-white text-gray-700 border-gray-300 hover:border-gray-400'
      }`;
    });
  });
}

// Render chart suggestions
function renderChartSuggestions(category) {
  const container = document.getElementById('chartSuggestions');
  container.innerHTML = '';
  
  const categoryData = chartSuggestions[category];
  if (!categoryData) return;
  
  categoryData.charts.forEach(chart => {
    const card = document.createElement('div');
    card.className = 'chart-card bg-white rounded-lg shadow p-4 hover:shadow-lg';
    card.innerHTML = `
      <h4 class="font-semibold text-gray-900 mb-1">${chart.name}</h4>
      <p class="text-sm text-gray-600">${chart.description}</p>
    `;
    card.onclick = () => loadChart(chart.id, chart.name);
    container.appendChild(card);
  });
}

// Setup event listeners
function setupEventListeners() {
  // Tab navigation
  document.querySelectorAll('.tab-btn').forEach(btn => {
    btn.addEventListener('click', (e) => {
      document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('tab-active'));
      e.target.classList.add('tab-active');
      renderChartSuggestions(e.target.dataset.category);
    });
  });
  
  // Company selection buttons
  document.getElementById('selectAllBtn').addEventListener('click', () => {
    selectedCompanies = new Set(companies.map(c => c.ticker));
    updateCompanySelection();
    debouncedChartUpdate();
  });
  
  document.getElementById('clearAllBtn').addEventListener('click', () => {
    selectedCompanies.clear();
    updateCompanySelection();
    if (chartInstance) {
      chartInstance.clear();
    }
  });
  
  document.getElementById('selectSectorBtn').addEventListener('click', showSectorSelection);
  
  // Chart controls
  const metricSelect = document.getElementById('metricSelect');
  const periodSelect = document.getElementById('periodSelect');
  const yearsSelect = document.getElementById('yearsSelect');
  
  // Use change event with debouncing for controls
  const updateHistoricalChart = debounce(async () => {
    if (currentChartType && currentChartType.startsWith('hist-')) {
      showLoading(true);
      try {
        const chartData = await loadHistoricalAnalysis();
        renderChart(chartData);
      } catch (error) {
        console.error('Error updating chart:', error);
        showError(error.message);
      } finally {
        showLoading(false);
      }
    }
  }, 500);
  
  if (metricSelect) {
    metricSelect.addEventListener('change', () => {
      const periodContainer = document.getElementById('periodSelect').parentElement;
      const isValuationMetric = ['pe_ratio', 'ev_to_ebitda', 'enterprise_value', 'roe'].includes(metricSelect.value);
      periodContainer.style.display = isValuationMetric ? 'none' : 'block';
      updateHistoricalChart();
    });
  }
  
  if (periodSelect) {
    periodSelect.addEventListener('change', updateHistoricalChart);
  }
  
  if (yearsSelect) {
    yearsSelect.addEventListener('change', updateHistoricalChart);
  }
  
  // Export and fullscreen
  document.getElementById('exportBtn').addEventListener('click', exportChart);
  document.getElementById('fullscreenBtn').addEventListener('click', toggleFullscreen);
  
  // Stress test
  document.getElementById('stressTestBtn').addEventListener('click', runStressTest);
  document.getElementById('closeModalBtn').addEventListener('click', () => {
    document.getElementById('stressTestModal').classList.add('hidden');
  });
}

// Optimized chart loading with caching
async function loadChart(chartId, chartName) {
  if (selectedCompanies.size === 0) {
    alert('Please select at least one company');
    return;
  }
  
  currentChartType = chartId;
  document.getElementById('chartTitle').textContent = chartName;
  showLoading(true);
  
  const startTime = Date.now();
  
  try {
    let chartData;
    const isHistorical = chartId.startsWith('hist-') || 
                        ['rolling-valuation', 'correlation-matrix'].includes(chartId);
    
    // Generate cache key
    const cacheKey = `${chartId}-${Array.from(selectedCompanies).sort().join(',')}-${
      chartId.startsWith('hist-') ? 
        `${document.getElementById('metricSelect')?.value}-${document.getElementById('periodSelect')?.value}-${document.getElementById('yearsSelect')?.value}` : 
        ''
    }`;
    
    // Check cache for historical data
    if (isHistorical) {
      const cached = await clientCache.get(cacheKey, true);
      if (cached) {
        console.log('Cache hit for:', cacheKey);
        renderChart(cached);
        updateMetrics(Date.now() - startTime, cached, true);
        showLoading(false);
        return;
      }
    }
    
    // Show/hide controls
    const controlsPanel = document.getElementById('chartControls');
    if (chartId.startsWith('hist-')) {
      controlsPanel.classList.remove('hidden');
    } else {
      controlsPanel.classList.add('hidden');
    }
    
    // Load chart data
    switch (chartId) {
      case 'peer-revenue':
        chartData = await loadPeerComparison(['revenue']);
        break;
      case 'peer-margins':
        chartData = await loadPeerComparison(['ebitda_margin']);
        break;
      case 'peer-valuation':
        chartData = await loadPeerComparison(['pe_ratio_ltm']);
        break;
      case 'peer-growth':
        chartData = await loadPeerGrowth();
        break;
      case 'hist-revenue':
      case 'hist-profitability':
      case 'hist-ratios':
      case 'hist-quarterly':
        chartData = await loadHistoricalAnalysis();
        break;
      case 'scatter-pe-growth':
        chartData = await loadScatterChart('revenue_growth', 'pe_ratio_ltm');
        break;
      case 'scatter-margin-size':
        chartData = await loadScatterChart('ebitda_margin', 'market_cap');
        break;
      case 'scatter-ev-performance':
        chartData = await loadScatterChart('ev_ebitda_ltm', 'roe');
        break;
      case 'scatter-efficiency':
        chartData = await loadScatterChart('asset_turnover', 'roa');
        break;
      case 'correlation-matrix':
        chartData = await loadCorrelationMatrix();
        break;
      case 'segment-breakdown':
        chartData = await loadSegmentAnalysis();
        break;
      case 'ranking-performance':
        chartData = await loadPerformanceRanking();
        break;
      case 'rolling-valuation':
        chartData = await loadRollingValuation();
        break;
      default:
        throw new Error('Unknown chart type: ' + chartId);
    }
    
    // Cache historical data
    if (isHistorical && chartData) {
      await clientCache.set(cacheKey, chartData, true);
    }
    
    renderChart(chartData);
    updateMetrics(Date.now() - startTime, chartData);
    
  } catch (error) {
    console.error('Error loading chart:', error);
    showError(error.message);
  } finally {
    showLoading(false);
  }
}

// Simplified API calls - let server handle the optimization
async function loadPeerComparison(metrics) {
  const response = await fetch('/api/charts/peer-comparison', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      companies: Array.from(selectedCompanies),
      metrics: metrics
    })
  });
  
  const result = await response.json();
  if (!result.success) throw new Error(result.error);
  
  return {
    title: { text: 'Peer Comparison', left: 'center' },
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
    legend: { data: result.data.legendData, bottom: 0 },
    xAxis: { type: 'category', data: result.data.companies },
    yAxis: { type: 'value' },
    series: result.data.series
  };
}

async function loadPeerGrowth() {
  const response = await fetch('/api/charts/peer-comparison', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      companies: Array.from(selectedCompanies),
      metrics: ['revenue_growth', 'ebitda_growth']
    })
  });
  
  const result = await response.json();
  if (!result.success) throw new Error(result.error);
  
  return {
    title: { text: 'Growth Metrics Comparison', left: 'center' },
    tooltip: { 
      trigger: 'axis', 
      axisPointer: { type: 'shadow' },
      formatter: function(params) {
        let tooltip = params[0].name + '<br/>';
        params.forEach(p => {
          tooltip += p.marker + p.seriesName + ': ' + p.value.toFixed(1) + '%<br/>';
        });
        return tooltip;
      }
    },
    legend: { data: result.data.legendData, bottom: 0 },
    xAxis: { type: 'category', data: result.data.companies },
    yAxis: { 
      type: 'value',
      axisLabel: { formatter: '{value}%' }
    },
    series: result.data.series
  };
}

async function loadHistoricalAnalysis() {
  const metric = document.getElementById('metricSelect').value;
  const periodType = document.getElementById('periodSelect').value;
  const years = parseFloat(document.getElementById('yearsSelect').value);
  
  const response = await fetch('/api/charts/historical-trends', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      companies: Array.from(selectedCompanies),
      metric: metric,
      periodType: periodType,
      years: years
    })
  });
  
  const result = await response.json();
  if (!result.success) throw new Error(result.error);
  
  return {
    title: { 
      text: `Historical ${formatMetricName(metric)} (${periodType})`, 
      left: 'center' 
    },
    tooltip: { 
      trigger: 'axis',
      formatter: function(params) {
        let tooltip = params[0].axisValue + '<br/>';
        params.forEach(p => {
          if (p.value !== null) {
            let suffix = '';
            let prefix = '';
            let decimals = 2;
            
            if (metric.includes('margin')) {
              suffix = '%';
            } else if (['revenue', 'ebitda', 'net_income', 'enterprise_value'].includes(metric)) {
              suffix = 'B';
              prefix = '$';
            } else if (['pe_ratio', 'ev_to_ebitda'].includes(metric)) {
              suffix = 'x';
              decimals = 1;
            } else if (metric === 'roe') {
              suffix = '%';
              decimals = 1;
            } else if (metric === 'eps') {
              prefix = '$';
            }
            
            tooltip += p.marker + p.seriesName + ': ' + prefix + p.value.toFixed(decimals) + suffix + '<br/>';
          }
        });
        return tooltip;
      }
    },
    legend: { data: result.data.series.map(s => s.name), bottom: 0 },
    xAxis: { 
      type: 'category', 
      data: result.data.dates,
      axisLabel: { rotate: 45 }
    },
    yAxis: { 
      type: 'value',
      name: formatMetricName(metric),
      axisLabel: { 
        formatter: function(value) {
          if (metric.includes('margin') || metric === 'roe') return value.toFixed(1) + '%';
          if (['revenue', 'ebitda', 'net_income', 'enterprise_value'].includes(metric)) return '$' + value.toFixed(1) + 'B';
          if (['pe_ratio', 'ev_to_ebitda'].includes(metric)) return value.toFixed(1) + 'x';
          if (metric === 'eps') return '$' + value.toFixed(2);
          return value.toFixed(2);
        }
      }
    },
    series: result.data.series,
    dataZoom: [{
      type: 'slider',
      start: 70,
      end: 100,
      bottom: 60
    }]
  };
}

// Other chart loading functions remain similar but simplified...
// The key optimization is that we're not doing any data processing on the client side
// and leveraging caching for historical/static data

// Optimized chart rendering with requestAnimationFrame
function renderChart(chartConfig) {
  if (!chartConfig) return;
  
  requestAnimationFrame(() => {
    const container = document.getElementById('mainChart');
    
    // Dispose existing chart
    if (chartInstance) {
      chartInstance.dispose();
    }
    
    // Create new chart instance
    chartInstance = echarts.init(container, null, {
      renderer: 'canvas',
      useDirtyRect: true
    });
    
    // Add watermark [[memory:6619552]]
    const watermarkOption = {
      graphic: [{
        type: 'text',
        left: 'center',
        top: 'middle',
        z: -1,
        style: {
          text: 'TDB Financial Analytics',
          fontSize: 40,
          fontWeight: 'bold',
          fill: 'rgba(0, 0, 0, 0.05)',
          align: 'center',
          verticalAlign: 'middle'
        }
      }]
    };
    
    // Merge options
    const finalOptions = {
      ...chartConfig,
      graphic: [
        ...(chartConfig.graphic || []),
        ...watermarkOption.graphic
      ]
    };
    
    // Set chart options
    chartInstance.setOption(finalOptions);
    
    // Make chart responsive
    const resizeObserver = new ResizeObserver(() => {
      if (chartInstance) {
        chartInstance.resize();
      }
    });
    
    resizeObserver.observe(container);
  });
}

// Helper functions
function showLoading(show) {
  const overlay = document.getElementById('loadingOverlay');
  if (overlay) {
    overlay.classList.toggle('hidden', !show);
  }
}

function showError(message) {
  const container = document.getElementById('mainChart');
  container.innerHTML = `
    <div class="flex items-center justify-center h-full">
      <div class="text-center">
        <svg class="mx-auto h-12 w-12 text-red-500 mb-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"></path>
        </svg>
        <p class="text-red-600 font-semibold">${message}</p>
      </div>
    </div>
  `;
}

function updateMetrics(queryTime, chartData, fromCache = false) {
  queryCount++;
  
  document.getElementById('queryTime').textContent = queryTime + 'ms';
  document.getElementById('dataPoints').textContent = calculateDataPoints(chartData);
  document.getElementById('cacheHit').textContent = fromCache ? 'Yes' : 'No';
  document.getElementById('totalQueries').textContent = queryCount;
}

function calculateDataPoints(chartData) {
  if (!chartData) return 0;
  
  let count = 0;
  if (chartData.series) {
    chartData.series.forEach(series => {
      if (series.data) count += series.data.length;
    });
  }
  return count;
}

function exportChart() {
  if (!chartInstance) {
    alert('No chart to export');
    return;
  }
  
  const url = chartInstance.getDataURL({
    type: 'png',
    pixelRatio: 2,
    backgroundColor: '#fff'
  });
  
  const link = document.createElement('a');
  link.download = `financial-chart-${Date.now()}.png`;
  link.href = url;
  link.click();
}

function toggleFullscreen() {
  const container = document.getElementById('mainChart');
  
  if (!document.fullscreenElement) {
    container.requestFullscreen().then(() => {
      setTimeout(() => chartInstance.resize(), 100);
    });
  } else {
    document.exitFullscreen().then(() => {
      setTimeout(() => chartInstance.resize(), 100);
    });
  }
}

function showSectorSelection() {
  const sectors = [...new Set(companies.map(c => c.sector).filter(Boolean))];
  
  const sectorDialog = document.createElement('div');
  sectorDialog.className = 'fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50';
  sectorDialog.innerHTML = `
    <div class="bg-white rounded-lg p-6 max-w-md w-full">
      <h3 class="text-lg font-semibold mb-4">Select Sector</h3>
      <div class="space-y-2">
        ${sectors.map(sector => `
          <button class="sector-btn w-full text-left px-4 py-2 rounded hover:bg-gray-100" data-sector="${sector}">
            ${sector}
          </button>
        `).join('')}
      </div>
      <button class="mt-4 bg-gray-500 text-white px-4 py-2 rounded hover:bg-gray-600" onclick="this.parentElement.parentElement.remove()">
        Cancel
      </button>
    </div>
  `;
  
  document.body.appendChild(sectorDialog);
  
  sectorDialog.querySelectorAll('.sector-btn').forEach(btn => {
    btn.addEventListener('click', (e) => {
      const sector = e.target.dataset.sector;
      selectedCompanies = new Set(
        companies.filter(c => c.sector === sector).map(c => c.ticker)
      );
      updateCompanySelection();
      debouncedChartUpdate();
      sectorDialog.remove();
    });
  });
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

async function runStressTest() {
  const modal = document.getElementById('stressTestModal');
  const resultsContainer = document.getElementById('stressTestResults');
  
  modal.classList.remove('hidden');
  resultsContainer.innerHTML = '<p class="text-gray-600">Running stress tests...</p>';
  
  try {
    const response = await fetch('/api/stress-test');
    const result = await response.json();
    
    if (result.success) {
      resultsContainer.innerHTML = `
        <div class="bg-green-50 border border-green-200 rounded p-4 mb-4">
          <h4 class="font-semibold text-green-800">Test Complete</h4>
          <p class="text-green-700">Total Duration: ${result.totalDuration}ms</p>
          <p class="text-green-700">Average Query Time: ${result.summary.avgDuration}ms</p>
          <p class="text-green-700">Total Rows Processed: ${result.summary.totalRows.toLocaleString()}</p>
          <p class="text-green-700">Performance: ${result.summary.performance}</p>
        </div>
        
        <div class="space-y-3">
          ${result.tests.map(test => `
            <div class="bg-white border rounded p-3">
              <div class="flex justify-between items-center">
                <h5 class="font-medium">${test.name}</h5>
                <span class="text-sm ${test.duration < 100 ? 'text-green-600' : test.duration < 200 ? 'text-yellow-600' : 'text-red-600'}">
                  ${test.duration}ms
                </span>
              </div>
              <p class="text-sm text-gray-600 mt-1">Rows: ${test.rowCount.toLocaleString()}</p>
              <div class="mt-2 bg-gray-200 rounded-full h-2">
                <div class="bg-blue-600 h-2 rounded-full" style="width: ${Math.min(100, (test.duration / 500) * 100)}%"></div>
              </div>
            </div>
          `).join('')}
        </div>
      `;
    } else {
      resultsContainer.innerHTML = `
        <div class="bg-red-50 border border-red-200 rounded p-4">
          <h4 class="font-semibold text-red-800">Test Failed</h4>
          <p class="text-red-700">${result.error}</p>
        </div>
      `;
    }
  } catch (error) {
    resultsContainer.innerHTML = `
      <div class="bg-red-50 border border-red-200 rounded p-4">
        <h4 class="font-semibold text-red-800">Error Running Tests</h4>
        <p class="text-red-700">${error.message}</p>
      </div>
    `;
  }
}

// Remaining chart loading functions...
async function loadScatterChart(xMetric, yMetric) {
  const response = await fetch('/api/charts/ratio-scatter', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      xMetric: xMetric,
      yMetric: yMetric,
      companies: Array.from(selectedCompanies)
    })
  });
  
  const result = await response.json();
  if (!result.success) throw new Error(result.error);
  
  return {
    title: { 
      text: `${result.data.xAxis} vs ${result.data.yAxis}`, 
      left: 'center' 
    },
    tooltip: {
      formatter: function(params) {
        return params.data.name + '<br/>' +
               result.data.xAxis + ': ' + params.data.value[0].toFixed(2) + '<br/>' +
               result.data.yAxis + ': ' + params.data.value[1].toFixed(2);
      }
    },
    xAxis: { 
      type: 'value',
      name: result.data.xAxis,
      nameLocation: 'middle',
      nameGap: 30
    },
    yAxis: { 
      type: 'value',
      name: result.data.yAxis,
      nameLocation: 'middle',
      nameGap: 40
    },
    series: [{
      type: 'scatter',
      symbolSize: 20,
      data: result.data.data,
      label: {
        show: true,
        formatter: '{@[2]}',
        position: 'top'
      },
      emphasis: {
        focus: 'series',
        itemStyle: {
          shadowBlur: 10,
          shadowOffsetX: 0,
          shadowColor: 'rgba(0, 0, 0, 0.5)'
        }
      }
    }]
  };
}

async function loadCorrelationMatrix() {
  const response = await fetch('/api/charts/correlation-matrix', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      companies: Array.from(selectedCompanies).slice(0, 10),
      period: '1Y'
    })
  });
  
  const result = await response.json();
  if (!result.success) throw new Error(result.error);
  
  return {
    title: { text: 'Stock Returns Correlation Matrix (1Y)', left: 'center' },
    tooltip: {
      position: 'top',
      formatter: function(params) {
        return result.data.tickers[params.value[0]] + ' - ' +
               result.data.tickers[params.value[1]] + ': ' +
               params.value[2].toFixed(3);
      }
    },
    grid: {
      height: '50%',
      top: '10%'
    },
    xAxis: {
      type: 'category',
      data: result.data.tickers,
      splitArea: { show: true }
    },
    yAxis: {
      type: 'category',
      data: result.data.tickers,
      splitArea: { show: true }
    },
    visualMap: {
      min: -1,
      max: 1,
      calculable: true,
      orient: 'horizontal',
      left: 'center',
      bottom: '15%',
      inRange: {
        color: ['#313695', '#4575b4', '#74add1', '#abd9e9', '#e0f3f8', '#ffffbf', '#fee090', '#fdae61', '#f46d43', '#d73027', '#a50026']
      }
    },
    series: [{
      name: 'Correlation',
      type: 'heatmap',
      data: result.data.matrix,
      label: {
        show: true,
        formatter: function(params) {
          return params.value[2].toFixed(2);
        }
      },
      emphasis: {
        itemStyle: {
          shadowBlur: 10,
          shadowColor: 'rgba(0, 0, 0, 0.5)'
        }
      }
    }]
  };
}

async function loadSegmentAnalysis() {
  if (selectedCompanies.size !== 1) {
    alert('Please select exactly one company for segment analysis');
    return null;
  }
  
  const company = Array.from(selectedCompanies)[0];
  const response = await fetch('/api/charts/segment-analysis', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      company: company,
      years: 3
    })
  });
  
  const result = await response.json();
  if (!result.success) {
    if (result.fallbackChart) {
      return loadPeerComparison(['revenue']);
    }
    throw new Error(result.error);
  }
  
  return {
    title: { text: `${company} Revenue by Segment`, left: 'center' },
    tooltip: {
      trigger: 'axis',
      axisPointer: {
        type: 'cross',
        label: { backgroundColor: '#6a7985' }
      }
    },
    legend: {
      data: result.data.series.map(s => s.name),
      bottom: 0
    },
    xAxis: {
      type: 'category',
      data: result.data.periods,
      boundaryGap: false
    },
    yAxis: {
      type: 'value',
      name: 'Revenue ($B)'
    },
    series: result.data.series
  };
}

async function loadPerformanceRanking() {
  const response = await fetch('/api/charts/performance-ranking', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      metric: 'revenue_growth',
      limit: 15
    })
  });
  
  const result = await response.json();
  if (!result.success) throw new Error(result.error);
  
  return {
    title: { text: 'Top Performers by Revenue Growth', left: 'center' },
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'shadow' },
      formatter: function(params) {
        return params[0].name + ': ' + params[0].value.toFixed(1) + '%';
      }
    },
    xAxis: {
      type: 'value',
      name: result.data.metric,
      axisLabel: { formatter: '{value}%' }
    },
    yAxis: {
      type: 'category',
      data: result.data.companies
    },
    series: [{
      type: 'bar',
      data: result.data.values,
      itemStyle: {
        borderRadius: [0, 4, 4, 0],
        color: new echarts.graphic.LinearGradient(0, 0, 1, 0, [
          { offset: 0, color: '#83bff6' },
          { offset: 0.5, color: '#188df0' },
          { offset: 1, color: '#188df0' }
        ])
      }
    }]
  };
}

async function loadRollingValuation() {
  const response = await fetch('/api/charts/ev-ebitda-rolling', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      companies: Array.from(selectedCompanies).slice(0, 5),
      days: 252
    })
  });
  
  const result = await response.json();
  if (!result.success) throw new Error(result.error);
  
  return {
    title: { text: 'Rolling EV/EBITDA (Daily)', left: 'center' },
    tooltip: {
      trigger: 'axis',
      formatter: function(params) {
        let tooltip = params[0].axisValue + '<br/>';
        params.forEach(p => {
          tooltip += p.marker + p.seriesName + ': ' + p.value.toFixed(2) + 'x<br/>';
        });
        return tooltip;
      }
    },
    legend: {
      data: result.data.series.map(s => s.name),
      bottom: 0
    },
    xAxis: {
      type: 'category',
      data: result.data.dates,
      axisLabel: { rotate: 45 }
    },
    yAxis: {
      type: 'value',
      name: 'EV/EBITDA',
      axisLabel: { formatter: '{value}x' }
    },
    series: result.data.series,
    dataZoom: [{
      type: 'inside',
      start: 70,
      end: 100
    }, {
      start: 70,
      end: 100,
      bottom: 60
    }]
  };
}










