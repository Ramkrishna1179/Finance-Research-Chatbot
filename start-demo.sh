#!/bin/bash

echo "Starting Finance Research Chatbot Demo"
echo "======================================"

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "Docker is not running. Please start Docker first."
    exit 1
fi

# Check if .env files exist
if [ ! -f "backend/.env" ]; then
    echo "Backend .env file not found. Please copy backend/env.example to backend/.env"
    exit 1
fi

if [ ! -f "agent/.env" ]; then
    echo "Agent .env file not found. Please copy agent/env.example to agent/.env"
    exit 1
fi

if [ ! -f "frontend/.env" ]; then
    echo "Frontend .env file not found. Please copy frontend/env.example to frontend/.env"
    exit 1
fi

echo "Environment files found"

# Start services with Docker Compose
echo "Starting services with Docker Compose..."
docker-compose up --build -d

# Wait for services to be ready
echo "Waiting for services to start..."
sleep 30

# Check service health
echo "Checking service health..."

# Check backend
if curl -s http://localhost:3001/ > /dev/null; then
    echo "Backend is running on http://localhost:3001"
else
    echo "Backend is not responding"
fi

# Check agent
if curl -s http://localhost:8000/health > /dev/null; then
    echo "Agent is running on http://localhost:8000"
else
    echo "Agent is not responding"
fi

# Check frontend
if curl -s http://localhost:3000/ > /dev/null; then
    echo "Frontend is running on http://localhost:3000"
else
    echo "Frontend is not responding"
fi

echo ""
echo "Demo is ready"
echo "============="
echo "Frontend: http://localhost:3000"
echo "Backend:  http://localhost:3001"
echo "Agent:    http://localhost:8000"
echo ""
echo "Demo Instructions:"
echo "1. Open http://localhost:3000 in your browser"
echo "2. Register a new account"
echo "3. Create a thread for 'Banking Sector Analysis'"
echo "4. Ask: 'What are the top 5 banks in India by market capitalization?'"
echo "5. Watch the real-time streaming response"
echo "6. Check the research sources and export the report"
echo ""
echo "To stop the demo, run: docker-compose down"
echo ""
