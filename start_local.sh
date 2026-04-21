#!/bin/bash

# Data Processing Web System - Local Development Startup Script
# This script sets up and starts all services locally (without Docker)

set -e

echo "🚀 Starting Data Processing Web System (Local Development)"
echo ""

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check for required tools
echo "📋 Checking dependencies..."
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}❌ Python 3 is not installed${NC}"
    exit 1
fi

if ! command -v redis-cli &> /dev/null && ! command -v redis-server &> /dev/null; then
    echo -e "${YELLOW}⚠️  Redis is not installed. You'll need to start Redis separately or use Docker.${NC}"
    echo "   Install Redis:"
    echo "   - macOS: brew install redis"
    echo "   - Ubuntu: sudo apt-get install redis-server"
    echo "   - Or use Docker: docker run -d -p 6379:6379 redis:7"
fi

echo -e "${GREEN}✓ Dependencies found${NC}"
echo ""

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
    echo -e "${GREEN}✓ Virtual environment created${NC}"
fi

# Activate virtual environment
echo "🔧 Activating virtual environment..."
source venv/bin/activate

# Install dependencies
echo "📥 Installing Python dependencies..."
pip install -q -r requirements.txt
echo -e "${GREEN}✓ Dependencies installed${NC}"
echo ""

# Initialize database
echo "🗄️  Initializing database..."
python init_db.py
echo -e "${GREEN}✓ Database initialized${NC}"
echo ""

# Check Redis
echo "🔍 Checking Redis..."
if redis-cli ping &> /dev/null; then
    echo -e "${GREEN}✓ Redis is running and accessible${NC}"
else
    echo -e "${YELLOW}⚠️  Redis is not running. Make sure to start it separately!${NC}"
    echo "   In another terminal, run: redis-server"
fi
echo ""

# Display startup instructions
echo -e "${GREEN}════════════════════════════════════════════════════${NC}"
echo "🎉 Ready to start! Open 2-3 new terminal windows:"
echo ""
echo "Terminal 1 - API Server:"
echo "  cd \"$PWD\""
echo "  source venv/bin/activate"
echo "  python -m uvicorn app.main:app --reload"
echo ""
echo "Terminal 2 - Celery Worker:"
echo "  cd \"$PWD\""
echo "  source venv/bin/activate"
echo "  python -m workers.run"
echo ""
echo "Terminal 3 - Redis (if not already running):"
echo "  redis-server"
echo ""
echo "Then open your browser to: http://localhost:8000/static/index.html"
echo -e "${GREEN}════════════════════════════════════════════════════${NC}"
echo ""

# Optionally start services in background
read -p "Start all services in background? (y/n) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo "Starting services..."
    
    # Start Redis in background if not running
    if ! redis-cli ping &> /dev/null; then
        echo -e "${YELLOW}Starting Redis...${NC}"
        redis-server --daemonize yes &
        sleep 2
    fi
    
    # Start Celery worker in background
    echo -e "${YELLOW}Starting Celery worker...${NC}"
    python -m workers.run > celery.log 2>&1 &
    CELERY_PID=$!
    sleep 2
    
    # Start API server in background
    echo -e "${YELLOW}Starting API server...${NC}"
    python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 > api.log 2>&1 &
    API_PID=$!
    sleep 3
    
    echo -e "${GREEN}✓ All services started!${NC}"
    echo ""
    echo "🌐 API: http://localhost:8000"
    echo "📊 Docs: http://localhost:8000/docs"
    echo "🎨 UI: http://localhost:8000/static/index.html"
    echo ""
    echo "Logs:"
    echo "  API: tail -f api.log"
    echo "  Celery: tail -f celery.log"
    echo ""
    echo "To stop all services: pkill -f 'uvicorn\\|workers.run\\|redis-server'"
fi
