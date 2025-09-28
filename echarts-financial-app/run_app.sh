#!/bin/bash

echo "Starting ECharts Financial Analytics Dashboard..."
echo "============================================="

# Check if node_modules exists
if [ ! -d "node_modules" ]; then
    echo "Installing dependencies..."
    npm install
fi

# Set environment variables if not already set
export SUPABASE_URL=${SUPABASE_URL:-"https://oszqfdvozfojbvunerdw.supabase.co"}
export SUPABASE_ANON_KEY=${SUPABASE_ANON_KEY:-"eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"}
export PORT=${PORT:-3001}

echo ""
echo "Starting server on port $PORT..."
echo ""
echo "Available features:"
echo "- Peer Comparison Charts"
echo "- Historical Trends Analysis"
echo "- Scatter Plot Analysis"
echo "- Advanced Analytics (Correlation Matrix, Segment Analysis, etc.)"
echo "- Database Stress Testing"
echo ""
echo "Open your browser at: http://localhost:$PORT"
echo ""

# Start the server
node server.js
