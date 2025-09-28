const axios = require('axios');
const { performance } = require('perf_hooks');

const API_BASE = 'http://localhost:3001';

// Test configuration
const TEST_COMPANIES = ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'META'];
const TEST_ITERATIONS = 3;

// Performance metrics storage
const results = {
  original: {},
  optimized: {},
  improvements: {}
};

// Test scenarios
const testScenarios = [
  {
    name: 'Peer Comparison',
    endpoint: '/api/charts/peer-comparison',
    payload: {
      companies: TEST_COMPANIES,
      metrics: ['revenue', 'ebitda_margin', 'pe_ratio_ltm']
    }
  },
  {
    name: 'Historical Trends (2 years quarterly)',
    endpoint: '/api/charts/historical-trends',
    payload: {
      companies: TEST_COMPANIES,
      metric: 'revenue',
      periodType: 'quarterly',
      years: 2
    }
  },
  {
    name: 'Historical Trends (Daily Valuation)',
    endpoint: '/api/charts/historical-trends',
    payload: {
      companies: TEST_COMPANIES.slice(0, 3),
      metric: 'pe_ratio',
      periodType: 'daily',
      years: 1
    }
  },
  {
    name: 'Scatter Plot',
    endpoint: '/api/charts/ratio-scatter',
    payload: {
      xMetric: 'revenue_growth',
      yMetric: 'pe_ratio_ltm',
      companies: TEST_COMPANIES
    }
  },
  {
    name: 'EV/EBITDA Rolling',
    endpoint: '/api/charts/ev-ebitda-rolling',
    payload: {
      companies: TEST_COMPANIES,
      days: 252
    }
  },
  {
    name: 'Correlation Matrix',
    endpoint: '/api/charts/correlation-matrix',
    payload: {
      companies: TEST_COMPANIES,
      period: '1Y'
    }
  }
];

// Helper function to run a single test
async function runTest(scenario, baseUrl) {
  const times = [];
  const sizes = [];
  let errors = 0;
  
  for (let i = 0; i < TEST_ITERATIONS; i++) {
    try {
      const start = performance.now();
      const response = await axios.post(
        `${baseUrl}${scenario.endpoint}`,
        scenario.payload,
        {
          headers: { 'Content-Type': 'application/json' },
          timeout: 10000
        }
      );
      const end = performance.now();
      
      times.push(end - start);
      sizes.push(JSON.stringify(response.data).length);
      
      // Add delay between requests
      await new Promise(resolve => setTimeout(resolve, 500));
    } catch (error) {
      errors++;
      console.error(`Error in ${scenario.name}:`, error.message);
    }
  }
  
  if (times.length > 0) {
    return {
      avgTime: times.reduce((a, b) => a + b, 0) / times.length,
      minTime: Math.min(...times),
      maxTime: Math.max(...times),
      avgSize: sizes.reduce((a, b) => a + b, 0) / sizes.length,
      errors: errors,
      successRate: ((TEST_ITERATIONS - errors) / TEST_ITERATIONS) * 100
    };
  }
  
  return null;
}

// Run all tests
async function runAllTests(serverType) {
  console.log(`\n🧪 Testing ${serverType.toUpperCase()} Server`);
  console.log('=' .repeat(60));
  
  const testResults = {};
  
  for (const scenario of testScenarios) {
    console.log(`\nTesting: ${scenario.name}`);
    process.stdout.write('Progress: ');
    
    const result = await runTest(scenario, API_BASE);
    
    if (result) {
      testResults[scenario.name] = result;
      console.log('\n✅ Complete');
      console.log(`   Average: ${result.avgTime.toFixed(0)}ms`);
      console.log(`   Min/Max: ${result.minTime.toFixed(0)}ms / ${result.maxTime.toFixed(0)}ms`);
      console.log(`   Response size: ${(result.avgSize / 1024).toFixed(1)}KB`);
      console.log(`   Success rate: ${result.successRate}%`);
    } else {
      console.log('\n❌ Failed - all requests errored');
    }
  }
  
  return testResults;
}

