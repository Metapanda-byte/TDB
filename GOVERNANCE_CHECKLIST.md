# 🛡️ TDB Data Governance Checklist

## 🚀 Session Start (EVERY Claude Session)

```bash
# Run this FIRST in every session
python3 .claude_session_init.py
```
This will:
- ✅ Check catalog freshness
- ✅ Verify ETL run history  
- ✅ Load critical IDs (AAPL company_id, etc.)
- ✅ Create session context file
- ✅ Flag any governance issues

## 📝 When Adding New Data

### 1. Before Creating Table
```python
# Check if similar data exists
from data_catalog_manager import DataCatalogManager
manager = DataCatalogManager()
existing = manager.discover_data("your data type")
```

### 2. After Creating Table
```sql
-- Add to catalog immediately
INSERT INTO data_catalog (table_name, data_type, description) 
VALUES ('new_table', 'type', 'description');
```

```python
# Or auto-catalog
python3 10_data_catalog_manager.py
```

### 3. Document Columns
```sql
INSERT INTO column_metadata (table_name, column_name, description)
VALUES ('new_table', 'new_column', 'What this column means');
```

### 4. Add Lineage
```sql
INSERT INTO data_lineage (pipeline_name, source_table, destination_table, transformation_logic)
VALUES ('your_etl', 'source', 'new_table', 'How data transforms');
```

### 5. Update CLAUDE.md
```bash
# Add new table info to CLAUDE.md
echo "Table: new_table - Description" >> CLAUDE.md
```

## 🔄 When Running ETLs

### Option 1: Use Wrapped ETLs (Automatic)
```python
# Use the governance-wrapped versions
python3 etl_with_governance.py
```

### Option 2: Manual Tracking
```python
from data_governance_enforcer import GovernanceEnforcer
enforcer = GovernanceEnforcer()

@enforcer.track_etl_run('your_pipeline')
def your_etl():
    # Your ETL code
    pass
```

## 📅 Weekly Maintenance

```bash
# Run every Monday
python3 11_data_governance_enforcer.py

# If issues found, fix with:
python3 10_data_catalog_manager.py
```

## 🔍 Quick Governance Check

```bash
# Check compliance anytime
python3 -c "
from data_governance_enforcer import GovernanceEnforcer
enforcer = GovernanceEnforcer()
result = enforcer.enforce_weekly_maintenance()
print('✅ Compliant' if result['compliant'] else '❌ Issues found')
for issue in result['issues']:
    print(f'  - {issue}')
"
```

## 🎯 Data Discovery Pattern

Instead of searching randomly:
```python
# RIGHT WAY - Use catalog
from supabase import create_client
supabase = create_client(URL, KEY)

# Find where data lives
catalog = supabase.table('data_catalog').select('*').eq('data_type', 'segment').execute()
table_name = catalog.data[0]['table_name']  # Now you know exactly where

# WRONG WAY - Guessing
# Don't search through multiple tables trying to find data
```

## 🚨 Enforcement Mechanisms

### 1. **Session Initialization** (`.claude_session_init.py`)
- Runs checks at session start
- Creates context file
- Flags stale data

### 2. **ETL Decorators** (`@enforcer.track_etl_run`)
- Auto-tracks every run
- Updates catalog stats
- Logs to etl_run_history

### 3. **Catalog Requirements** (`@enforcer.require_catalog_entry`)
- Blocks operations on uncataloged tables
- Forces documentation

### 4. **Git Pre-commit Hook** (optional)
```python
# Install hook to check before commits
from data_governance_enforcer import create_governance_pre_commit_hook
create_governance_pre_commit_hook()
```

## 📊 Monitoring Queries

```sql
-- Check catalog freshness
SELECT table_name, last_updated, 
       DATE_PART('day', NOW() - last_updated) as days_old
FROM data_catalog
WHERE DATE_PART('day', NOW() - last_updated) > 7;

-- Recent ETL runs
SELECT pipeline_name, start_time, status, execution_time_seconds
FROM etl_run_history
ORDER BY start_time DESC
LIMIT 10;

-- Undocumented columns
SELECT c.table_name, c.column_name
FROM information_schema.columns c
LEFT JOIN column_metadata cm 
  ON c.table_name = cm.table_name 
  AND c.column_name = cm.column_name
WHERE cm.column_name IS NULL
  AND c.table_schema = 'public';
```

## 🔑 Critical Information (Always Available)

```python
# These are stored in catalog and always discoverable:
AAPL_COMPANY_ID = '2a3912e3-9752-4b2b-8a7d-c48232a71bad'
SEGMENT_DATA_TABLE = 'segment_data'  # Requires company_id not ticker
DAILY_TABLE = 'company_financials_analytics_daily'  # <1Y queries
WEEKLY_TABLE = 'company_financials_analytics_weekly'  # 2-5Y queries  
MONTHLY_TABLE = 'company_financials_analytics_monthly'  # 5Y+ queries
```

## ✅ Success Indicators

You're following governance when:
1. `data_catalog` has entries for all tables
2. `etl_run_history` shows recent runs
3. No tables are >7 days stale in catalog
4. CLAUDE.md matches current schema
5. New data additions have lineage records

## ❌ Red Flags

Fix immediately if:
1. "Table not in catalog" errors
2. No ETL runs in past week
3. Can't find where data lives
4. Adding data without documentation
5. CLAUDE.md is >14 days old

---

**Remember**: The catalog is your single source of truth. When in doubt:
```python
python3 10_data_catalog_manager.py  # Refresh everything
```