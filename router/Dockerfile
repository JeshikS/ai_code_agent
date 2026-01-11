FROM python:3.11-slim

WORKDIR /app
COPY . .

RUN pip install fastapi uvicorn chromadb ollama

EXPOSE 11435
CMD ["uvicorn", "router:app", "--host", "0.0.0.0", "--port", "11435"]