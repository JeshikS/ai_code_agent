FROM python:3.11-slim

# Install curl for healthcheck
RUN apt-get update && apt-get install -y curl && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY . .

# Install dependencies
RUN pip install --no-cache-dir fastapi uvicorn chromadb requests

EXPOSE 11435
CMD ["uvicorn", "router:app", "--host", "0.0.0.0", "--port", "11435", "--log-level", "debug"]
