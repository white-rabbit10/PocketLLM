import time, os
from fastapi import APIRouter, Depends, Response, HTTPException
from pydantic import BaseModel
from core.db import conn
from core.auth import require_role, _hash

router = APIRouter()

class TokenRequest(BaseModel):
    role: str

@router.post("/tokens", status_code=201)
def issue_token(body: TokenRequest, _: dict = Depends(require_role(["admin"]))):
    if body.role not in ("admin","viewer","developer"):
        raise HTTPException(status_code=400, detail="bad_role")
    key_plain = os.urandom(9).hex()
    conn.execute("INSERT INTO api_keys (key_id, role, key_hash, created_at) VALUES (?,?,?,?)",
                 (key_plain, body.role, _hash(key_plain), int(time.time()*1000)))
    conn.commit()
    return {"api_key": key_plain, "role": body.role}

class RevokeBody(BaseModel):
    key_id: str

@router.delete("/tokens", status_code=204)
def revoke_token(body: RevokeBody, _: dict = Depends(require_role(["admin"]))):
    conn.execute("UPDATE api_keys SET revoked_at=? WHERE key_id=?", (int(time.time()*1000), body.key_id))
    conn.commit()
    return Response(status_code=204)