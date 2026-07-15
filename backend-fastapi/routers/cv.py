import os
from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from fastapi.security import APIKeyHeader

from config import get_settings
from parsers.cv_parser import parse_cv_from_bytes

settings = get_settings()
router = APIRouter()

internal_key_header = APIKeyHeader(name="X-Internal-Secret", auto_error=False)


def verify_internal(key: str = Depends(internal_key_header)):
    if key != settings.internal_api_secret:
        raise HTTPException(status_code=403, detail="Unauthorized")


@router.post("/parse")
async def parse_cv(
    file: UploadFile = File(...),
    _: None = Depends(verify_internal),
):
    """Parse a PDF CV and return structured JSON profile."""
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported")

    content = await file.read()
    if len(content) > 10 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File too large (max 10MB)")

    result = await parse_cv_from_bytes(content, file.filename)
    return result


@router.post("/parse-path")
async def parse_cv_from_path(
    payload: dict,
    _: None = Depends(verify_internal),
):
    """Parse a CV from an absolute file path (called internally by Django)."""
    cv_path = payload.get("cv_file_path")
    if not cv_path or not os.path.exists(cv_path):
        raise HTTPException(status_code=404, detail="CV file not found")

    with open(cv_path, "rb") as f:
        content = f.read()

    result = await parse_cv_from_bytes(content, os.path.basename(cv_path))
    return result
