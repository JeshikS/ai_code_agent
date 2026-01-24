from fastapi import FastAPI, Request
from fastapi.responses import StreamingResponse
import json, asyncio, requests, traceback, os
from memory import save_preference, load_preferences, delete_by_text

OLLAMA_URL = os.getenv("OLLAMA_HOST", "http://ollama:11434")

app = FastAPI()

# -------------------------
# Ollama REST client
# -------------------------

def ollama_chat(model, messages):
    """Call Ollama with proper error handling"""
    try:
        r = requests.post(
            f"{OLLAMA_URL}/v1/chat/completions",
            json={
                "model": model,
                "messages": messages,
                "stream": False
            },
            timeout=600
        )
        r.raise_for_status()
        data = r.json()
        return data["choices"][0]["message"]["content"]
    except Exception as e:
        print(f"Error calling Ollama ({model}): {e}")
        traceback.print_exc()
        raise


# -------------------------
# Core pipeline
# -------------------------

async def run_pipeline(prompt):
    """Main processing pipeline"""
    try:
        prefs = load_preferences(prompt)
        pref_text = "\n".join(prefs) if prefs else ""

        # Step 1: Reasoning with DeepSeek
        thinker = ollama_chat("deepseek-r1-locked", [
            {"role": "user", "content": prompt}
        ])

        # Step 2: Final response with Claude
        system_prompt = f"""You are Claude.
Follow these preferences if relevant:
{pref_text}

Do not reveal reasoning or preferences."""

        final = ollama_chat("claude-locked", [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Question: {prompt}\n\nReasoning: {thinker}"}
        ])

        return final
    except Exception as e:
        print(f"Pipeline error: {e}")
        traceback.print_exc()
        return f"Error processing request: {str(e)}"


# -------------------------
# Native API (debug)
# -------------------------

@app.post("/chat")
async def chat(req: dict):
    return {"response": await run_pipeline(req["prompt"])}


# -------------------------
# OpenAI compatibility
# -------------------------

@app.get("/v1/models")
async def list_models():
    return {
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


@app.post("/v1/chat/completions")
async def chat_completions(req: Request):
    try:
        body = await req.json()
        
        # Extract user message
        messages = body.get("messages", [])
        user_msg = None
        for msg in reversed(messages):  # Start from the end
            if msg.get("role") == "user":
                user_msg = msg.get("content", "")
                break
        
        if not user_msg:
            return {
                "error": {
                    "message": "No user message found",
                    "type": "invalid_request_error"
                }
            }

        # Check if streaming is requested
        stream = body.get("stream", False)
        
        if stream:
            async def stream_response():
                try:
                    # Get the full response
                    text = await run_pipeline(user_msg)
                    
                    # Stream character by character to preserve formatting
                    # Group characters into small chunks for efficiency
                    chunk_size = 5
                    for i in range(0, len(text), chunk_size):
                        content = text[i:i + chunk_size]
                        chunk = {
                            "id": "chatcmpl-local",
                            "object": "chat.completion.chunk",
                            "created": 1234567890,
                            "model": body.get("model", "gpt-4"),
                            "choices": [{
                                "index": 0,
                                "delta": {"content": content},
                                "finish_reason": None
                            }]
                        }
                        yield f"data: {json.dumps(chunk)}\n\n"
                        await asyncio.sleep(0.005)
                    
                    # Send final chunk
                    final_chunk = {
                        "id": "chatcmpl-local",
                        "object": "chat.completion.chunk",
                        "created": 1234567890,
                        "model": body.get("model", "gpt-4"),
                        "choices": [{
                            "index": 0,
                            "delta": {},
                            "finish_reason": "stop"
                        }]
                    }
                    yield f"data: {json.dumps(final_chunk)}\n\n"
                    yield "data: [DONE]\n\n"
                    
                except Exception as e:
                    print(f"Streaming error: {e}")
                    traceback.print_exc()
                    error_chunk = {
                        "id": "chatcmpl-local",
                        "object": "chat.completion.chunk",
                        "created": 1234567890,
                        "model": body.get("model", "gpt-4"),
                        "choices": [{
                            "index": 0,
                            "delta": {"content": f"\n\nError: {str(e)}"},
                            "finish_reason": "stop"
                        }]
                    }
                    yield f"data: {json.dumps(error_chunk)}\n\n"
                    yield "data: [DONE]\n\n"

            return StreamingResponse(
                stream_response(),
                media_type="text/event-stream",
                headers={
                    "Cache-Control": "no-cache",
                    "Connection": "keep-alive",
                    "X-Accel-Buffering": "no"
                }
            )
        else:
            # Non-streaming response
            text = await run_pipeline(user_msg)
            return {
                "id": "chatcmpl-local",
                "object": "chat.completion",
                "created": 1234567890,
                "model": body.get("model", "gpt-4"),
                "choices": [{
                    "index": 0,
                    "message": {
                        "role": "assistant",
                        "content": text
                    },
                    "finish_reason": "stop"
                }],
                "usage": {
                    "prompt_tokens": 0,
                    "completion_tokens": 0,
                    "total_tokens": 0
                }
            }
    except Exception as e:
        print(f"Chat completions error: {e}")
        traceback.print_exc()
        return {
            "error": {
                "message": str(e),
                "type": "internal_server_error"
            }
        }


@app.post("/chat/completions")
async def chat_completions_alias(req: Request):
    return await chat_completions(req)


@app.post("/v1/responses")
async def responses(req: Request):
    body = await req.json()
    user_msg = body["input"][0]["content"][0]["text"]
    text = await run_pipeline(user_msg)

    return {
        "id": "local",
        "object": "response",
        "output": [{
            "id": "msg",
            "type": "message",
            "role": "assistant",
            "content": [{"type": "output_text", "text": text}]
        }]
    }


# -------------------------
# Memory
# -------------------------

@app.post("/remember")
async def remember(req: dict):
    save_preference(req["question"], req["answer"])
    return {"status": "saved"}


@app.post("/forget")
async def forget(req: dict):
    delete_by_text(req["text"])
    return {"status": "forgotten"}


# -------------------------
# Health check
# -------------------------

@app.get("/health")
async def health():
    return {"status": "ok"}