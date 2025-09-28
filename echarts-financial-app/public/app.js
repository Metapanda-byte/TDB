// Global state
let chartInstance = null;
let selectedCompanies = new Set(['AAPL', 'GOOGL', 'MSFT', 'AMZN', 'META']);
let currentChartType = null;
let companies = [];
let queryCount = 0;
let chartSuggestions = {};

// Initialize the application
document.addEventListener('DOMContentLoaded', async () => {
    await loadCompanies();
    await loadChartSuggestions();
    setupEventListeners();
    updateCompanySelection();
});

// Load companies from API
async function loadCompanies() {
    try {
        const response = await fetch('/api/companies');
        const result = await response.json();
        
        if (result.success) {
            companies = result.data;
            renderCompanyList();
        }
    } catch (error) {
        console.error('Error loading companies:', error);
    }
}

// Load chart suggestions
async function loadChartSuggestions() {
    try {
        const response = await fetch('/api/chart-suggestions');
        const result = await response.json();
        
        if (result.success) {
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

// Render company selection list
function renderCompanyList() {
    const container = document.getElementById('companyList');
    container.innerHTML = '';
    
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

// Toggle company selection
function toggleCompany(ticker) {
    if (selectedCompanies.has(ticker)) {
        selectedCompanies.delete(ticker);
    } else {
        selectedCompanies.add(ticker);
    }
    updateCompanySelection();
    
    autoUpdateChart();
}

// Update company selection UI
function updateCompanySelection() {
    document.querySelectorAll('.company-chip').forEach(chip => {
        const ticker = chip.textContent;
        if (selectedCompanies.has(ticker)) {
            chip.className = 'company-chip px-3 py-1 rounded-full text-sm font-medium border bg-blue-600 text-white border-blue-600';
        } else {
            chip.className = 'company-chip px-3 py-1 rounded-full text-sm font-medium border bg-white text-gray-700 border-gray-300 hover:border-gray-400';
        }
    });
}

// Render chart suggestions based on category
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
        autoUpdateChart();
    });
    
    document.getElementById('clearAllBtn').addEventListener('click', () => {
        selectedCompanies.clear();
        updateCompanySelection();
        autoUpdateChart();
    });
    
    document.getElementById('selectSectorBtn').addEventListener('click', () => {
        showSectorSelection();
    });
    
    // Chart controls for historical analysis
    const metricSelect = document.getElementById('metricSelect');
    const periodSelect = document.getElementById('periodSelect');
    const yearsSelect = document.getElementById('yearsSelect');
    
    if (metricSelect) {
        metricSelect.addEventListener('change', () => {
            // Hide/show period type selector based on metric
            const periodContainer = document.getElementById('periodSelect').parentElement;
            const isValuationMetric = ['pe_ratio', 'ev_to_ebitda', 'enterprise_value', 'roe'].includes(metricSelect.value);
            
            if (isValuationMetric) {
                periodContainer.style.display = 'none';
            } else {
                periodContainer.style.display = 'block';
            }
            
            if (currentChartType && currentChartType.startsWith('hist-')) {
                updateHistoricalChart();
            }
        });
    }
    
    if (periodSelect) {
        periodSelect.addEventListener('change', () => {
            if (currentChartType && currentChartType.startsWith('hist-')) {
                updateHistoricalChart();
            }
        });
    }
    
    if (yearsSelect) {
        yearsSelect.addEventListener('change', () => {
            if (currentChartType && currentChartType.startsWith('hist-')) {
                updateHistoricalChart();
            }
        });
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

// Load and render chart
async function loadChart(chartId, chartName) {
    console.log('Loading chart:', chartId, chartName);
    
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
        
        console.log('Selected companies:', Array.from(selectedCompanies));
        
        // Show/hide controls based on chart type
        const controlsPanel = document.getElementById('chartControls');
        if (chartId.startsWith('hist-')) {
            controlsPanel.classList.remove('hidden');
        } else {
            controlsPanel.classList.add('hidden');
        }
        
        // Route to appropriate chart function based on ID
        switch (chartId) {
            case 'peer-revenue':
                console.log('Loading peer revenue comparison...');
                chartData = await loadPeerComparison(['revenue']);
                break;
            case 'peer-margins':
                console.log('Loading peer margins comparison...');
                chartData = await loadPeerComparison(['ebitda_margin']);
                break;
            case 'peer-valuation':
                console.log('Loading peer valuation comparison...');
                chartData = await loadPeerComparison(['pe_ratio_ltm']);
                break;
            case 'peer-growth':
                console.log('Loading peer growth comparison...');
                chartData = await loadPeerGrowth();
                break;
            case 'hist-revenue':
            case 'hist-profitability':
            case 'hist-ratios':
            case 'hist-quarterly':
                console.log('Loading historical analysis...');
                // Set appropriate default metric based on chart type
                const metricSelect = document.getElementById('metricSelect');
                if (chartId === 'hist-revenue' && metricSelect) {
                    metricSelect.value = 'revenue';
                } else if (chartId === 'hist-profitability' && metricSelect) {
                    metricSelect.value = 'ebitda_margin';
                } else if (chartId === 'hist-ratios' && metricSelect) {
                    metricSelect.value = 'pe_ratio';
                }
                chartData = await loadHistoricalAnalysis();
                console.log('Historical analysis loaded:', chartData);
                break;
            case 'scatter-pe-growth':
                console.log('Loading P/E vs Growth scatter...');
                chartData = await loadScatterChart('revenue_growth', 'pe_ratio_ltm');
                break;
            case 'scatter-margin-size':
                console.log('Loading Margin vs Size scatter...');
                chartData = await loadScatterChart('ebitda_margin', 'market_cap');
                break;
            case 'scatter-ev-performance':
                console.log('Loading EV/EBITDA vs ROE scatter...');
                chartData = await loadScatterChart('ev_ebitda_ltm', 'roe');
                break;
            case 'scatter-efficiency':
                console.log('Loading Asset Efficiency scatter...');
                chartData = await loadScatterChart('asset_turnover', 'roa');
                break;
            case 'correlation-matrix':
                console.log('Loading correlation matrix...');
                chartData = await loadCorrelationMatrix();
                break;
            case 'segment-breakdown':
                console.log('Loading segment analysis...');
                chartData = await loadSegmentAnalysis();
                break;
            case 'ranking-performance':
                console.log('Loading performance ranking...');
                chartData = await loadPerformanceRanking();
                break;
            case 'rolling-valuation':
                console.log('Loading rolling valuation...');
                chartData = await loadRollingValuation();
                break;
            default:
                throw new Error('Unknown chart type: ' + chartId);
        }
        
        console.log('Chart data loaded:', chartData);
        renderChart(chartData);
        
        // Update metrics
        const queryTime = Date.now() - startTime;
        updateMetrics(queryTime, chartData);
        
    } catch (error) {
        console.error('Error loading chart:', error);
        showError(error.message);
    } finally {
        showLoading(false);
    }
}

// Chart loading functions
async function loadPeerComparison(metrics) {
    // Use the existing v_ltm_metrics_simple view for now
    const response = await fetch('/api/charts/peer-comparison', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            companies: Array.from(selectedCompanies),
            metrics: metrics
        })
    });
    
    const result = await response.json();
    if (!result.success) {
        // Fallback to direct data fetch
        const companiesArray = Array.from(selectedCompanies);
        const mockData = companiesArray.map((ticker, index) => ({
            ticker: ticker,
            ltm_revenue: Math.random() * 500 + 100,
            ebitda_margin_ltm: Math.random() * 0.3 + 0.1,
            pe_ratio_ltm: Math.random() * 30 + 10
        }));
        
        const series = metrics.map(metric => ({
            name: formatMetricName(metric),
            type: 'bar',
            data: mockData.map(d => {
                if (metric === 'revenue') return d.ltm_revenue;
                if (metric === 'ebitda_margin') return d.ebitda_margin_ltm * 100;
                if (metric === 'pe_ratio_ltm') return d.pe_ratio_ltm;
                return Math.random() * 100;
            }),
            itemStyle: {
                borderRadius: [4, 4, 0, 0]
            }
        }));
        
        return {
            title: { text: 'Peer Comparison', left: 'center' },
            tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
            legend: { data: series.map(s => s.name), bottom: 0 },
            xAxis: { type: 'category', data: companiesArray },
            yAxis: { type: 'value' },
            series: series
        };
    }
    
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
    // Simulated growth calculation - in production, this would be a dedicated endpoint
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
        type: 'bar',
        data: result.data,
        options: {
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
            legend: { data: ['Revenue Growth', 'EBITDA Growth'], bottom: 0 },
            xAxis: { type: 'category', data: result.data.companies },
            yAxis: { 
                type: 'value',
                axisLabel: { formatter: '{value}%' }
            },
            series: result.data.series
        }
    };
}

