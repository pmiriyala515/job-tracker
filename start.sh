#!/bin/bash

# Ensure we are in the directory containing the script
cd "$(dirname "$0")" || exit 1

# Function to cleanup background processes on exit
cleanup() {
    echo "Stopping servers..."
    kill $(jobs -p) 2>/dev/null
    exit
}

# Trap Ctrl+C (SIGINT) and background termination (SIGTERM) to run cleanup
trap cleanup SIGINT SIGTERM

echo "🚀 Starting Job Application Portal..."

# Start Backend
echo "Starting Backend (Port 8000)..."
python3 -m uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload &

# Start Frontend
echo "Starting Frontend (Port 5173)..."
cd portal && npm run dev -- --host &

# Wait for both processes
wait
