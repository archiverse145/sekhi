"""Certificate upload and best-effort Udyam field extraction endpoint."""

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.schemas import CertificateParseResponse
from app.services.certificate_parser import parse_certificate_file


router = APIRouter(prefix="/api/certificate", tags=["certificate"])

MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB


@router.post("/parse", response_model=CertificateParseResponse)
async def parse_certificate(file: UploadFile = File(...)) -> CertificateParseResponse:
    """Extract Udyam certificate fields from PDF/image with graceful manual fallback."""
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="File too large (max 10 MB).")

    return parse_certificate_file(
        file_bytes=content,
        filename=file.filename or "certificate",
        content_type=file.content_type or "",
    )
