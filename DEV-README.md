# Developer Documentation

Technical documentation for Local AI Coder development and deployment.

## Architecture Overview

### Component Breakdown

```
┌────────────────────────────────────────────────────────────┐
│                     Docker Network                          │
│                                                             │
│  ┌──────────────────────┐        ┌───────────────────────┐ │
│  │   Ollama Container   │        │  Router Container     │ │
│  │                      │        │                       │ │
│  │  • DeepSeek R1       │◄───────┤  FastAPI Server       │ │
│  │  • Qwen2.5/Claude    │        │  • Request Handler    │ │
│  │  • Model Management  │        │  • Stream Processor   │ │
│  │                      │        │  • Memory Manager     │ │
│  │  Port: 11434         │        │                       │ │
│  └──────────────────────┘        │  Port: 11435          │ │
│                                  │                       │ │
│                                  │  ┌─────────────────┐  │ │
│                                  │  │  ChromaDB       │  │ │
│                                  │  │  Preferences    │  │ │
│                                  │  └─────────────────┘  │ │
│                                  └───────────────────────┘ │
└────────────────────────────────────────────────────────────┘
                                   ▲
                                   │
                        OpenAI Compatible API
                                   │
                            ┌──────┴──────┐
                            │   Client    │
                            │ (Continue)  │
                            └─────────────┘
```

## Project Structure

```
local-ai-coder/
├── docker-compose.yml          # Base configuration
├── docker-compose.cpu.yml      # CPU-only overrides
├── docker-compose.gpu.yml      # GPU configuration
├── router/
│   ├── Dockerfile             # Router container build
│   ├── router.py              # Main FastAPI application
│   ├── memory.py              # ChromaDB preference storage
│   └── startup.sh             # Container initialization script
├── README.md                  # User documentation
└── DEV-README.md             # This file
```

## API Endpoints

### Chat Completions (OpenAI Compatible)

**POST** `/v1/chat/completions`

Standard OpenAI chat completion endpoint with streaming support.

**Request:**
```json
{
  "model": "gpt-4",
  "messages": [
    {"role": "user", "content": "Write a Python function"}
  ],
  "stream": true
}
```

**Response (Streaming):**
```
data: {"id":"chatcmpl-local","object":"chat.completion.chunk","created":1234567890,"model":"gpt-4","choices":[{"index":0,"delta":{"content":"Here"},"finish_reason":null}]}

data: {"id":"chatcmpl-local","object":"chat.completion.chunk","created":1234567890,"model":"gpt-4","choices":[{"index":0,"delta":{"content":" is"},"finish_reason":null}]}

data: {"id":"chatcmpl-local","object":"chat.completion.chunk","created":1234567890,"model":"gpt-4","choices":[{"index":0,"delta":{},"finish_reason":"stop"}]}

data: [DONE]
```

### Model List

**GET** `/v1/models`

Returns available models.

**Response:**
```json
{
  "object": "list",
  "data": [
    {
      "id": "gpt-4",
      "object": "model",
      "owned_by": "local",
      "created": 1234567890
    }
  ]
}
```

### Memory Management

**POST** `/remember`

Save a preference for future responses.

**Request:**
```json
{
  "question": "coding style",
  "answer": "use TypeScript strict mode"
}
```

**Response:**
```json
{
  "status": "saved"
}
```

**POST** `/forget`

Remove a saved preference.

**Request:**
```json
{
  "text": "When the user asks: 'coding style', reply with: 'use TypeScript strict mode'"
}
```

**Response:**
```json
{
  "status": "forgotten"
}
```

### Health Check

**GET** `/health`

Simple health check endpoint.

**Response:**
```json
{
  "status": "ok"
}
```

## Processing Pipeline

### Request Flow

1. **Request Reception**
   - FastAPI receives OpenAI-formatted request
   - Extracts user message from messages array
   - Determines streaming vs non-streaming

2. **Preference Loading**
   - Query ChromaDB with user message
   - Retrieve top 5 relevant preferences
   - Format as context for models

3. **DeepSeek Reasoning**
   - Call Ollama with `deepseek-r1-locked` model
   - Get reasoning/thinking process
   - Extract key insights

4. **Claude Response Generation**
   - Build system prompt with preferences
   - Include DeepSeek's reasoning
   - Call Ollama with `claude-locked` model
   - Generate final response

5. **Response Streaming**
   - Stream in 5-character chunks
   - Preserve formatting (newlines, indentation)
   - Send proper OpenAI-format chunks
   - Close with `[DONE]` marker

### Code Flow

```python
# Simplified pipeline
async def run_pipeline(prompt):
    # 1. Load relevant preferences
    prefs = load_preferences(prompt)
    
    # 2. Get reasoning from DeepSeek
    reasoning = ollama_chat("deepseek-r1-locked", [
        {"role": "user", "content": prompt}
    ])
    
    # 3. Generate response with Claude model
    response = ollama_chat("claude-locked", [
        {"role": "system", "content": f"Preferences: {prefs}"},
        {"role": "user", "content": f"Q: {prompt}\nReasoning: {reasoning}"}
    ])
    
    return response
```

## Configuration

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `OLLAMA_HOST` | `http://ollama:11434` | Ollama server URL |

### Docker Compose Overrides

**GPU Support** (`docker-compose.gpu.yml`):
```yaml
services:
  ollama:
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: all
              capabilities: [gpu]
```

