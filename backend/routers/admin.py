import platform
from fastapi import APIRouter, Depends
from core.auth import require_role
from core.model import get_model
from core.config import MODEL_THREADS

router = APIRouter()

@router.get("/admin/env")
def admin_env(_: dict = Depends(require_role(["admin"]))):
    return {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "model_impl": get_model().name(),
        "threads": MODEL_THREADS
    }