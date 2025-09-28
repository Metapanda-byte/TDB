# Supabase MCP Setup Guide
## Complete Configuration for Direct SQL Execution

The Supabase MCP server requires specific authentication tokens. Here's how to set it up properly:

---

## 🔑 **STEP 1: Get Supabase Access Token**

### Option A: Personal Access Token (Recommended)
1. Go to https://supabase.com/dashboard/account/tokens
2. Click **Generate new token**
3. Give it a descriptive name like "TDB MCP Access"
4. Copy the generated token

### Option B: Service Role Key (Alternative)
1. Go to your Supabase project: https://oszqfdvozfojbvunerdw.supabase.co
2. Navigate to **Settings** → **API**
3. Copy the **service_role** key (not anon key)

---

## 🔧 **STEP 2: Configure MCP Server**

### Update the configuration file:
```bash
# Edit the MCP config file
nano ~/.config/warp/mcp_config.json
```

### Add your token to the configuration:
```json
{
  "mcpServers": {
    "supabase": {
      "command": "npx",
      "args": ["@supabase/mcp-server-supabase"],
      "env": {
        "SUPABASE_URL": "https://oszqfdvozfojbvunerdw.supabase.co",
        "SUPABASE_ACCESS_TOKEN": "sbp_your_access_token_here",
        "SUPABASE_SERVICE_ROLE_KEY": "your_service_role_key_here"
      }
    }
  }
}
```

---

## 🧪 **STEP 3: Test MCP Server**

### Test the connection:
```bash
cd /tmp
echo '{"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}}' | \
  SUPABASE_URL="https://oszqfdvozfojbvunerdw.supabase.co" \
  SUPABASE_ACCESS_TOKEN="your_token_here" \
  npx @supabase/mcp-server-supabase
```

### Expected output:
```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    "tools": [
      {
        "name": "supabase_query",
        "description": "Execute SQL queries on Supabase database"
      },
      {
        "name": "supabase_insert",
        "description": "Insert data into Supabase tables"
      }
    ]
  }
}
```

---

## 🚀 **STEP 4: Enable in Warp**

### For Warp to recognize the MCP server, you may need to:

1. **Restart Warp** after creating the configuration
2. **Check Warp Settings** for MCP server configuration
3. **Verify the config path** is correct for your Warp installation

### Alternative config locations to try:
```bash
# Option 1: Warp-specific config
mkdir -p ~/.warp/mcp
cp ~/.config/warp/mcp_config.json ~/.warp/mcp/config.json

# Option 2: Global MCP config
mkdir -p ~/.mcp
cp ~/.config/warp/mcp_config.json ~/.mcp/config.json
```

---

## ⚡ **STEP 5: Test SQL Execution**

Once MCP is configured, I should be able to execute SQL directly through the MCP protocol:

### Example SQL execution:
```sql
-- Create indexes
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_analytics_ticker_date 
ON company_financials_analytics_daily(ticker, date DESC);

-- Create views
CREATE OR REPLACE VIEW v_ltm_metrics_simple AS
SELECT ...;

-- Test queries
SELECT COUNT(*) FROM v_ltm_metrics_simple;
```

---

## 🔧 **ALTERNATIVE: Direct Implementation**

If MCP setup is complex, we can also:

1. **Use the SQL script directly** in Supabase Dashboard
2. **Run Python scripts** with improved error handling
3. **Execute via Supabase CLI** if available

### Quick SQL execution via Supabase CLI:
```bash
# Install Supabase CLI (if not already installed)
npm install -g supabase

# Login to Supabase
supabase login

# Execute SQL file
supabase db push --file phase1_immediate_fixes.sql
```

---

## 🎯 **NEXT STEPS**

After MCP is configured:

1. ✅ **Test MCP connection** works properly
2. 🚀 **Execute Phase 1 optimizations** via MCP
3. 📊 **Run performance tests** to validate improvements
4. ⚡ **Continue with Phase 2** schema standardization

**The MCP setup will give us the most control and best integration with Warp's AI capabilities!**

---

## 🆘 **TROUBLESHOOTING**

### Common Issues:

**"Access token required"**
- Make sure you have a valid Supabase Personal Access Token
- Check the token is set in the environment variables

**"Cannot find config file"**
- Verify config file location matches Warp's expectations
- Try alternative config paths listed above

**"MCP server not found"**
- Restart Warp after configuration
- Verify the NPM package is installed globally

**"Permission denied"**
- Use service_role key instead of anon key
- Check your Supabase project permissions