**CPU Only** (`docker-compose.cpu.yml`):
```yaml
services:
  ollama:
    environment:
      - OLLAMA_NO_GPU=1
```

## Development Setup

### Local Development (without Docker)

1. **Install Ollama:**
```bash
curl -fsSL https://ollama.ai/install.sh | sh
```

2. **Pull models:**
```bash
ollama pull deepseek-r1:1.5b
ollama pull qwen2.5:3b
ollama tag deepseek-r1:1.5b deepseek-r1-locked
ollama tag qwen2.5:3b claude-locked
```

3. **Install Python dependencies:**
```bash
cd router
pip install fastapi uvicorn chromadb requests
```

4. **Run the server:**
```bash
export OLLAMA_HOST=http://localhost:11434
uvicorn router:app --reload --port 11435
```

### Testing

**Test basic chat:**
```bash
curl -X POST http://localhost:11435/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "gpt-4",
    "messages": [{"role": "user", "content": "Hello"}],
    "stream": false
  }'
```

**Test streaming:**
```bash
curl -X POST http://localhost:11435/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "gpt-4",
    "messages": [{"role": "user", "content": "Count to 10"}],
    "stream": true
  }'
```

**Test memory:**
```bash
# Save preference
curl -X POST http://localhost:11435/remember \
  -H "Content-Type: application/json" \
  -d '{"question": "test", "answer": "response"}'

# Verify storage
docker exec ai-router python3 -c "from memory import load_preferences; print(load_preferences('test'))"
```

## Model Selection

### Recommended Models

| Use Case | DeepSeek Model | Claude Model | Total VRAM |
|----------|---------------|--------------|------------|
| GPU (8GB+) | `deepseek-r1:7b` | `qwen2.5:7b` | ~8GB |
| GPU (4GB) | `deepseek-r1:1.5b` | `qwen2.5:3b` | ~4GB |
| CPU Only | `deepseek-r1:1.5b` | `qwen2.5:0.5b` | N/A (RAM) |

### Changing Models

Edit `router.py`:
```python
def run_pipeline(prompt):
    # Change these model names
    thinker = ollama_chat("your-reasoning-model", [...])
    final = ollama_chat("your-response-model", [...])
```

Then pull and tag:
```bash
docker exec ollama ollama pull your-model
docker exec ollama ollama tag your-model your-reasoning-model
```

## Performance Tuning

### Streaming Chunk Size

Adjust in `router.py`:
```python
# Smaller chunks = smoother streaming, more overhead
chunk_size = 5  # characters per chunk

# Larger chunks = faster, choppier
chunk_size = 20
```

### Preference Search

Modify number of retrieved preferences in `memory.py`:
```python
def load_preferences(query):
    r = prefs.query(query_texts=[query], n_results=5)  # Adjust n_results
    return r["documents"][0] if r["documents"] else []
```

### Timeout Configuration

Adjust Ollama request timeout in `router.py`:
```python
r = requests.post(
    f"{OLLAMA_URL}/v1/chat/completions",
    json={...},
    timeout=600  # Increase for slower systems
)
```

## Debugging

### Enable Verbose Logging

```bash
# In docker-compose.yml
services:
  router:
    command: uvicorn router:app --host 0.0.0.0 --port 11435 --log-level debug
```

### Check Container Logs

```bash
# Router logs
docker logs -f ai-router

# Ollama logs
docker logs -f ollama

# Both
docker-compose logs -f
```

### Network Debugging

```bash
# Test DNS resolution
docker exec ai-router ping ollama

# Test HTTP connectivity
docker exec ai-router curl http://ollama:11434/api/tags

# Check network
docker network inspect local-ai-coder_ai-network
```

### ChromaDB Inspection

```bash
# Enter router container
docker exec -it ai-router bash

# Check stored preferences
python3 -c "
from memory import prefs
print(prefs.peek())
print(prefs.count())
"
```

## Common Issues

### "Premature close" errors
- **Cause**: Streaming chunks not formatted correctly
- **Fix**: Ensure proper SSE format with `\n\n` after each chunk

### Models not found
- **Cause**: Model names don't match or not tagged
- **Fix**: Use `ollama list` and `ollama tag` to verify/create

### Out of memory
- **Cause**: Models too large for available RAM/VRAM
- **Fix**: Switch to smaller models (0.5b, 1.5b variants)

### Router can't connect to Ollama
- **Cause**: Docker networking misconfiguration
- **Fix**: Verify both containers on same network, check DNS resolution

## Production Deployment

### Security Considerations

1. **No authentication by default** - Add auth middleware if exposing publicly
2. **No rate limiting** - Implement if needed for multi-user scenarios
3. **Docker socket exposure** - Never bind Docker socket into containers

### Scaling

**Horizontal scaling** (multiple router instances):
```yaml
services:
  router:
    deploy:
      replicas: 3
    # Add load balancer (nginx, traefik)
```

**Vertical scaling** (better hardware):
- More VRAM → larger models
- More CPU cores → faster CPU inference
- More RAM → handle more concurrent requests

## Contributing

### Code Style

- Follow PEP 8 for Python code
- Use type hints where appropriate
- Add docstrings to functions
- Keep functions focused and small

### Testing Changes

1. Test with CPU config
2. Test with GPU config  
3. Test streaming and non-streaming
4. Test memory save/load
5. Verify OpenAI compatibility

### Pull Request Process

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit PR with clear description

## License

MIT License - See LICENSE file for details.