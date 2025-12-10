#!/bin/bash

# Simple test script
echo "Running tests..."

# Check if app starts
timeout 10 python3 input.py &
PID=$!
sleep 5
if kill -0 $PID 2>/dev/null; then
    echo "App started successfully"
    kill $PID
    exit 0
else
    echo "App failed to start"
    exit 1
fi