import os
import json
import secrets
from datetime import datetime
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Depends, Security
from fastapi.security import APIKeyHeader
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn
import httpx
from motor.motor_asyncio import AsyncIOMotorClient

# Load config từ .env
load_dotenv()

API_HOST = os.getenv("API_HOST", "0.0.0.0")
API_PORT = int(os.getenv("API_PORT", 9000))
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434/api/chat")
DEFAULT_MODEL = os.getenv("DEFAULT_MODEL", "gemma:2b")
ENVIRONMENT = os.getenv("ENVIRONMENT", "production")
MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
DB_NAME = os.getenv("DB_NAME", "vincode_ai")

app = FastAPI(
    title="Vincode AI Gateway",
    description="""
Giao diện Lập trình Ứng dụng (API) chính thức của **Vincode Hệ thống**.
Hệ thống này cung cấp một API tương thích 100% với chuẩn OpenAI, 
cho phép bạn kết nối trực tiếp với **Local LLM model** cực kỳ mượt mà.

### Tính năng chính yếu:
- Cấp quyền bảo mật (`Bearer Token`) qua `/api/generate-key`.
- Tương thích OpenAI Format trên Endpoint `/v1/chat/completions`.
- Hỗ trợ Event Streams (SSE) trả lời từng chữ giống hệt luồng ChatGPT.
    """,
    version="2.0.0",
    contact={
        "name": "Vincode Support Team",
        "url": "https://vincode.vn",
    },
)

# Setup MongoDB
client = AsyncIOMotorClient(MONGODB_URI)
db = client[DB_NAME]
keys_collection = db["api_keys"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

API_KEY_NAME = "Authorization"
api_key_header = APIKeyHeader(name=API_KEY_NAME, auto_error=False)

async def verify_api_key(api_key: str = Security(api_key_header)):
    if not api_key:
        raise HTTPException(status_code=401, detail="Vui lòng cung cấp API Key qua Header Authorization (Bearer {KEY})")
    
    clean_key = api_key.replace("Bearer ", "")
    
    # Kiểm tra trong MongoDB
    key_exists = await keys_collection.find_one({"key": clean_key, "status": "active"})
    
    if not key_exists:
        raise HTTPException(status_code=401, detail="API Key không hợp lệ hoặc đã bị vô hiệu hóa.")
    
    return clean_key

app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/", response_class=HTMLResponse)
async def read_root():
    with open("static/index.html", "r", encoding="utf-8") as f:
        return f.read()

@app.get("/api/info")
async def get_system_info():
    """Lấy thông tin hệ thống cho Frontend"""
    return {
        "model": DEFAULT_MODEL,
        "ollama_layer": OLLAMA_URL,
        "environment": ENVIRONMENT,
        "database": "MongoDB Async",
        "author": "Vincode"
    }

@app.post("/api/generate-key")
async def generate_key():
    """Tạo mới một khóa API"""
    new_key = f"vincode-{secrets.token_hex(16)}"
    
    new_doc = {
        "key": new_key,
        "created_at": datetime.utcnow(),
        "status": "active",
        "requests_count": 0
    }
    
    await keys_collection.insert_one(new_doc)
    
    return {
        "api_key": new_key, 
        "message": "API Key được sinh bởi Vincode AI Gateway"
    }

class ChatMessage(BaseModel):
    role: str
    content: str

class ChatCompletionRequest(BaseModel):
    model: str = DEFAULT_MODEL
    messages: list[ChatMessage]
    stream: bool = False

@app.post("/v1/chat/completions")
async def chat_completions(request: ChatCompletionRequest, api_key: str = Depends(verify_api_key)):
    """ Endpoint chính theo chuẩn OpenAI """
    payload = {
        "model": request.model,
        "messages": [{"role": m.role, "content": m.content} for m in request.messages],
        "stream": request.stream
    }
    
    # Tracking bộ đếm (cập nhật background async)
    await keys_collection.update_one({"key": api_key}, {"$inc": {"requests_count": 1}})
    
    if request.stream:
        async def stream_generator():
            async with httpx.AsyncClient() as client:
                try:
                    async with client.stream("POST", OLLAMA_URL, json=payload, timeout=60.0) as response:
                        if response.status_code != 200:
                            yield f"data: {json.dumps({'error': 'Lỗi nội bộ từ máy chủ xử lý đồ họa Vincode'})}\n\n"
                            return

                        async for chunk in response.aiter_lines():
                            if chunk:
                                try:
                                    data = json.loads(chunk)
                                    openai_chunk = {
                                        "id": "chatcmpl-stream",
                                        "object": "chat.completion.chunk",
                                        "choices": [{
                                            "index": 0,
                                            "delta": {"content": data.get("message", {}).get("content", "")},
                                            "finish_reason": "stop" if data.get("done") else None
                                        }]
                                    }
                                    yield f"data: {json.dumps(openai_chunk)}\n\n"
                                except json.JSONDecodeError:
                                    pass
                        yield "data: [DONE]\n\n"
                except Exception as e:
                    yield f"data: {json.dumps({'error': str(e)})}\n\n"
        
        return StreamingResponse(stream_generator(), media_type="text/event-stream")
    else:
        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(OLLAMA_URL, json=payload, timeout=120.0)
                response.raise_for_status()
                data = response.json()
                
                return {
                    "id": f"chatcmpl-{secrets.token_hex(6)}",
                    "object": "chat.completion",
                    "model": request.model,
                    "choices": [{
                        "index": 0,
                        "message": {
                            "role": "assistant",
                            "content": data.get("message", {}).get("content", "")
                        },
                        "finish_reason": "stop"
                    }]
                }
            except httpx.ConnectError:
                raise HTTPException(status_code=503, detail=f"Không thể kết nối đến Ollama module của Vincode Hệ thống.")
            except Exception as e:
                 raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    print(f"🚀 Vincode API Gateway đang khởi chạy tại cổng {API_PORT}...")
    uvicorn.run("main:app", host=API_HOST, port=API_PORT, reload=True if ENVIRONMENT == "development" else False)