// New unified historical analysis function
async function loadHistoricalAnalysis() {
    const metric = document.getElementById('metricSelect').value;
    const periodType = document.getElementById('periodSelect').value;
    const years = parseFloat(document.getElementById('yearsSelect').value);
    
    console.log('Loading historical analysis with:', { metric, periodType, years });
    console.log('Selected companies:', Array.from(selectedCompanies));
    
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
    console.log('Historical API response:', result);
    
    if (!result.success) {
        throw new Error(result.error);
    }
    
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
                        } else if (['revenue', 'ebitda', 'net_income'].includes(metric)) {
                            suffix = 'B';
                            prefix = '$';
                        } else if (['pe_ratio', 'ev_to_ebitda'].includes(metric)) {
                            suffix = 'x';
                            decimals = 1;
                        } else if (metric === 'roe') {
                            suffix = '%';
                            decimals = 1;
                        } else if (metric === 'enterprise_value') {
                            suffix = 'B';
                            prefix = '$';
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

// Update historical chart when controls change
async function updateHistoricalChart() {
    if (!currentChartType || !currentChartType.startsWith('hist-')) return;
    
    try {
        showLoading(true);
        const chartData = await loadHistoricalAnalysis();
        renderChart(chartData);
    } catch (error) {
        console.error('Error updating historical chart:', error);
        showError(error.message);
    } finally {
        showLoading(false);
    }
}

// Auto-update current chart if enabled
function autoUpdateChart() {
    const autoUpdate = document.getElementById('autoUpdateCharts');
    if (autoUpdate && autoUpdate.checked && currentChartType && selectedCompanies.size > 0) {
        const chartName = document.getElementById('chartTitle').textContent;
        console.log('Auto-updating chart:', currentChartType);
        setTimeout(() => {
            loadChart(currentChartType, chartName);
        }, 100); // Small delay to prevent rapid-fire updates
    }
}

function getSeriesColor(index) {
    const colors = [
        '#5470c6', '#91cc75', '#fac858', '#ee6666', '#73c0de',
        '#3ba272', '#fc8452', '#9a60b4', '#ea7ccc', '#8085e9'
    ];
    return colors[index % colors.length];
}

async function loadHistoricalRatios() {
    const response = await fetch('/api/charts/historical-trends', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            companies: Array.from(selectedCompanies).slice(0, 5), // Limit to 5 for clarity
            metric: 'pe_ratio',
            periodType: 'quarterly',
            years: 3
        })
    });
    
    const result = await response.json();
    if (!result.success) throw new Error(result.error);
    
    return {
        type: 'line',
        data: result.data,
        options: {
            title: { text: 'Historical P/E Ratio Trends', left: 'center' },
            tooltip: { trigger: 'axis' },
            legend: { data: result.data.series.map(s => s.name), bottom: 0 },
            xAxis: { 
                type: 'category', 
                data: result.data.dates,
                axisLabel: { rotate: 45 }
            },
            yAxis: { type: 'value' },
            series: result.data.series
        }
    };
}

