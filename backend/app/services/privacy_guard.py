"""Privacy guardrails: detect & redact forbidden sensitive inputs (OTP, bank, passwords)."""
import re
from typing import Any, Dict, List

FORBIDDEN_CATEGORIES: List[str] = [
    "Bank account numbers & IFSC codes",
    "Aadhaar OTP or SMS verification codes",
    "Portal, email, or UPI passwords & PINs",
]

_PATTERNS = [
    (
        "otp",
        re.compile(r"\b(?:otp|one[\s-]?time[\s-]?password)\s*(?:is|hai|:|-)?\s*(\d{4,8})\b", re.IGNORECASE),
        "Aadhaar/SMS OTP detected and redacted. Sekhi NEVER asks for or stores OTPs.",
    ),
    (
        "password",
        re.compile(r"\b(?:password|passcode|pin|mpin)\s*(?:is|hai|:|=)\s*(\S{4,})", re.IGNORECASE),
        "Password/PIN detected and redacted. Sekhi NEVER asks for or stores passwords.",
    ),
    (
        "bank_account",
        re.compile(r"\b(?:a/c|acct|account\s*(?:no|number)?|bank\s*(?:no|number)?)\s*(?:is|hai|:|-)?\s*(\d{9,18})\b", re.IGNORECASE),
        "Bank account number detected and redacted. Sekhi NEVER asks for or stores bank details.",
    ),
    (
        "ifsc",
        re.compile(r"\b([A-Z]{4}0[A-Z0-9]{6})\b"),
        "IFSC code detected and redacted. Sekhi NEVER asks for or stores bank details.",
    ),
    (
        "aadhaar_raw",
        re.compile(r"\b(\d{4})[\s-](\d{4})[\s-](\d{4})\b"),
        "Full 12-digit ID masked to last 4 digits for privacy minimization.",
    ),
]


def sanitize_user_text(text: str) -> Dict[str, Any]:
    """Detect forbidden PII/credentials and redact them before parsing or storage."""
    clean = text
    warnings: List[str] = []
    flagged_types: List[str] = []

    for kind, pattern, message in _PATTERNS:
        if pattern.search(clean):
            flagged_types.append(kind)
            if message not in warnings:
                warnings.append(message)
            if kind == "aadhaar_raw":
                clean = pattern.sub(r"XXXX-XXXX-\3", clean)
            elif kind == "ifsc":
                clean = pattern.sub("[REDACTED-IFSC]", clean)
            else:
                clean = pattern.sub(lambda m: m.group(0).replace(m.group(1), "[REDACTED]"), clean)

    return {
        "sanitized_text": clean,
        "pii_detected": bool(flagged_types),
        "flagged_types": flagged_types,
        "warnings": warnings,
    }


def mask_aadhaar_numbers(text: str) -> str:
    """Mask any 12-digit Aadhaar-like sequence inside OCR text."""
    return re.sub(r"\b(\d{4})[\s-]?(\d{4})[\s-]?(\d{4})\b", r"XXXX-XXXX-\3", text)


def privacy_policy_summary() -> Dict[str, Any]:
    """Return structured privacy guardrails displayed in UI and PDFs."""
    return {
        "draft_banner": "DRAFT ONLY — NOT SUBMITTED TO FoSCoS PORTAL · NOT AN APPROVAL",
        "never_collected": FORBIDDEN_CATEGORIES,
        "audio_policy": "Raw voice audio is processed in memory and discarded immediately after transcription; never retained.",
        "document_policy": "Documents require explicit owner consent before upload, remain session-only in memory, and can be deleted anytime.",
        "session_policy": "Business facts stay session-only unless you explicitly export your PDF Decision Pack.",
    }
