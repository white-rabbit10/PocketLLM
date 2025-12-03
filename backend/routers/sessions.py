import time
from uuid import uuid4
from typing import Optional, List
from fastapi import APIRouter, Depends, Response, HTTPException
from pydantic import BaseModel
from core.db import conn
from core.auth import require_auth

router = APIRouter()

@router.get("/sessions")
def list_sessions(_: dict = Depends(require_auth)):
    rows = conn.execute("SELECT id,name,created_at,updated_at FROM sessions ORDER BY updated_at DESC LIMIT 100").fetchall()
    return [dict(zip(["id","name","created_at","updated_at"], r)) for r in rows]

class CreateSession(BaseModel):
    name: Optional[str] = "New Session"

@router.post("/sessions", status_code=201)
def create_session(body: CreateSession, _: dict = Depends(require_auth)):
    sid = uuid4().hex[:12]
    now = int(time.time()*1000)
    conn.execute("INSERT INTO sessions (id,name,created_at,updated_at) VALUES (?,?,?,?)",(sid, body.name, now, now))
    conn.commit()
    return {"id": sid, "name": body.name}

class DeleteMany(BaseModel):
    ids: List[str]

@router.delete("/sessions", status_code=204)
def delete_sessions(body: DeleteMany, _: dict = Depends(require_auth)):
    cur = conn.cursor()
    for sid in body.ids:
        cur.execute("DELETE FROM messages WHERE session_id = ?", (sid,))
        cur.execute("DELETE FROM sessions WHERE id = ?", (sid,))
    conn.commit()
    return Response(status_code=204)

@router.get("/sessions/{sid}")
def get_session(sid: str, _: dict = Depends(require_auth)):
    s = conn.execute("SELECT id,name,created_at,updated_at FROM sessions WHERE id = ?", (sid,)).fetchone()
    if not s: 
        raise HTTPException(status_code=404, detail="not_found")
    msgs = conn.execute("SELECT id,role,content,params_json,created_at FROM messages WHERE session_id = ? ORDER BY created_at ASC",(sid,)).fetchall()
    return {
        "id": s[0], "name": s[1], "created_at": s[2], "updated_at": s[3],
        "messages": [dict(zip(["id","role","content","params_json","created_at"], r)) for r in msgs]
    }