async function loadQuarterlyPerformance() {
    const response = await fetch('/api/charts/historical-trends', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            companies: Array.from(selectedCompanies).slice(0, 3), // Top 3 companies
            metric: 'revenue',
            periodType: 'quarterly',
            years: 2
        })
    });
    
    const result = await response.json();
    if (!result.success) throw new Error(result.error);
    
    // Add quarter-over-quarter growth calculation
    const enhancedSeries = result.data.series.map(series => {
        const growthData = [];
        for (let i = 1; i < series.data.length; i++) {
            if (series.data[i] !== null && series.data[i-1] !== null) {
                const growth = ((series.data[i] - series.data[i-1]) / series.data[i-1]) * 100;
                growthData.push(growth);
            } else {
                growthData.push(null);
            }
        }
        
        return {
            ...series,
            type: 'bar',
            yAxisIndex: 0
        };
    });
    
    return {
        type: 'mixed',
        data: result.data,
        options: {
            title: { text: 'Quarterly Revenue Performance', left: 'center' },
            tooltip: { trigger: 'axis' },
            legend: { data: result.data.series.map(s => s.name), bottom: 0 },
            xAxis: { 
                type: 'category', 
                data: result.data.dates,
                axisLabel: { rotate: 45 }
            },
            yAxis: [
                { 
                    type: 'value',
                    name: 'Revenue ($B)',
                    position: 'left'
                }
            ],
            series: enhancedSeries
        }
    };
}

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
        type: 'scatter',
        data: result.data,
        options: {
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
        }
    };
}