// Calculate improvements
function calculateImprovements() {
  console.log('\n📊 PERFORMANCE IMPROVEMENTS');
  console.log('=' .repeat(60));
  
  for (const scenario of Object.keys(results.original)) {
    if (results.optimized[scenario]) {
      const original = results.original[scenario];
      const optimized = results.optimized[scenario];
      
      const timeImprovement = ((original.avgTime - optimized.avgTime) / original.avgTime) * 100;
      const sizeReduction = ((original.avgSize - optimized.avgSize) / original.avgSize) * 100;
      
      console.log(`\n${scenario}:`);
      console.log(`   Response time: ${original.avgTime.toFixed(0)}ms → ${optimized.avgTime.toFixed(0)}ms (${timeImprovement > 0 ? '-' : '+'}${Math.abs(timeImprovement).toFixed(1)}%)`);
      console.log(`   Response size: ${(original.avgSize/1024).toFixed(1)}KB → ${(optimized.avgSize/1024).toFixed(1)}KB (${sizeReduction > 0 ? '-' : '+'}${Math.abs(sizeReduction).toFixed(1)}%)`);
      
      results.improvements[scenario] = {
        timeImprovement,
        sizeReduction,
        absoluteTimeSaved: original.avgTime - optimized.avgTime
      };
    }
  }
  
  // Overall summary
  const avgTimeImprovement = Object.values(results.improvements)
    .reduce((sum, imp) => sum + imp.timeImprovement, 0) / Object.keys(results.improvements).length;
  
  const totalTimeSaved = Object.values(results.improvements)
    .reduce((sum, imp) => sum + imp.absoluteTimeSaved, 0);
  
  console.log('\n' + '='.repeat(60));
  console.log('🎯 OVERALL PERFORMANCE SUMMARY');
  console.log('='.repeat(60));
  console.log(`Average performance improvement: ${avgTimeImprovement.toFixed(1)}%`);
  console.log(`Total time saved across all tests: ${totalTimeSaved.toFixed(0)}ms`);
  
  // Identify best and worst improvements
  const sortedImprovements = Object.entries(results.improvements)
    .sort((a, b) => b[1].timeImprovement - a[1].timeImprovement);
  
  console.log(`\nBest improvement: ${sortedImprovements[0][0]} (${sortedImprovements[0][1].timeImprovement.toFixed(1)}% faster)`);
  console.log(`Needs attention: ${sortedImprovements[sortedImprovements.length - 1][0]} (${sortedImprovements[sortedImprovements.length - 1][1].timeImprovement.toFixed(1)}% change)`);
}

// Main execution
async function main() {
  console.log('🚀 ECHARTS FINANCIAL APP PERFORMANCE TEST');
  console.log('=' .repeat(60));
  console.log('This test will compare the original and optimized servers.');
  console.log('Make sure both servers are available for testing.');
  
  try {
    // Test if server is running
    await axios.get(`${API_BASE}/api/companies`);
  } catch (error) {
    console.error('\n❌ Server is not running on port 3001');
    console.error('Please start the server first: npm start');
    process.exit(1);
  }
  
  // Get current server type
  console.log('\nWhich server is currently running?');
  console.log('1. Original server (server.js)');
  console.log('2. Optimized server (server-optimized.js)');
  
  const readline = require('readline').createInterface({
    input: process.stdin,
    output: process.stdout
  });
  
  readline.question('Enter 1 or 2: ', async (answer) => {
    const serverType = answer === '2' ? 'optimized' : 'original';
    
    // Run tests
    results[serverType] = await runAllTests(serverType);
    
    // Ask to switch servers
    console.log('\n📝 First round of tests complete.');
    console.log('Please switch to the other server version and press Enter to continue...');
    
    readline.question('Press Enter when ready: ', async () => {
      const otherType = serverType === 'original' ? 'optimized' : 'original';
      
      // Run tests on other server
      results[otherType] = await runAllTests(otherType);
      
      // Calculate and display improvements
      calculateImprovements();
      
      // Save results to file
      const report = {
        timestamp: new Date().toISOString(),
        results: results,
        summary: {
          avgImprovement: Object.values(results.improvements)
            .reduce((sum, imp) => sum + imp.timeImprovement, 0) / Object.keys(results.improvements).length,
          scenarios: Object.keys(results.improvements).length
        }
      };
      
      require('fs').writeFileSync(
        'performance_test_results.json',
        JSON.stringify(report, null, 2)
      );
      
      console.log('\n✅ Results saved to performance_test_results.json');
      
      readline.close();
      process.exit(0);
    });
  });
}

// Run the test
if (require.main === module) {
  main().catch(console.error);
}










