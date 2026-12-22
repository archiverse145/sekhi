"""Best-effort Udyam certificate parser for PDFs and images with manual fallback."""

import io
import re
from pypdf import PdfReader
from PIL import Image, UnidentifiedImageError

from app.schemas import CertificateParseResponse


UDYAM_NUMBER_RE = re.compile(r"\bUDYAM-[A-Z]{2}-\d{2}-\d{7}\b", re.IGNORECASE)

NAME_PATTERNS = [
    re.compile(r"(?:Name of Enterprise|Enterprise Name|Business Name)\s*[:\-]?\s*([^\n\r]+)", re.IGNORECASE),
]

ACTIVITY_PATTERNS = [
    re.compile(r"(?:Major Activity|Type of Enterprise|Activity)\s*[:\-]?\s*([^\n\r]+)", re.IGNORECASE),
]

CATEGORY_RE = re.compile(r"\b(Micro|Small|Medium)\b", re.IGNORECASE)


def _extract_fields_from_text(raw_text: str) -> CertificateParseResponse:
    text = raw_text.strip()
    udyam_match = UDYAM_NUMBER_RE.search(text)
    udyam_number = udyam_match.group(0).upper() if udyam_match else ""

    business_name = ""
    for pattern in NAME_PATTERNS:
        m = pattern.search(text)
        if m:
            candidate = m.group(1).strip(" :-")
            if candidate:
                business_name = candidate[:120]
                break

    activity = ""
    for pattern in ACTIVITY_PATTERNS:
        m = pattern.search(text)
        if m:
            candidate = m.group(1).strip(" :-")
            if candidate:
                activity = candidate[:120]
                break

    category_match = CATEGORY_RE.search(text)
    category = category_match.group(1).capitalize() if category_match else ""

    extracted = bool(udyam_number or business_name or category or activity)
    message = (
        "Details extracted from file. Please review, edit if needed, and confirm."
        if extracted
        else "Could not read certificate fields automatically. Please enter your details manually."
    )
    return CertificateParseResponse(
        extracted=extracted,
        udyam_number=udyam_number,
        business_name=business_name,
        category=category,
        activity=activity,
        message=message,
    )


def parse_certificate_file(file_bytes: bytes, filename: str, content_type: str) -> CertificateParseResponse:
    """Extract Udyam details from a PDF or image; return manual-entry prompt on failure."""
    lower_name = (filename or "").lower()
    is_pdf = content_type == "application/pdf" or lower_name.endswith(".pdf")

    if is_pdf:
        try:
            reader = PdfReader(io.BytesIO(file_bytes))
            pages_text = [page.extract_text() or "" for page in reader.pages[:5]]
            combined = "\n".join(pages_text)
            if not combined.strip():
                return CertificateParseResponse(
                    extracted=False,
                    message="This PDF appears scanned or empty. Please enter your Udyam details manually.",
                )
            return _extract_fields_from_text(combined)
        except Exception:
            return CertificateParseResponse(
                extracted=False,
                message="Could not read this PDF file. Please enter your Udyam details manually.",
            )

    # Image upload validation + metadata check (no heavy OCR dependency required)
    try:
        with Image.open(io.BytesIO(file_bytes)) as img:
            img.verify()
        with Image.open(io.BytesIO(file_bytes)) as img:
            meta_chunks = [str(v) for v in img.info.values() if isinstance(v, (str, bytes))]
        meta_text = "\n".join(meta_chunks)
        if meta_text.strip():
            parsed = _extract_fields_from_text(meta_text)
            if parsed.extracted:
                return parsed
        return CertificateParseResponse(
            extracted=False,
            message="Image uploaded, but automatic text reading is unavailable. Please enter your Udyam details below.",
        )
    except (UnidentifiedImageError, OSError, ValueError):
        return CertificateParseResponse(
            extracted=False,
            message="Could not read this file. Please upload a valid PDF/image or enter details manually.",
        )
