import os

PORT = int(os.getenv("PORT", "8788"))
SQLITE_PATH = os.getenv("SQLITE_PATH", "./data/pocketllm.db")
CACHE_DIR = os.getenv("CACHE_DIR", "./data/cache")
CACHE_MAX_BYTES = int(os.getenv("CACHE_MAX_BYTES", str(5*1024*1024*1024)))
RATE_LIMIT_RPM = int(os.getenv("RATE_LIMIT_RPM", "30"))
RATE_LIMIT_BURST = int(os.getenv("RATE_LIMIT_BURST", "10"))
MODEL_IMPL = os.getenv("MODEL_IMPL", "llama_cpp").lower()
MODEL_PATH = os.getenv("MODEL_PATH", "./models/tinyllama-1.1b-chat-v1.0.Q4_K_M.gguf")
MODEL_THREADS = int(os.getenv("MODEL_THREADS", "6"))

os.makedirs(os.path.dirname(SQLITE_PATH), exist_ok=True)
os.makedirs(CACHE_DIR, exist_ok=True)