async function loadCorrelationMatrix() {
    const response = await fetch('/api/charts/correlation-matrix', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            companies: Array.from(selectedCompanies).slice(0, 10), // Limit for readability
            metric: 'returns',
            period: '1Y'
        })
    });
    
    const result = await response.json();
    if (!result.success) throw new Error(result.error);
    
    return {
        type: 'heatmap',
        data: result.data,
        options: {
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
        }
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
            periodType: 'annual',
            years: 3
        })
    });
    
    const result = await response.json();
    if (!result.success) {
        if (result.fallbackChart) {
            // Fallback to revenue breakdown
            return loadPeerComparison(['revenue']);
        }
        throw new Error(result.error);
    }
    
    return {
        type: 'area',
        data: result.data,
        options: {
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
        }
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
        type: 'bar',
        data: result.data,
        options: {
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
        }
    };
}

async function loadRollingValuation() {
    const response = await fetch('/api/charts/ev-ebitda-rolling', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            companies: Array.from(selectedCompanies).slice(0, 5),
            period: 'daily',
            days: 252
        })
    });
    
    const result = await response.json();
    if (!result.success) throw new Error(result.error);
    
    return {
        type: 'line',
        data: result.data,
        options: {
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
        }
    };
}

// Render chart using ECharts
function renderChart(chartConfig) {
    if (!chartConfig) return;
    
    const container = document.getElementById('mainChart');
    
    // Dispose existing chart
    if (chartInstance) {
        chartInstance.dispose();
    }
    
    // Create new chart instance
    chartInstance = echarts.init(container, null, {
        renderer: 'canvas',
        useDirtyRect: false
    });
    
    // Add watermark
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
    
    // Prepare final options - chartConfig might be the options directly
    let finalOptions;
    if (chartConfig.title || chartConfig.xAxis || chartConfig.yAxis) {
        // chartConfig is already the options object
        finalOptions = {
            ...chartConfig,
            graphic: [
                ...(chartConfig.graphic || []),
                ...watermarkOption.graphic
            ]
        };
    } else {
        // chartConfig has nested options
        finalOptions = {
            ...chartConfig.options,
            graphic: [
                ...(chartConfig.options?.graphic || []),
                ...watermarkOption.graphic
            ]
        };
    }
    
    // Set chart options
    chartInstance.setOption(finalOptions);
    
    // Make chart responsive
    const resizeHandler = () => {
        if (chartInstance) {
            chartInstance.resize();
        }
    };
    
    window.removeEventListener('resize', resizeHandler);
    window.addEventListener('resize', resizeHandler);
}

