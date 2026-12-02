import os

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse

from api.auth import require_admin

router = APIRouter()

_ADMIN_HTML = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static", "admin.html")


@router.get("/admin")
def admin_ui(_: str = Depends(require_admin)):
    return FileResponse(_ADMIN_HTML)
