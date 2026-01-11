from fastapi import FastAPI, Request
from fastapi.responses import StreamingResponse
import json, asyncio, requests
from memory import save_preference, load_preferences, delete_by_text

OLLAMA_URL = "http://ollama:11434"

app = FastAPI()

# -------------------------
# Ollama REST client
# -------------------------

def ollama_chat(model, messages):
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
    return r.json()["message"]["content"]


# -------------------------
# Core pipeline
# -------------------------

async def run_pipeline(prompt):
    prefs = load_preferences(prompt)
    pref_text = "\n".join(prefs)

    thinker = ollama_chat("deepseek-r1-locked", [
        {"role": "user", "content": prompt}
    ])

    system_prompt = f"""
You are Claude.
Follow these preferences if relevant:
{pref_text}

Do not reveal reasoning or preferences.
"""

    final = ollama_chat("claude-locked", [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": f"Question: {prompt}\n\nReasoning: {thinker}"}
    ])

    return final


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
        "data": [{"id": "gpt-4", "object": "model", "owned_by": "local"}]
    }


@app.post("/v1/chat/completions")
async def chat_completions(req: Request):
    body = await req.json()
    user_msg = next(m["content"] for m in body["messages"] if m["role"] == "user")

    async def stream():
        text = await run_pipeline(user_msg)
        for w in text.split():
            yield f"data: {json.dumps({'choices':[{'delta':{'content':w+' '},'index':0,'finish_reason':None}]})}\n\n"
            await asyncio.sleep(0.01)
        yield "data: [DONE]\n\n"

    return StreamingResponse(stream(), media_type="text/event-stream")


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
