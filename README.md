# Local AI Coder

A self-hosted AI coding assistant that combines DeepSeek's reasoning with Claude-quality responses, running entirely on your local machine. No API keys, no cloud dependencies, complete privacy.

## 🌟 Features

- **Dual-Model Pipeline**: Uses DeepSeek for reasoning and a Claude-compatible model for final responses
- **Persistent Memory**: Remembers your preferences and coding patterns across sessions
- **OpenAI Compatible**: Works seamlessly with Continue.dev and other OpenAI-compatible tools
- **Privacy First**: All processing happens locally on your machine
- **Docker-Based**: Easy setup with Docker Compose
- **GPU & CPU Support**: Optimized configurations for both GPU and CPU-only systems

## 🚀 Quick Start

### Prerequisites

- Docker and Docker Compose
- 8GB+ RAM recommended (4GB minimum)
- Optional: NVIDIA GPU with drivers installed

### Installation

1. Clone the repository:
```bash
git clone https://github.com/yourusername/local-ai-coder.git
cd local-ai-coder
```

2. Start the services:
```bash
# For GPU systems
docker-compose -f docker-compose.yml -f docker-compose.gpu.yml up -d

# For CPU-only systems
docker-compose -f docker-compose.yml -f docker-compose.cpu.yml up -d
```

3. Pull the AI models:
```bash
# Pull base models
docker exec ollama ollama pull deepseek-r1:1.5b
docker exec ollama ollama pull qwen2.5:3b

# Tag them for use
docker exec ollama ollama tag deepseek-r1:1.5b deepseek-r1-locked
docker exec ollama ollama tag qwen2.5:3b claude-locked
```

4. Verify it's running:
```bash
curl http://localhost:11435/v1/models
```

## 🔧 Configure Your IDE

### Continue.dev Setup

Add this to your Continue configuration (`~/.continue/config.json`):

```json
{
  "models": [
    {
      "title": "Local AI Coder",
      "provider": "openai",
      "model": "gpt-4",
      "apiBase": "http://localhost:11435/v1",
      "apiKey": "none"
    }
  ]
}
```

### Other IDEs

The service provides an OpenAI-compatible endpoint at `http://localhost:11435/v1` that works with:
- Cursor
- VS Code extensions
- JetBrains AI Assistant
- Any tool supporting OpenAI API format

## 💾 Memory & Preferences

Save your coding preferences to improve future responses:

```bash
# Remember a preference
curl -X POST http://localhost:11435/remember \
  -H "Content-Type: application/json" \
  -d '{"question": "code style", "answer": "use tabs not spaces"}'

# Forget a preference
curl -X POST http://localhost:11435/forget \
  -H "Content-Type: application/json" \
  -d '{"text": "When the user asks: '\''code style'\'', reply with: '\''use tabs not spaces'\''"}'
```

## 📊 System Requirements

### Minimum
- 4GB RAM
- 2 CPU cores
- 10GB disk space

### Recommended
- 8GB+ RAM
- 4+ CPU cores
- NVIDIA GPU with 4GB+ VRAM
- 20GB disk space for models

## 🎯 Architecture

```
┌─────────────┐
│  Continue   │
│   VS Code   │
└──────┬──────┘
       │
       ▼
┌─────────────────────────────────┐
│  AI Router (Port 11435)         │
│  ┌──────────────────────────┐   │
│  │  1. Load Preferences     │   │
│  │  2. DeepSeek Reasoning   │   │
│  │  3. Claude Response      │   │
│  └──────────────────────────┘   │
└───────────┬─────────────────────┘
            │
            ▼
    ┌──────────────┐
    │   Ollama     │
    │ (Port 11434) │
    └──────────────┘
```

## 🛠️ Troubleshooting

### Router can't connect to Ollama
```bash
# Check if Ollama is running
docker ps | grep ollama

# Test Ollama directly
curl http://localhost:11434/api/tags

# Restart services
docker-compose restart
```

### Models not found
```bash
# List available models
docker exec ollama ollama list

# Pull and tag models
docker exec ollama ollama pull deepseek-r1:1.5b
docker exec ollama ollama tag deepseek-r1:1.5b deepseek-r1-locked
```

### Out of memory errors
```bash
# Use smaller models
docker exec ollama ollama pull qwen2.5:0.5b
docker exec ollama ollama tag qwen2.5:0.5b claude-locked
```

## 📝 Development

See [DEV-README.md](DEV-README.md) for technical details, API documentation, and development guidelines.

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## 📄 License

MIT License - see LICENSE file for details

## 🙏 Acknowledgments

- [Ollama](https://ollama.ai/) for local LLM serving
- [DeepSeek](https://www.deepseek.com/) for reasoning models
- [Anthropic](https://www.anthropic.com/) for Claude inspiration
- [Continue.dev](https://continue.dev/) for IDE integration

## ⚠️ Disclaimer

This project is not affiliated with Anthropic, OpenAI, or DeepSeek. Model names are used for compatibility purposes only.