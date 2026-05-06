#!/bin/bash
# =================================================================
# AI Invoice Auditor - Service Startup Script
# =================================================================
# This script starts both the Mock ERP API (FastAPI) and 
# Streamlit UI in the background.
#
# Usage: ./start_services.sh [start|stop|restart|status]
# =================================================================

PROJECT_DIR="/home/labuser/Desktop/capstone_group17/AI Invoice Auditor Additional"
ERP_LOG="/tmp/erp_api.log"
STREAMLIT_LOG="/tmp/streamlit.log"
ERP_PORT=8000
STREAMLIT_PORT=8501

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to start ERP API
start_erp() {
    echo -e "${YELLOW}Starting Mock ERP API...${NC}"
    
    # Check if already running
    ERP_PIDS=$(pgrep -f "uvicorn mock_erp.app:app")
    if [ ! -z "$ERP_PIDS" ]; then
        echo -e "${GREEN}ERP API already running (PIDs: $ERP_PIDS)${NC}"
        echo -e "   URL: http://localhost:$ERP_PORT"
        echo -e "   Docs: http://localhost:$ERP_PORT/docs"
        return 0
    fi
    
    # Check if port is in use by something else
    if lsof -i :$ERP_PORT > /dev/null 2>&1; then
        echo -e "${RED}Port $ERP_PORT is already in use by another process${NC}"
        echo -e "   Run: lsof -i :$ERP_PORT to see what's using it"
        return 1
    fi
    
    cd "$PROJECT_DIR"
    nohup python -m uvicorn mock_erp.app:app --host 0.0.0.0 --port $ERP_PORT > "$ERP_LOG" 2>&1 &
    ERP_PID=$!
    sleep 2
    
    if ps -p $ERP_PID > /dev/null; then
        echo -e "${GREEN}ERP API started (PID: $ERP_PID)${NC}"
        echo -e "   URL: http://localhost:$ERP_PORT"
        echo -e "   Docs: http://localhost:$ERP_PORT/docs"
        echo -e "   Log: $ERP_LOG"
        return 0
    else
        echo -e "${RED}Failed to start ERP API${NC}"
        echo -e "   Check log: $ERP_LOG"
        return 1
    fi
}

# Function to start Streamlit
start_streamlit() {
    echo -e "${YELLOW}Starting Streamlit UI...${NC}"
    
    # Check if already running
    STREAMLIT_PIDS=$(pgrep -f "streamlit run ui/streamlit_app.py")
    if [ ! -z "$STREAMLIT_PIDS" ]; then
        echo -e "${GREEN}Streamlit UI already running (PIDs: $STREAMLIT_PIDS)${NC}"
        echo -e "   URL: http://localhost:$STREAMLIT_PORT"
        return 0
    fi
    
    # Check if port is in use by something else
    if lsof -i :$STREAMLIT_PORT > /dev/null 2>&1; then
        echo -e "${RED}Port $STREAMLIT_PORT is already in use by another process${NC}"
        echo -e "   Run: lsof -i :$STREAMLIT_PORT to see what's using it"
        return 1
    fi
    
    cd "$PROJECT_DIR"
    nohup streamlit run ui/streamlit_app.py --server.port $STREAMLIT_PORT --server.headless true > "$STREAMLIT_LOG" 2>&1 &
    STREAMLIT_PID=$!
    sleep 3
    
    if ps -p $STREAMLIT_PID > /dev/null; then
        echo -e "${GREEN}Streamlit UI started (PID: $STREAMLIT_PID)${NC}"
        echo -e "   URL: http://localhost:$STREAMLIT_PORT"
        echo -e "   Log: $STREAMLIT_LOG"
        return 0
    else
        echo -e "${RED}Failed to start Streamlit${NC}"
        echo -e "   Check log: $STREAMLIT_LOG"
        return 1
    fi
}

