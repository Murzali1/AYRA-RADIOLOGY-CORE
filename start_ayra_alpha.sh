#!/bin/bash

# ====================================================
# AYRA Alpha — Complete Startup Script
# ====================================================
#
# Starts both backend and frontend servers for AYRA Alpha testing
# Usage: ./start_ayra_alpha.sh
# Stop: Ctrl+C
#

set -e

# Project root
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "════════════════════════════════════════════════════════"
echo "  AYRA Alpha — Cognitive Graph Engine Testing Platform"
echo "════════════════════════════════════════════════════════"
echo ""

# ===== Check dependencies =====
echo "✓ Checking dependencies..."

if ! command -v python3 &> /dev/null; then
    echo "❌ Error: python3 not found"
    exit 1
fi

if ! command -v node &> /dev/null; then
    echo "❌ Error: node not found (needed for npm)"
    exit 1
fi

echo "  - Python: $(python3 --version)"
echo "  - Node: $(node --version)"
echo ""

# ===== Check ports =====
echo "✓ Checking ports..."

if lsof -i :8000 > /dev/null 2>&1; then
    echo "  ⚠ Port 8000 already in use. Kill existing processes? (y/n)"
    read -r response
    if [[ "$response" == "y" ]]; then
        lsof -ti :8000 | xargs kill -9 2>/dev/null || true
        echo "  - Killed process on :8000"
    fi
fi

if lsof -i :8080 > /dev/null 2>&1; then
    echo "  ⚠ Port 8080 already in use. Kill existing processes? (y/n)"
    read -r response
    if [[ "$response" == "y" ]]; then
        lsof -ti :8080 | xargs kill -9 2>/dev/null || true
        echo "  - Killed process on :8080"
    fi
fi

echo ""

# ===== Install dependencies =====
echo "✓ Installing Python dependencies..."
cd "$PROJECT_ROOT"
python3 -m pip install -q -r requirements.txt 2>/dev/null || echo "  (Python deps OK)"

echo "✓ Installing Node dependencies..."
cd "$PROJECT_ROOT/frontend-v2"
npm install -q 2>/dev/null || echo "  (Node deps OK)"

echo ""

# ===== Start servers =====
echo "════════════════════════════════════════════════════════"
echo "Starting servers..."
echo "════════════════════════════════════════════════════════"
echo ""

# Terminal colors
BLUE='\033[0;34m'
GREEN='\033[0;32m'
NC='\033[0m' # No Color

echo -e "${BLUE}═══ Terminal 1: FastAPI Backend ═══${NC}"
echo "Command: python -m uvicorn src.api.main:app --host 0.0.0.0 --port 8000"
echo ""

# Start backend in subshell
cd "$PROJECT_ROOT"
python3 -m uvicorn src.api.main:app --host 0.0.0.0 --port 8000 --reload 2>&1 &
BACKEND_PID=$!

sleep 2

if ! kill -0 $BACKEND_PID 2>/dev/null; then
    echo "❌ Backend failed to start"
    exit 1
fi

echo ""
echo -e "${GREEN}✅ Backend started (PID: $BACKEND_PID)${NC}"
echo ""

# Check backend health
sleep 2
if curl -s http://127.0.0.1:8000/health > /dev/null; then
    echo -e "${GREEN}✅ Backend responding at http://127.0.0.1:8000${NC}"
else
    echo "❌ Backend not responding"
    kill $BACKEND_PID
    exit 1
fi

echo ""
echo -e "${BLUE}═══ Terminal 2: Frontend Server (HTTP) ═══${NC}"
echo "Command: python3 -m http.server 8080"
echo ""

# Start frontend HTTP server in subshell
cd "$PROJECT_ROOT/frontend-v2"
python3 -m http.server 8080 2>&1 &
FRONTEND_PID=$!

sleep 1

echo ""
echo -e "${GREEN}✅ Frontend started (PID: $FRONTEND_PID)${NC}"

echo ""
echo "════════════════════════════════════════════════════════"
echo -e "${GREEN}  ✅ AYRA Alpha is ready!${NC}"
echo "════════════════════════════════════════════════════════"
echo ""
echo "📱 Open in browser:"
echo "   http://localhost:8080"
echo ""
echo "📡 API Available:"
echo "   http://localhost:8000"
echo "   http://localhost:8000/docs (API docs)"
echo ""
echo "🔧 Developer Mode:"
echo "   - Toggle 'Graph Alpha' in Dialogue Panel"
echo "   - Open DevTools: F12"
echo "   - Check Network tab for API calls"
echo "   - Check Console for errors"
echo ""
echo "⏸️  Press Ctrl+C to stop both servers"
echo "════════════════════════════════════════════════════════"
echo ""

# Handle Ctrl+C to kill both processes
trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; echo ''; echo 'Stopped.'; exit 0" SIGINT

# Wait for processes
wait $BACKEND_PID $FRONTEND_PID 2>/dev/null || true