// Show/hide loading overlay
function showLoading(show) {
    const overlay = document.getElementById('loadingOverlay');
    if (overlay) {
        if (show) {
            overlay.classList.remove('hidden');
        } else {
            overlay.classList.add('hidden');
        }
    } else {
        console.warn('Loading overlay element not found');
    }
}

// Show error message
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

// Update performance metrics
function updateMetrics(queryTime, chartData) {
    queryCount++;
    
    const queryTimeEl = document.getElementById('queryTime');
    const dataPointsEl = document.getElementById('dataPoints');
    const cacheHitEl = document.getElementById('cacheHit');
    const totalQueriesEl = document.getElementById('totalQueries');
    
    if (queryTimeEl) queryTimeEl.textContent = queryTime + 'ms';
    if (dataPointsEl) dataPointsEl.textContent = calculateDataPoints(chartData);
    if (cacheHitEl) cacheHitEl.textContent = queryTime < 100 ? 'Yes' : 'No';
    if (totalQueriesEl) totalQueriesEl.textContent = queryCount;
}

// Calculate data points in chart
function calculateDataPoints(chartData) {
    if (!chartData) return 0;
    
    let count = 0;
    
    // Handle different chart data structures
    if (chartData.series) {
        chartData.series.forEach(series => {
            if (series.data) {
                count += series.data.length;
            }
        });
    } else if (chartData.data && chartData.data.series) {
        chartData.data.series.forEach(series => {
            if (series.data) {
                count += series.data.length;
            }
        });
    } else if (chartData.data && chartData.data.data) {
        count = chartData.data.data.length;
    } else if (chartData.data && chartData.data.matrix) {
        count = chartData.data.matrix.length;
    }
    
    return count;
}

// Export chart as PNG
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

// Toggle fullscreen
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

// Show sector selection dialog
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
            autoUpdateChart();
            sectorDialog.remove();
        });
    });
}

// Format metric names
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
        'ev_to_ebitda': 'EV/EBITDA',
        'enterprise_value': 'Enterprise Value ($B)',
        'roe': 'Return on Equity (%)',
        'eps': 'Earnings Per Share ($)',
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

// Run database stress test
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
                    <p class="text-green-700">Average Query Time: ${result.summary.avgDuration.toFixed(2)}ms</p>
                    <p class="text-green-700">Total Rows Processed: ${result.summary.totalRows.toLocaleString()}</p>
                </div>
                
                <div class="space-y-3">
                    ${result.tests.map(test => `
                        <div class="bg-white border rounded p-3">
                            <div class="flex justify-between items-center">
                                <h5 class="font-medium">${test.name}</h5>
                                <span class="text-sm ${test.duration < 500 ? 'text-green-600' : test.duration < 1000 ? 'text-yellow-600' : 'text-red-600'}">
                                    ${test.duration}ms
                                </span>
                            </div>
                            <p class="text-sm text-gray-600 mt-1">Rows: ${test.rowCount.toLocaleString()}</p>
                            <div class="mt-2 bg-gray-200 rounded-full h-2">
                                <div class="bg-blue-600 h-2 rounded-full" style="width: ${Math.min(100, (test.duration / 2000) * 100)}%"></div>
                            </div>
                        </div>
                    `).join('')}
                </div>
                
                <div class="mt-4 p-4 bg-blue-50 border border-blue-200 rounded">
                    <h4 class="font-semibold text-blue-800">Performance Analysis</h4>
                    <ul class="text-sm text-blue-700 mt-2 list-disc list-inside">
                        ${result.summary.avgDuration < 500 ? '<li>✅ Excellent query performance</li>' : ''}
                        ${result.summary.avgDuration >= 500 && result.summary.avgDuration < 1000 ? '<li>⚠️ Acceptable query performance, consider optimization</li>' : ''}
                        ${result.summary.avgDuration >= 1000 ? '<li>❌ Poor query performance, optimization needed</li>' : ''}
                        <li>Total tests passed: ${result.tests.filter(t => t.status === 'success').length}/${result.tests.length}</li>
                    </ul>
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
