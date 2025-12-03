import time, threading
from typing import Optional, Dict, Any, List
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sse_starlette.sse import EventSourceResponse

from core.cache import cache, cache_key
from core.model import get_model
from core.auth import require_auth
from core.metrics import metrics as _m

router = APIRouter()

class ChatBody(BaseModel):
    prompt: str
    params: Optional[Dict[str, Any]] = None
    session_id: Optional[str] = None
    stream: Optional[bool] = True

def sse_generator(key: str, prompt: str, params: dict):
    model = get_model()
    started = time.time()
    yield {"event":"meta","data":{"cache":"miss","key":key,"model":model.name()}}
    text_parts: List[str] = []
    try:
        nonlocal_queue: List[dict] = []
        def on_tok(t: str):
            text_parts.append(t)
            nonlocal_queue.append({"event":"token","data":t})
        def produce():
            result = model.generate(prompt, params or {}, on_tok)
            full = "".join(text_parts)
            cache.put(key, full, int((time.time()-started)*1000))
            nonlocal_queue.append({"event":"done","data":{"key":key,"tokens":result.get("tokens",0)}})
        th = threading.Thread(target=produce, daemon=True)
        th.start()
        while th.is_alive() or nonlocal_queue:
            while nonlocal_queue:
                yield nonlocal_queue.pop(0)
            time.sleep(0.01)
    except Exception as e:
        yield {"event":"error","data":{"message":str(e)}}

@router.post("/chat")
def chat(body: ChatBody, info=Depends(require_auth)):
    _m()["requests"] += 1
    model = get_model()
    print("model : ", model)
    key = cache_key(body.prompt, body.params or {}, model.name())

    hit = cache.get(key)
    if not hit:
        hit = cache.fuzzy_get(body.prompt, body.params or {}, model.name())
    if hit:
        _m()["cache_hits"] += 1
        if body.stream:
            def gen_hit():
                yield {"event":"meta","data":{"cache":"hit","key":key}}
                yield {"event":"token","data": hit["text"]}
                yield {"event":"end","data":{}}
            return EventSourceResponse(gen_hit())
        else:
            return {"cache":"hit","key":key,"text":hit["text"],"tokens": len(hit["text"].split())}

    _m()["cache_miss"] += 1
    if body.stream:
        return EventSourceResponse(sse_generator(key, body.prompt, body.params or {}))
    else:
        parts: List[str] = []
        started = time.time()
        try:
            result = model.generate(body.prompt, body.params or {}, lambda t: parts.append(t))
            text = "".join(parts)
            cache.put(key, text, int((time.time()-started)*1000))
            return {"cache":"miss","key":key,"text":text,"tokens":result.get("tokens",0),"timings_ms":result.get("timings_ms",0)}
        except Exception as e:
            _m()["errors"] += 1
            raise HTTPException(status_code=500, detail=str(e))