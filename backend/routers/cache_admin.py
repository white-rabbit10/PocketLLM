import threading
from typing import Dict, Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel
from core.cache import cache, cache_key
from core.auth import require_auth, require_role
from core.model import get_model

router = APIRouter()

@router.get("/cache")
def inspect_cache(_: dict = Depends(require_auth), key: Optional[str]=None, prefix: Optional[str]=None):
    if key:
        hit = cache.get(key)
        if not hit: return {"items":[], "totalBytes":0, "maxBytes":cache.max_bytes}
        return {"items":[hit["meta"]], "totalBytes": hit["meta"]["size"], "maxBytes": cache.max_bytes}
    return cache.inspect(prefix)

@router.delete("/cache", status_code=204)
def evict_cache(_: dict = Depends(require_role(["admin"])), key: Optional[str]=None, prefix: Optional[str]=None):
    if not key and not prefix:
        raise HTTPException(status_code=400, detail="key_or_prefix_required")
    cache.evict(key, prefix)
    return Response(status_code=204)

class PrewarmBody(BaseModel):
    templates: List[Dict[str, Any]]

@router.post("/cache/prewarm", status_code=202)
def prewarm_cache(body: PrewarmBody, _: dict = Depends(require_role(["admin"]))):
    def worker():
        model = get_model()
        for t in body.templates:
            k = cache_key(t.get("prompt",""), t.get("params") or {}, model.name())
            if not cache.get(k):
                parts: List[str] = []
                try:
                    model.generate(t.get("prompt",""), t.get("params") or {}, lambda tok: parts.append(tok))
                    cache.put(k, "".join(parts), 0)
                except Exception:
                    pass
    threading.Thread(target=worker, daemon=True).start()
    return {"status":"prewarm_started","count": len(body.templates)}