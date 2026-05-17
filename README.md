# PoCo: Auto-Exploit generator (Web version)

Dự án này là phiên bản Web Application của ý tưởng từ paper **"PoCo: Agentic Proof-of-Concept Exploit Generation for Smart Contracts"**.

## Cấu trúc thư mục

```
/POC
  /backend             -> Lõi logic của hệ thống (Python FastAPI)
      main.py          -> Khởi chạy API và WebSocket server
      agent.py         -> Vòng lặp Agentic (LLM Generation -> Evaluation -> Self-Healing)
      sandbox.py       -> Quản lý môi trường thực thi `forge` trong thư mục tạm
      requirements.txt -> File danh sách các thư viện Python
  /frontend            -> Giao diện Web (TBD: Next.js + TailwindCSS + Monaco Editor)
```

## Hướng dẫn chạy thử Backend

1. Cài đặt Python (Khuyến nghị 3.10+). Mở terminal tại thư mục `backend`:
```bash
cd backend
pip install -r requirements.txt
```

2. Cài đặt Foundry trên máy (bắt buộc để Sandbox chạy được file .sol):
Tham khảo: https://book.getfoundry.sh/getting-started/installation

3. Khởi chạy Server Backend:
```bash
python main.py
```
Server sẽ chạy mặc định tại `http://localhost:8080`. Cung cấp endpoints API và dịch vụ WebSocket realtime.