# Function to clean session data
clean_session_data() {
    echo -e "${YELLOW}Cleaning session data...${NC}"
    
    cd "$PROJECT_DIR"
    
    # Clean vector database (session-specific data)
    VECTOR_DB_PATH="./data/vector_db"
    if [ -d "$VECTOR_DB_PATH" ]; then
        echo "  - Clearing vector database..."
        rm -rf "$VECTOR_DB_PATH"/*
        echo -e "    ${GREEN}✓ Vector database cleared${NC}"
    fi
    
    # Clean output reports (session-specific data)
    REPORTS_PATH="./outputs/reports"
    if [ -d "$REPORTS_PATH" ]; then
        echo "  - Clearing reports..."
        find "$REPORTS_PATH" -type f ! -name '.gitkeep' -delete 2>/dev/null
        echo -e "    ${GREEN}✓ Reports cleared${NC}"
    fi
    
    # Clean feedback data (session-specific data)
    FEEDBACK_PATH="./outputs/feedback"
    if [ -d "$FEEDBACK_PATH" ]; then
        echo "  - Clearing feedback data..."
        find "$FEEDBACK_PATH" -type f ! -name '.gitkeep' -delete 2>/dev/null
        echo -e "    ${GREEN}✓ Feedback data cleared${NC}"
    fi
    
    echo -e "${GREEN}Session data cleaned (logs preserved)${NC}"
}

# Function to stop services
stop_services() {
    echo -e "${YELLOW}Stopping services...${NC}"
    
    # Stop ERP API
    ERP_PIDS=$(pgrep -f "uvicorn mock_erp.app:app")
    if [ ! -z "$ERP_PIDS" ]; then
        echo "Stopping ERP API (PIDs: $ERP_PIDS)"
        kill -9 $ERP_PIDS 2>/dev/null
        echo -e "${GREEN}ERP API stopped${NC}"
    else
        echo -e "${YELLOW}⚠️  ERP API not running${NC}"
    fi
    
    # Stop Streamlit
    STREAMLIT_PIDS=$(pgrep -f "streamlit run")
    if [ ! -z "$STREAMLIT_PIDS" ]; then
        echo "Stopping Streamlit (PIDs: $STREAMLIT_PIDS)"
        kill -9 $STREAMLIT_PIDS 2>/dev/null
        echo -e "${GREEN}Streamlit stopped${NC}"
    else
        echo -e "${YELLOW}⚠️  Streamlit not running${NC}"
    fi
    
    echo ""
    # Clean session data after stopping services
    clean_session_data
}

# Function to check status
check_status() {
    echo -e "${YELLOW}Checking service status...${NC}"
    echo ""
    
    # Check ERP API
    ERP_PIDS=$(pgrep -f "uvicorn mock_erp.app:app")
    if [ ! -z "$ERP_PIDS" ]; then
        echo -e "${GREEN}ERP API: Running (PIDs: $ERP_PIDS)${NC}"
        echo -e "   URL: http://localhost:$ERP_PORT"
        # Test health endpoint
        HTTP_CODE=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:$ERP_PORT/health 2>/dev/null)
        if [ "$HTTP_CODE" = "200" ]; then
            echo -e "   Health: ${GREEN}OK${NC}"
        else
            echo -e "   Health: ${RED}Failed (HTTP $HTTP_CODE)${NC}"
        fi
    else
        echo -e "${RED}ERP API: Not running${NC}"
    fi
    
    echo ""
    
    # Check Streamlit
    STREAMLIT_PIDS=$(pgrep -f "streamlit run")
    if [ ! -z "$STREAMLIT_PIDS" ]; then
        echo -e "${GREEN}Streamlit: Running (PIDs: $STREAMLIT_PIDS)${NC}"
        echo -e "   URL: http://localhost:$STREAMLIT_PORT"
        # Test health endpoint
        HTTP_CODE=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:$STREAMLIT_PORT/_stcore/health 2>/dev/null)
        if [ "$HTTP_CODE" = "200" ]; then
            echo -e "   Health: ${GREEN}OK${NC}"
        else
            echo -e "   Health: ${YELLOW}Starting...${NC}"
        fi
    else
        echo -e "${RED}Streamlit: Not running${NC}"
    fi
    
    echo ""
    echo -e "${YELLOW}Logs:${NC}"
    echo -e "   ERP API: $ERP_LOG"
    echo -e "   Streamlit: $STREAMLIT_LOG"
}

# Function to view logs
view_logs() {
    SERVICE=$1
    LINES=${2:-50}
    
    if [ "$SERVICE" = "erp" ]; then
        echo -e "${YELLOW}=== ERP API Log (last $LINES lines) ===${NC}"
        tail -n $LINES "$ERP_LOG"
    elif [ "$SERVICE" = "streamlit" ]; then
        echo -e "${YELLOW}=== Streamlit Log (last $LINES lines) ===${NC}"
        tail -n $LINES "$STREAMLIT_LOG"
    elif [ "$SERVICE" = "all" ]; then
        echo -e "${YELLOW}=== ERP API Log (last $LINES lines) ===${NC}"
        tail -n $LINES "$ERP_LOG"
        echo ""
        echo -e "${YELLOW}=== Streamlit Log (last $LINES lines) ===${NC}"
        tail -n $LINES "$STREAMLIT_LOG"
    else
        echo -e "${RED}Invalid service. Use: erp, streamlit, or all${NC}"
    fi
}

# Main script logic
case "$1" in
    start)
        echo -e "${GREEN}========================================${NC}"
        echo -e "${GREEN}  AI Invoice Auditor - Starting Services${NC}"
        echo -e "${GREEN}========================================${NC}"
        echo ""
        
        # Clear Python cache
        echo -e "${YELLOW}Clearing Python cache...${NC}"
        cd "$PROJECT_DIR"
        find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null
        find . -name "*.pyc" -delete 2>/dev/null
        echo -e "${GREEN}Cache cleared${NC}"
        echo ""
        
        start_erp
        echo ""
        start_streamlit
        echo ""
        echo -e "${GREEN}========================================${NC}"
        echo -e "${GREEN}  All services started!${NC}"
        echo -e "${GREEN}========================================${NC}"
        echo ""
        echo -e "Access the application:"
        echo -e "  Dashboard: ${GREEN}http://localhost:$STREAMLIT_PORT${NC}"
        echo -e "  ERP API: ${GREEN}http://localhost:$ERP_PORT/docs${NC}"
        echo ""
        echo -e "To check status: ${YELLOW}./start_services.sh status${NC}"
        echo -e "To view logs: ${YELLOW}./start_services.sh logs all${NC}"
        echo -e "To stop: ${YELLOW}./start_services.sh stop${NC}"
        ;;
        
    stop)
        echo -e "${RED}========================================${NC}"
        echo -e "${RED}  AI Invoice Auditor - Stopping Services${NC}"
        echo -e "${RED}========================================${NC}"
        echo ""
        stop_services
        echo ""
        echo -e "${GREEN}All services stopped and session data cleaned${NC}"
        echo -e "${YELLOW}Note: Logs are preserved in ./logs/${NC}"
        ;;
        
    restart)
        echo -e "${YELLOW}========================================${NC}"
        echo -e "${YELLOW}  AI Invoice Auditor - Restarting Services${NC}"
        echo -e "${YELLOW}========================================${NC}"
        echo ""
        stop_services
        echo ""
        sleep 2
        
        # Clear Python cache
        echo -e "${YELLOW}Clearing Python cache...${NC}"
        cd "$PROJECT_DIR"
        find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null
        find . -name "*.pyc" -delete 2>/dev/null
        echo -e "${GREEN}Cache cleared${NC}"
        echo ""
        
        start_erp
        echo ""
        start_streamlit
        echo ""
        echo -e "${GREEN}All services restarted with fresh session${NC}"
        ;;
        
    status)
        check_status
        ;;
        
    logs)
        SERVICE=${2:-all}
        LINES=${3:-50}
        view_logs "$SERVICE" "$LINES"
        ;;
        
    *)
        echo "Usage: $0 {start|stop|restart|status|logs}"
        echo ""
        echo "Commands:"
        echo "  start    - Start ERP API and Streamlit UI"
        echo "  stop     - Stop all services"
        echo "  restart  - Restart all services"
        echo "  status   - Check service status"
        echo "  logs     - View logs"
        echo ""
        echo "Examples:"
        echo "  $0 start"
        echo "  $0 status"
        echo "  $0 logs erp 100"
        echo "  $0 logs streamlit 50"
        echo "  $0 logs all"
        echo "  $0 stop"
        exit 1
        ;;
esac
