import os

from fastapi import APIRouter
from fastapi.responses import FileResponse

router = APIRouter()

_ADMIN_HTML = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static", "admin.html")


@router.get("/admin")
def admin_ui():
    return FileResponse(_ADMIN_HTML)
