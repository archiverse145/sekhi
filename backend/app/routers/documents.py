"""Document upload, OCR, verbal-vs-doc conflict & delete-on-request endpoints."""
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field

from app.services.document_ocr import (
    DOC_TYPES,
    delete_all_session_documents,
    delete_session_document,
    list_session_documents,
    process_document_upload,
)

router = APIRouter(prefix="/api/documents", tags=["documents"])

MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB


class SampleDocumentRequest(BaseModel):
    session_id: str = Field(..., min_length=1, max_length=64)
    doc_type: str
    scenario: str = Field(..., description="clear_premises | clear_photo_id | blurry_scan | gst_conflict_1_8cr | gst_match_80l")
    consent_given: bool = False
    verbal_turnover_inr: Optional[int] = None


_SAMPLE_PAYLOADS = {
    "clear_photo_id": {
        "filename": "sample_photo_id_masked.txt",
        "doc_type": "photo_id",
        "text": "Applicant Name: Meena Devi\nID: Aadhaar 1234 5678 9012\nAddress: Plot 12, Sample Nagar, Lucknow, UP 226001",
    },
    "clear_premises": {
        "filename": "sample_rent_agreement_lucknow.txt",
        "doc_type": "premises_proof",
        "text": "RENT AGREEMENT & OWNER NOC\nProprietor: Meena Devi\nPremises Address: Plot 12, Sample Nagar, Lucknow, UP - 226001\nValid single-state manufacturing premises.",
    },
    "blurry_scan": {
        "filename": "blurry_utility_bill.txt",
        "doc_type": "premises_proof",
        "text": "bl..",
    },
    "gst_conflict_1_8cr": {
        "filename": "sample_gst_return_1_8cr.txt",
        "doc_type": "gst_turnover_bill",
        "text": "GST ANNUAL RETURN SUMMARY\nTrade Name: Meena Snacks\nGSTIN: 09ABCDE1234F1Z5\nAggregate Turnover: Rs. 1.8 crore",
    },
    "gst_match_80l": {
        "filename": "sample_gst_return_80l.txt",
        "doc_type": "gst_turnover_bill",
        "text": "GST ANNUAL RETURN SUMMARY\nTrade Name: Meena Snacks\nGSTIN: 09ABCDE1234F1Z5\nAggregate Turnover: Rs. 80 lakh",
    },
}


@router.get("/types")
async def get_document_types() -> Dict[str, Any]:
    """Return supported document types for consent-gated OCR upload."""
    return {"doc_types": DOC_TYPES}


@router.post("/upload")
async def upload_document(
    file: UploadFile = File(...),
    session_id: str = Form(...),
    doc_type: str = Form(...),
    consent_given: bool = Form(default=False),
    verbal_turnover_inr: Optional[int] = Form(default=None),
) -> Dict[str, Any]:
    """Upload document with explicit consent; run OCR quality & conflict checks."""
    if not consent_given:
        raise HTTPException(
            status_code=400,
            detail="Explicit owner consent is required before uploading any document.",
        )
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="File too large (max 10 MB).")

    try:
        record = process_document_upload(
            session_id=session_id,
            doc_type=doc_type,
            file_bytes=content,
            filename=file.filename or "document",
            content_type=file.content_type or "",
            consent_given=consent_given,
            verbal_turnover_inr=verbal_turnover_inr,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    finally:
        del content  # Raw upload bytes discarded immediately after OCR

    return record


@router.post("/sample")
async def upload_sample_document(payload: SampleDocumentRequest) -> Dict[str, Any]:
    """Run a realistic in-memory demo document through the exact same consent & OCR pipeline."""
    if not payload.consent_given:
        raise HTTPException(
            status_code=400,
            detail="Explicit owner consent is required before processing any document.",
        )
    sample = _SAMPLE_PAYLOADS.get(payload.scenario)
    if not sample:
        raise HTTPException(status_code=400, detail=f"Unknown sample scenario: {payload.scenario}")

    text = sample["text"]
    return process_document_upload(
        session_id=payload.session_id,
        doc_type=payload.doc_type or sample["doc_type"],
        file_bytes=text.encode("utf-8"),
        filename=sample["filename"],
        content_type="text/plain",
        consent_given=payload.consent_given,
        verbal_turnover_inr=payload.verbal_turnover_inr,
        ocr_text_override=None if payload.scenario == "blurry_scan" else text,
    )


@router.get("/{session_id}")
async def get_session_documents(session_id: str) -> Dict[str, List[Dict[str, Any]]]:
    """List session-only document OCR records (never contains raw files)."""
    return {"documents": list_session_documents(session_id)}


@router.delete("/{session_id}/{doc_id}")
async def remove_document(session_id: str, doc_id: str) -> Dict[str, Any]:
    """Delete a single uploaded document record immediately on owner request."""
    deleted = delete_session_document(session_id, doc_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Document not found in session.")
    return {"deleted": True, "doc_id": doc_id, "message": "Document deleted immediately from session memory."}


@router.delete("/{session_id}")
async def purge_session_documents(session_id: str) -> Dict[str, Any]:
    """Delete all session documents immediately on owner request."""
    count = delete_all_session_documents(session_id)
    return {"deleted": True, "count": count, "message": "All session documents permanently removed."}
