#!/bin/bash

echo "🚀 Starting AS/RS Integration System"
echo "===================================="

# Check if Python is available
if ! command -v python &> /dev/null; then
    echo "❌ Python not found. Please install Python to run AS/RS controller."
    exit 1
fi

# Check if Node.js is available
if ! command -v node &> /dev/null; then
    echo "❌ Node.js not found. Please install Node.js to run the backend server."
    exit 1
fi

echo "✅ Prerequisites check passed"
echo ""

# Function to cleanup background processes
cleanup() {
    echo ""
    echo "🛑 Shutting down services..."
    if [[ $ASRS_PID ]]; then
        kill $ASRS_PID 2>/dev/null
        echo "   AS/RS Controller stopped"
    fi
    if [[ $BACKEND_PID ]]; then
        kill $BACKEND_PID 2>/dev/null
        echo "   Backend server stopped"
    fi
    echo "👋 Goodbye!"
    exit 0
}

# Set up signal handlers for cleanup
trap cleanup SIGINT SIGTERM

echo "🐍 Starting AS/RS Network Controller..."
python asrs_network_control.py &
ASRS_PID=$!

# Give AS/RS controller time to start
sleep 2

echo "🟢 AS/RS Controller started (PID: $ASRS_PID)"
echo ""

echo "🚀 Starting Backend Server..."
cd backend
npm start &
BACKEND_PID=$!

# Give backend time to start
sleep 3

echo "🟢 Backend Server started (PID: $BACKEND_PID)"
echo ""

echo "📋 System Status:"
echo "   AS/RS Controller: Running on port 8888"
echo "   Backend Server: Running on port 5000"
echo "   Frontend: Access via http://localhost:5173"
echo ""

echo "🧪 Testing AS/RS Integration..."
echo ""

# Test AS/RS connection
echo "Testing AS/RS connection..."
curl -s -X POST http://localhost:5000/api/subcompartments/test-asrs \
  -H "Content-Type: application/json" \
  -d '{"command":"A1"}' | python -m json.tool

echo ""
echo "🎯 Integration system is running!"
echo ""
echo "📖 Usage Examples:"
echo "   Storage:   curl -X POST localhost:5000/api/subcompartments/test-asrs -H 'Content-Type: application/json' -d '{\"command\":\"A1S\"}'"
echo "   Retrieval: curl -X POST localhost:5000/api/subcompartments/test-asrs -H 'Content-Type: application/json' -d '{\"command\":\"B2\"}'"
echo ""
echo "Press Ctrl+C to stop all services"

# Wait for background processes
wait
