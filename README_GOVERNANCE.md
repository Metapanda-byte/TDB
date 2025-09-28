# 🛡️ TDB Governance System - Universal Usage Guide

## 🎯 The Problem This Solves

When working across different environments (Claude, Cursor, VS Code, Terminal), you need:
- **Data Discovery**: Know where segment data lives without searching
- **Automatic Tracking**: ETL runs tracked without manual logging
- **Context Preservation**: Critical IDs always available
- **Enforcement**: Can't forget to update catalog

## 🚀 Quick Start for ANY Environment

### Option 1: Python Scripts (Works Everywhere)

```python
# At the top of ANY Python script in Cursor, VS Code, etc.
from tdb_context import get_context, get_aapl_id, discover, get_supabase

# This automatically:
# ✅ Loads governance config
# ✅ Checks catalog freshness
# ✅ Provides discovery functions
# ✅ Makes critical IDs available

# Use it:
aapl_id = get_aapl_id()  # Always available
segment_info = discover("segment revenue")  # Finds table instantly
supabase = get_supabase()  # Configured client
```

### Option 2: Claude Sessions

```python
# First thing in Claude session
import os
os.chdir('/Users/gabrielblehaut/Desktop/TDB')
exec(open('.claude_session_init.py').read())

# This runs full governance checks and creates context
```

### Option 3: Cursor with Auto-Context

```python
# In Cursor, add to .cursorrules or workspace settings:
"""
Always import tdb_context at start of Python scripts in TDB folder.
Check data_catalog table before searching for data.
Use get_aapl_id() instead of hardcoding company IDs.
"""
```

## 📊 Universal Data Discovery

Instead of searching through tables:

```python
# ❌ WRONG - Searching blindly
for table in ['table1', 'table2', 'table3']:
    try:
        data = supabase.table(table).select('*')...
        
# ✅ RIGHT - Use discovery
from tdb_context import discover

result = discover("segment revenue")
# Returns: {'table': 'segment_data', 'key_field': 'company_id', ...}
```

## 🔄 Automatic ETL Tracking

```python
from tdb_context import get_context
ctx = get_context()

@ctx.track_etl('my_pipeline')
def run_etl():
    # Your ETL code
    pass

# Automatically tracks in etl_run_history
```

## 🗂️ Environment Files

The system uses these files (all environments read them):

1. **`.env.governance`** - Configuration and IDs
2. **`CLAUDE.md`** - Human-readable documentation  
3. **`.current_session.json`** - Session context
4. **`data_catalog` table** - Source of truth

## 🎯 Critical Information Always Available

```python
from tdb_context import get_context
ctx = get_context()

# These work in ANY environment:
ctx.config['AAPL_COMPANY_ID']  # '2a3912e3-9752-4b2b-8a7d-c48232a71bad'
ctx.config['SEGMENT_DATA_TABLE']  # 'segment_data'
ctx.config['TABLE_DAILY']  # 'company_financials_analytics_daily'
ctx.config['TABLE_WEEKLY']  # 'company_financials_analytics_weekly'
```

## 🔍 Cursor-Specific Setup

### Add to Cursor Settings (`.cursor/settings.json`):

```json
{
  "python.autoComplete.extraPaths": [
    "/Users/gabrielblehaut/Desktop/TDB"
  ],
  "python.analysis.extraPaths": [
    "/Users/gabrielblehaut/Desktop/TDB"
  ],
  "terminal.integrated.env.osx": {
    "TDB_PATH": "/Users/gabrielblehaut/Desktop/TDB"
  }
}
```

### Add to Cursor Rules (`.cursorrules`):

```
When working in TDB project:
1. Always check data_catalog table before searching for data
2. Import tdb_context at the start of Python scripts
3. Use discover() function to find table locations
4. Track ETL runs with @track_etl decorator
5. AAPL company_id is in get_aapl_id()
6. Segment data requires company_id not ticker
```

## 🧪 Test Governance in Any Environment

```bash
# Terminal
python3 tdb_context.py

# Python/Cursor/VS Code
from tdb_context import get_context
ctx = get_context()
print(ctx.initialize())

# Should show:
# ✅ Catalog status
# ✅ Critical IDs loaded
# ✅ Any governance issues
```

## 📝 When Adding New Data (Any Environment)

```python
from tdb_context import get_context
from data_catalog_manager import DataCatalogManager

ctx = get_context()
manager = DataCatalogManager()

# 1. Check if exists
existing = discover("your data type")

# 2. After creating table
manager.update_catalog('new_table', auto_discover=True)

# 3. The context will automatically know about it next time
```

## 🚨 Troubleshooting

### "Can't find segment data"
```python
from tdb_context import discover
result = discover("segment")
print(result)  # Shows exact table and how to query
```

### "Don't know AAPL company_id"
```python
from tdb_context import get_aapl_id
aapl_id = get_aapl_id()  # Always returns the ID
```

### "Catalog is stale"
```python
# Run from any environment
import subprocess
subprocess.run(['python3', '10_data_catalog_manager.py'])
```

## ✅ Success Indicators

You're using governance correctly when:
- Never searching for table locations
- Never hardcoding company IDs
- ETL runs appear in etl_run_history automatically
- Can answer "where is X data?" instantly
- New team members can discover everything

## 🔑 The Magic Line

**Just remember this one import:**

```python
from tdb_context import get_context, get_aapl_id, discover, get_supabase
```

This works in:
- ✅ Claude
- ✅ Cursor
- ✅ VS Code
- ✅ Terminal
- ✅ Jupyter
- ✅ Any Python environment

---

**The goal**: You should NEVER have to search for where data lives. The catalog knows, and the context provides it instantly in any environment.