from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from routers import chat, sessions, cache_admin, tokens, metrics, admin

app = FastAPI(title="PocketLLM Portal API (Python Modular)")

origins = [
    "http://localhost:3060",
    "http://127.0.0.1:3060",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers with /v1 prefix
app.include_router(metrics.router, prefix="/v1")
app.include_router(chat.router, prefix="/v1")
app.include_router(sessions.router, prefix="/v1")
app.include_router(cache_admin.router, prefix="/v1")
app.include_router(tokens.router, prefix="/v1")
app.include_router(admin.router, prefix="/v1")

@app.get("/")
def root():
    return {"message": "PocketLLM Python modular backend. See /v1/health"}

# Run: uvicorn main:app --reload --port 8788