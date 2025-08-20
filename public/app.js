// Global chart instance
let currentChart = null;

// Initialize the app
document.addEventListener('DOMContentLoaded', async () => {
    // Load company info
    await loadCompanyInfo();
    
    // Set up event listeners
    document.getElementById('generateBtn').addEventListener('click', generateChart);
    document.getElementById('queryInput').addEventListener('keypress', (e) => {
        if (e.key === 'Enter' && e.ctrlKey) {
            generateChart();
        }
    });
    
    // Example prompt clicks
    document.querySelectorAll('.example-prompt').forEach(el => {
        el.addEventListener('click', () => {
            document.getElementById('queryInput').value = el.textContent.trim();
            generateChart();
        });
    });
});

// Load company information
async function loadCompanyInfo() {
    try {
        const response = await fetch('/api/info');
        const data = await response.json();
        
        // Display companies
        const companyList = document.getElementById('companyList');
        data.companies.forEach(company => {
            const div = document.createElement('div');
            div.className = 'p-2 bg-gray-50 rounded text-center';
            div.innerHTML = `
                <div class="font-semibold">${company.ticker}</div>
                <div class="text-xs text-gray-600">${company.sector || 'N/A'}</div>
            `;
            companyList.appendChild(div);
        });
    } catch (error) {
        console.error('Error loading company info:', error);
    }
}

// Generate chart based on query
async function generateChart() {
    const query = document.getElementById('queryInput').value.trim();
    if (!query) {
        alert('Please enter a query');
        return;
    }
    
    // Show loading
    document.getElementById('loading').classList.add('show');
    document.getElementById('generateBtn').disabled = true;
    
    try {
        const response = await fetch('/api/chart', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ prompt: query })
        });
        
        const result = await response.json();
        
        if (result.success) {
            // Destroy existing chart
            if (currentChart) {
                currentChart.destroy();
            }
            
            // Create new chart
            const ctx = document.getElementById('chartCanvas').getContext('2d');
            currentChart = new Chart(ctx, result.chartConfig);
            
            // Update chart info
            document.getElementById('chartInfo').innerHTML = `
                <h2 class="text-xl font-semibold">Chart: ${query}</h2>
                <p class="text-gray-600 text-sm mt-1">
                    Type: ${result.parsed.chartType} | 
                    Metric: ${result.parsed.metrics.join(', ')} | 
                    Companies: ${result.parsed.companies.length}
                </p>
            `;
            
            // Show notes
            if (result.notes && result.notes.length > 0) {
                document.getElementById('notes').innerHTML = `
                    <div class="bg-yellow-50 border border-yellow-200 rounded p-3">
                        <h4 class="font-semibold text-yellow-800 mb-1">Notes:</h4>
                        <ul class="list-disc list-inside text-yellow-700">
                            ${result.notes.map(note => `<li>${note}</li>`).join('')}
                        </ul>
                    </div>
                `;
            } else {
                document.getElementById('notes').innerHTML = '';
            }
            
            // Show parsed info
            document.getElementById('dataInfo').classList.remove('hidden');
            document.getElementById('parsedInfo').innerHTML = `
                <div><strong>Chart Type:</strong> ${result.parsed.chartType}</div>
                <div><strong>Metrics:</strong> ${result.parsed.metrics.join(', ')}</div>
                <div><strong>Period:</strong> ${result.parsed.period}</div>
                <div><strong>Companies:</strong> ${result.parsed.companies.join(', ')}</div>
                <div><strong>Data Points:</strong> ${result.dataCount}</div>
            `;
        } else {
            // Handle error with suggestions
            if (result.message) {
                document.getElementById('chartInfo').innerHTML = `
                    <h2 class="text-xl font-semibold text-red-600">Data Not Available</h2>
                    <p class="text-gray-600 mt-2">${result.message}</p>
                `;
                
                if (result.suggestions && result.suggestions.length > 0) {
                    document.getElementById('notes').innerHTML = `
                        <div class="bg-blue-50 border border-blue-200 rounded p-3">
                            <h4 class="font-semibold text-blue-800 mb-2">Try these queries instead:</h4>
                            <ul class="list-disc list-inside text-blue-700">
                                ${result.suggestions.map(s => `<li class="cursor-pointer hover:underline" onclick="document.getElementById('queryInput').value='${s}'; generateChart();">${s}</li>`).join('')}
                            </ul>
                        </div>
                    `;
                }
            } else {
                alert('Error generating chart: ' + result.error);
            }
            console.error('Chart error:', result);
        }
    } catch (error) {
        alert('Error: ' + error.message);
        console.error('Error:', error);
    } finally {
        document.getElementById('loading').classList.remove('show');
        document.getElementById('generateBtn').disabled = false;
    }
}

// Utility function to format numbers
function formatNumber(num) {
    if (num >= 1e9) {
        return (num / 1e9).toFixed(1) + 'B';
    } else if (num >= 1e6) {
        return (num / 1e6).toFixed(1) + 'M';
    } else if (num >= 1e3) {
        return (num / 1e3).toFixed(1) + 'K';
    }
    return num.toFixed(2);
}
