#!/bin/bash

echo "Starting AI Router..."

# Wait for Ollama to be ready
echo "Waiting for Ollama to start..."
until curl -s http://ollama:11434/api/tags > /dev/null 2>&1; do
    echo "Waiting for Ollama..."
    sleep 2
done

echo "Ollama is ready!"

# Check if models are loaded
echo "Checking for required models..."

MODELS=$(curl -s http://ollama:11434/api/tags)

if ! echo "$MODELS" | grep -q "deepseek-r1-locked"; then
    echo "WARNING: deepseek-r1-locked model not found!"
    echo "Please run: docker exec ollama ollama pull deepseek-r1-locked"
fi

if ! echo "$MODELS" | grep -q "claude-locked"; then
    echo "WARNING: claude-locked model not found!"
    echo "Please run: docker exec ollama ollama pull claude-locked"
fi

echo "Starting router service..."
exec uvicorn router:app --host 0.0.0.0 --port 11435 --log-level debug
