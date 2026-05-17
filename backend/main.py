import os
import asyncio
from fastapi import FastAPI, BackgroundTasks, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from agent import run_poco_workflow
from typing import Optional

app = FastAPI(
    title="PoCo Web Agent API",
    description="Backend API for Agentic Proof-of-Concept Exploit Generation",
    version="1.0.0"
)

# 1. Cấu hình CORS để Frontend (Next.js) có thể gọi API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Trong thực tế nên đổi thành domain của frontend (VD: http://localhost:3000)
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 2. Lớp quản lý WebSocket để theo dõi tiến trình của Agent (Real-time tracking)
class ConnectionManager:
    def __init__(self):
        self.active_connections: dict[str, WebSocket] = {}

    async def connect(self, websocket: WebSocket, client_id: str):
        await websocket.accept()
        self.active_connections[client_id] = websocket

    def disconnect(self, client_id: str):
        if client_id in self.active_connections:
            del self.active_connections[client_id]

    async def send_log(self, message: str, client_id: str):
        if client_id in self.active_connections:
            await self.active_connections[client_id].send_text(message)

manager = ConnectionManager()

# 3. Model dữ liệu đầu vào (Input)
class ExploitRequest(BaseModel):
    client_id: str          # ID kết nối socket để trả log về đúng trình duyệt
    contract_code: str      # Mã nguồn Smart Contract bị lỗi
    vulnerability_desc: Optional[str] = "" # Lời mô tả lỗ hổng (Vulnerability Annotation)

# 4. API Endpoints
@app.get("/")
def read_root():
    return {"status": "ok", "message": "PoCo Backend is running."}

@app.websocket("/ws/logs/{client_id}")
async def websocket_endpoint(websocket: WebSocket, client_id: str):
    """
    Endpoint WebSocket để truyền (stream) log thời gian thực về Frontend.
    Khi AI lặp, sửa lỗi, biên dịch... mọi log sẽ gửi qua đây.
    """
    await manager.connect(websocket, client_id)
    try:
        while True:
            # Lắng nghe nếu client có gửi dữ liệu lên (thường chỉ dùng để giữ kết nối ping-pong)
            data = await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(client_id)

@app.post("/api/generate")
async def generate_exploit(request: ExploitRequest, background_tasks: BackgroundTasks):
    """
    Endpoint chính để dội bài toán vào Hệ thống Agent.
    Bởi vì việc sinh code, chạy Foundry và lặp lại có thể tốn 1-3 phút, 
    chúng ta sử dụng BackgroundTasks để không chặn (block) HTTP Response.
    """
    # Hàm callback để gửi log từ Agent -> ConnectionManager -> Frontend
    async def log_callback(msg: str):
        await manager.send_log(msg, request.client_id)

    # Đưa công việc nặng (Vòng lặp AI) vào chạy ngầm
    background_tasks.add_task(
        run_poco_workflow,
        request.contract_code,
        request.vulnerability_desc,
        log_callback
    )

    return {
        "status": "processing",
        "client_id": request.client_id,
        "message": "Agent has been triggered. Please listen to WebSocket for updates."
    }

if __name__ == "__main__":
    import uvicorn
    # Mặc định chạy ở port 8080
    uvicorn.run("main:app", host="0.0.0.0", port=8080, reload=True)
