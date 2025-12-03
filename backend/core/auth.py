import time, os, hashlib
from typing import Dict, Optional, List
from fastapi import Depends, Header, HTTPException
from .db import conn
from .config import RATE_LIMIT_RPM, RATE_LIMIT_BURST

def _hash(k: str) -> str:
    return hashlib.scrypt(k.encode(), salt=b'pocketllm', n=2**14, r=8, p=1).hex()

def seed_keys():
    cur = conn.execute("SELECT COUNT(*) FROM api_keys")
    if cur.fetchone()[0] == 0:
        now = int(time.time()*1000)
        for k, role in [
            (os.getenv("ADMIN_DEFAULT_KEY","admin-1234"),"admin"),
            (os.getenv("VIEWER_DEFAULT_KEY","viewer-1234"),"viewer"),
            (os.getenv("DEVELOPER_DEFAULT_KEY","dev-1234"),"developer")
        ]:
            conn.execute("INSERT INTO api_keys VALUES (?,?,?,?,NULL)", (k,role,_hash(k),now))
        conn.commit()
seed_keys()

def verify_key(key: str):
    row = conn.execute("SELECT key_id,role,key_hash,revoked_at FROM api_keys WHERE key_id=?", (key,)).fetchone()
    if not row or row[3]: return None
    if _hash(key) != row[2]: return None
    return {"key_id": row[0], "role": row[1]}

# ---- Rate limiting ----
buckets: Dict[str, Dict[str, float]] = {}
WINDOW_MS = 60_000.0

def check_rate(key: str):
    now = time.time()*1000
    b = buckets.get(key)
    if not b:
        buckets[key] = {"tokens": float(RATE_LIMIT_BURST), "last": now}
        return True
    elapsed = now - b["last"]
    refill = (RATE_LIMIT_RPM / WINDOW_MS) * elapsed
    b["tokens"] = min(RATE_LIMIT_BURST, b["tokens"] + refill)
    b["last"] = now
    if b["tokens"] < 1:
        return False
    b["tokens"] -= 1
    return True

def require_auth(x_api_key: Optional[str] = Header(None)):
    if not x_api_key:
        raise HTTPException(401, "missing_api_key")
    if not check_rate(x_api_key):
        raise HTTPException(429, "rate_limited")
    info = verify_key(x_api_key)
    if not info:
        raise HTTPException(401, "invalid_api_key")
    return info

def require_role(roles: List[str]):
    def inner(info=Depends(require_auth)):
        if info["role"] not in roles:
            raise HTTPException(403, "forbidden")
        return info
    return inner