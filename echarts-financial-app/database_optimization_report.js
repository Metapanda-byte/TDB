const { createClient } = require('@supabase/supabase-js');

// Initialize Supabase client
const supabase = createClient(
  process.env.SUPABASE_URL || 'https://oszqfdvozfojbvunerdw.supabase.co',
  process.env.SUPABASE_ANON_KEY || 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4'
);

async function analyzeQueryPerformance() {
  console.log('🔍 DATABASE OPTIMIZATION ANALYSIS\n');
  console.log('=' .repeat(80));
  
  const testQueries = [
    {
      name: 'Historical Trends Query (5 companies, 2 years quarterly)',
      query: async () => {
        const startDate = new Date();
        startDate.setFullYear(startDate.getFullYear() - 2);
        return supabase
          .from('mv_financials_simple')
          .select('ticker, period_end, period_type, revenue, ebitda, net_income')
          .in('ticker', ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'META'])
          .eq('period_type', 'quarterly')
          .gte('period_end', startDate.toISOString().split('T')[0])
          .order('period_end', { ascending: true });
      }
    },
    {
      name: 'LTM Metrics Query (10 companies)',
      query: async () => {
        return supabase
          .from('v_ltm_metrics_simple')
          .select('*')
          .in('ticker', ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'META', 'NVDA', 'TSLA', 'TSM', 'JPM', 'BRK.B']);
      }
    },
    {
      name: 'Market Data Query (2 companies, 1 year daily)',
      query: async () => {
        const startDate = new Date();
        startDate.setFullYear(startDate.getFullYear() - 1);
        return supabase
          .from('market_data')
          .select('ticker, date, close, volume, market_cap')
          .in('ticker', ['AAPL', 'MSFT'])
          .gte('date', startDate.toISOString().split('T')[0])
          .order('date', { ascending: false })
          .limit(500);
      }
    },
    {
      name: 'Segment Data Query (1 company, 3 years)',
      query: async () => {
        const startDate = new Date();
        startDate.setFullYear(startDate.getFullYear() - 3);
        return supabase
          .from('segment_data')
          .select('*, companies!inner(ticker)')
          .eq('companies.ticker', 'AAPL')
          .gte('period_end', startDate.toISOString().split('T')[0])
          .order('period_end', { ascending: true });
      }
    },
    {
      name: 'Complex Join Query (Financial + Market Data)',
      query: async () => {
        return supabase
          .from('v_ltm_metrics_with_ratios')
          .select('*')
          .in('ticker', ['AAPL', 'MSFT', 'GOOGL'])
          .order('market_cap', { ascending: false });
      }
    }
  ];

  const results = [];
  
  // Run each query 3 times and average
  for (const test of testQueries) {
    console.log(`\n📊 Testing: ${test.name}`);
    console.log('-'.repeat(60));
    
    const times = [];
    let recordCount = 0;
    let error = null;
    
    for (let i = 0; i < 3; i++) {
      const start = Date.now();
      try {
        const { data, error: queryError } = await test.query();
        const elapsed = Date.now() - start;
        
        if (queryError) {
          error = queryError;
          break;
        }
        
        times.push(elapsed);
        recordCount = data?.length || 0;
        
        console.log(`  Run ${i + 1}: ${elapsed}ms`);
      } catch (e) {
        error = e;
        break;
      }
    }
    
    if (error) {
      console.log(`  ❌ Error: ${error.message}`);
      results.push({
        query: test.name,
        status: 'ERROR',
        error: error.message
      });
    } else {
      const avgTime = times.reduce((a, b) => a + b, 0) / times.length;
      const minTime = Math.min(...times);
      const maxTime = Math.max(...times);
      
      console.log(`  📈 Records: ${recordCount}`);
      console.log(`  ⏱️  Average: ${avgTime.toFixed(0)}ms`);
      console.log(`  🔻 Min: ${minTime}ms, Max: ${maxTime}ms`);
      
      results.push({
        query: test.name,
        avgTime: avgTime.toFixed(0),
        minTime,
        maxTime,
        recordCount,
        status: avgTime < 150 ? 'GOOD' : avgTime < 300 ? 'OK' : 'SLOW'
      });
    }
  }
  
  // Generate optimization report
  console.log('\n\n📋 OPTIMIZATION RECOMMENDATIONS');
  console.log('='.repeat(80));
  
  const slowQueries = results.filter(r => r.status === 'SLOW' || r.status === 'OK');
  
  if (slowQueries.length > 0) {
    console.log('\n🚨 SLOW QUERIES DETECTED:\n');
    
    slowQueries.forEach(q => {
      console.log(`❗ ${q.query}`);
      console.log(`   Average time: ${q.avgTime}ms (Target: <150ms)`);
      console.log(`   Records returned: ${q.recordCount}`);
      console.log('');
    });
    
    console.log('\n💡 RECOMMENDED OPTIMIZATIONS:\n');
    
    // Check specific patterns
    const hasHistoricalQuery = results.some(r => r.query.includes('Historical'));
    const hasMarketDataQuery = results.some(r => r.query.includes('Market Data'));
    const hasJoinQuery = results.some(r => r.query.includes('Complex Join'));
    
    if (hasHistoricalQuery) {
      console.log('1. HISTORICAL DATA OPTIMIZATION:');
      console.log('   - Create composite index: (ticker, period_type, period_end DESC)');
      console.log('   - Consider partitioning mv_financials_simple by year');
      console.log('   - Add covering indexes for commonly queried columns\n');
    }
    
    if (hasMarketDataQuery) {
      console.log('2. MARKET DATA OPTIMIZATION:');
      console.log('   - Partition market_data table by date range');
      console.log('   - Create index: (ticker, date DESC) INCLUDE (close, volume, market_cap)');
      console.log('   - Consider data aggregation for older data\n');
    }
    
    if (hasJoinQuery) {
      console.log('3. JOIN OPTIMIZATION:');
      console.log('   - Pre-compute complex joins in materialized views');
      console.log('   - Add indexes on foreign key columns');
      console.log('   - Consider denormalization for frequently accessed data\n');
    }
    
    console.log('4. GENERAL OPTIMIZATIONS:');
    console.log('   - Enable query result caching at application level');
    console.log('   - Use connection pooling for better resource utilization');
    console.log('   - Consider read replicas for heavy read workloads');
    console.log('   - Implement pagination for large result sets\n');
  } else {
    console.log('✅ All queries performing within target range (<150ms)');
  }
  
  // Generate SQL for recommended indexes
  console.log('\n📝 RECOMMENDED INDEX CREATION SQL:');
  console.log('='.repeat(80));
  console.log(`
-- Performance indexes for mv_financials_simple
CREATE INDEX CONCURRENTLY idx_mv_financials_composite 
ON mv_financials_simple(ticker, period_type, period_end DESC)
WHERE ticker IS NOT NULL;

-- Performance index for market_data
CREATE INDEX CONCURRENTLY idx_market_data_composite 
ON market_data(ticker, date DESC) 
INCLUDE (close, volume, market_cap)
WHERE ticker IS NOT NULL;

-- Index for segment_data joins
CREATE INDEX CONCURRENTLY idx_segment_data_company 
ON segment_data(company_id, period_end DESC);

-- Partial indexes for common filters
CREATE INDEX CONCURRENTLY idx_mv_financials_quarterly 
ON mv_financials_simple(ticker, period_end DESC)
WHERE period_type = 'quarterly';

CREATE INDEX CONCURRENTLY idx_mv_financials_annual 
ON mv_financials_simple(ticker, period_end DESC)
WHERE period_type = 'annual';

-- Analyze tables for query planner
ANALYZE mv_financials_simple;
ANALYZE market_data;
ANALYZE segment_data;
ANALYZE companies;
  `);
  
  // Table size analysis
  console.log('\n📊 TABLE SIZE ANALYSIS:');
  console.log('='.repeat(80));
  
  try {
    // Check table sizes
    const { data: tableStats } = await supabase.rpc('get_table_stats').execute();
    if (tableStats) {
      console.log('Large tables that may benefit from partitioning:');
      tableStats.forEach(stat => {
        if (stat.row_count > 1000000) {
          console.log(`- ${stat.table_name}: ${(stat.row_count / 1000000).toFixed(1)}M rows`);
        }
      });
    }
  } catch (e) {
    console.log('Could not retrieve table statistics');
  }
  
  return results;
}

// Run the analysis
if (require.main === module) {
  analyzeQueryPerformance()
    .then(() => {
      console.log('\n✅ Analysis complete');
      process.exit(0);
    })
    .catch(err => {
      console.error('❌ Error:', err);
      process.exit(1);
    });
}

module.exports = { analyzeQueryPerformance };











