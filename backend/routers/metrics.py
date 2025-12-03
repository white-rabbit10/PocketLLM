import time
from fastapi import APIRouter, Depends
from core.metrics import metrics as _m
from core.auth import require_role
from core.model import get_model

router = APIRouter()

@router.get("/health")
def health():
    return {"status":"OK","model":get_model().name(),"ts": int(time.time()*1000)}

@router.get("/metrics")
def metrics(_: dict = Depends(require_role(["viewer","admin"]))):
    m = _m()
    return {**m, "ts": int(time.time()*1000)}