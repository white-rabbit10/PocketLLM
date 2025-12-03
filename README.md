# PocketLLM Portal — Python FastAPI backend + Next.js frontend

## Backend (Python/FastAPI)
```bash
cd backend
python -m venv .venv && source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
uvicorn main:app --reload --port 8788
```
- Default keys: `admin-1234` (admin), `viewer-1234` (viewer), `dev-1234` (developer)

## Frontend (Next.js)
```bash
cd frontend
npm install
cp .env.local.example .env.local
npm run dev
# open http://localhost:3060
```

Set `NEXT_PUBLIC_API_BASE=http://localhost:8788` in `.env.local` if you change ports.

## Model choice
This template defaults to a **mock model**. To use a free, lightweight CPU model, you can install `llama-cpp-python` and point `MODEL_PATH` to a **TinyLlama 1.1B Chat** GGUF:
- TinyLlama 1.1B Chat v1.0 (GGUF variants) on Hugging Face. See: TheBloke/TinyLlama-1.1B-Chat-v1.0-GGUF
- llama.cpp project supports GGUF models; `llama-cpp-python` exposes it to Python.

Then set in backend `.env`:
```
MODEL_IMPL=llama_cpp
MODEL_PATH=/absolute/path/to/TinyLlama-1.1B-Chat-v1.0.Q4_K_M.gguf
MODEL_THREADS=6   # good default for 8-core CPU
```
Restart uvicorn.