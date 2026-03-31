"""
PPIO LLM 代理服务
把 Demo 页的请求转发给 PPIO API（包括 pa/ 前缀的内部模型如 Claude）
"""
import os
import httpx
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 允许 Novita 域名跨域
    allow_methods=["POST", "GET"],
    allow_headers=["*"],
)

PPIO_API_KEY = os.environ.get("PPIO_API_KEY", "sk_lWCui0zR5AOouq4NTeGL9MqifAzQ4Sr5F4PqPHaGQTo")
PPIO_BASE = "https://api.ppinfra.com/v3/openai"

# 允许的模型白名单（防滥用）
ALLOWED_MODELS = {
    "pa/claude-sonnet-4-6",
    "pa/claude-haiku-4-5-20251001",
    "moonshotai/kimi-k2.5",
    "moonshotai/kimi-k2-instruct",
    "deepseek/deepseek-v3-0324",
    "deepseek/deepseek-v3.1",
    "zai-org/glm-5",
    "zai-org/glm-4.5",
    "qwen/qwen3-235b-a22b-fp8",
    "qwen/qwen3-32b-fp8",
}

@app.post("/proxy/chat")
async def proxy_chat(request: Request):
    body = await request.json()
    model = body.get("model", "")

    if model not in ALLOWED_MODELS:
        raise HTTPException(status_code=400, detail=f"Model not allowed: {model}")

    async def stream():
        async with httpx.AsyncClient(timeout=120) as client:
            async with client.stream(
                "POST",
                f"{PPIO_BASE}/chat/completions",
                headers={
                    "Authorization": f"Bearer {PPIO_API_KEY}",
                    "Content-Type": "application/json",
                },
                json=body,
            ) as resp:
                async for chunk in resp.aiter_bytes():
                    yield chunk

    return StreamingResponse(stream(), media_type="text/event-stream")

@app.get("/health")
async def health():
    return {"ok": True}
