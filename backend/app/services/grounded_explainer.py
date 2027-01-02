"""Grounded LLM Explainer strictly downstream of fssai_rule_engine.py.

Core architectural invariant (Slides 6 & 9):
- Zero LLM authority on eligibility.
- LLM receives ONLY the deterministic verdict, pinned clause citations, and
  confirmed facts.
- Every LLM output MUST pass a strict JSON schema & consistency validator
  ensuring it NEVER contradicts the deterministic pathway, fee, form type,
  or authority boundaries (never claims approval/submission, never asks for
  bank details, OTPs, or passwords).
- Falls back cleanly to the deterministic explanation template whenever
  SARVAM_API_KEY is missing, the API errors, or validation rejects the output.
"""
import json
import re
from typing import Any, Dict, List, Optional, Tuple
import httpx

from app.config import Settings
from app.services.sarvam_client import SUPPORTED_LANGUAGES, SarvamClient

ALLOWED_PATHWAYS = {
    "Registration (Form A)",
    "State Licence (Form B)",
    "Central Licence (Form B)",
    "UNRESOLVED",
}

FORBIDDEN_CLAIM_PATTERNS = [
    re.compile(r"\byour (?:application|licence|license|registration) is approved\b", re.IGNORECASE),
    re.compile(r"\bguaranteed approval\b", re.IGNORECASE),
    re.compile(r"\bsubmitted to foscos\b", re.IGNORECASE),
    re.compile(r"\baadhaar otp\b", re.IGNORECASE),
    re.compile(r"\bbank account number\b", re.IGNORECASE),
    re.compile(r"\bshare your password\b", re.IGNORECASE),
    re.compile(r"\benter (?:your )?(?:otp|password|bank)\b", re.IGNORECASE),
]

REQUIRED_KEYS = {
    "pathway",
    "form_type",
    "fee_inr",
    "summary",
    "plain_reasons",
    "next_step",
    "cited_clause_ids",
    "is_approved",
    "submitted_to_foscos",
}


def validate_explanation_payload(
    candidate: Any,
    evaluation: Dict[str, Any],
) -> Tuple[bool, List[str]]:
    """Strict JSON schema + semantic consistency validator against rule engine verdict."""
    errors: List[str] = []
    if not isinstance(candidate, dict):
        return False, ["Output is not a JSON object."]

    missing = REQUIRED_KEYS - set(candidate.keys())
    if missing:
        errors.append(f"Missing required keys: {sorted(missing)}")

    # Exact verdict equality (zero contradiction tolerance)
    if candidate.get("pathway") != evaluation.get("pathway"):
        errors.append(
            f"Pathway mismatch: LLM returned '{candidate.get('pathway')}', "
            f"deterministic rule engine decided '{evaluation.get('pathway')}'."
        )
    if candidate.get("pathway") not in ALLOWED_PATHWAYS:
        errors.append(f"Invalid pathway enum: {candidate.get('pathway')}")

    if candidate.get("form_type") != evaluation.get("form_type"):
        errors.append(
            f"Form type mismatch: LLM returned '{candidate.get('form_type')}', "
            f"deterministic rule engine decided '{evaluation.get('form_type')}'."
        )

    if candidate.get("fee_inr") != evaluation.get("fee_inr"):
        errors.append(
            f"Fee mismatch: LLM returned '{candidate.get('fee_inr')}', "
            f"deterministic rule engine decided '{evaluation.get('fee_inr')}'."
        )

    # Authority boundary invariants
    if candidate.get("is_approved") is not False:
        errors.append("Authority violation: is_approved must be false.")
    if candidate.get("submitted_to_foscos") is not False:
        errors.append("Authority violation: submitted_to_foscos must be false.")

    # Type checks
    if not isinstance(candidate.get("summary"), str) or not candidate["summary"].strip():
        errors.append("summary must be a non-empty string.")
    if not isinstance(candidate.get("next_step"), str) or not candidate["next_step"].strip():
        errors.append("next_step must be a non-empty string.")
    if not isinstance(candidate.get("plain_reasons"), list) or not all(
        isinstance(r, str) for r in candidate["plain_reasons"]
    ):
        errors.append("plain_reasons must be a list of strings.")
    if not isinstance(candidate.get("cited_clause_ids"), list) or not all(
        isinstance(c, str) for c in candidate["cited_clause_ids"]
    ):
        errors.append("cited_clause_ids must be a list of strings.")

    # Cross-check summary text doesn't falsely name a conflicting pathway as the verdict
    summary_text = " ".join([
        str(candidate.get("summary", "")),
        str(candidate.get("next_step", "")),
        " ".join(candidate.get("plain_reasons", []) if isinstance(candidate.get("plain_reasons"), list) else []),
    ])
    for pat in FORBIDDEN_CLAIM_PATTERNS:
        if pat.search(summary_text):
            errors.append(f"Forbidden claim detected matching /{pat.pattern}/.")

    det_pathway = evaluation.get("pathway")
    # If deterministic says State Licence, LLM must not tell user Form A applies / qualifies
    if det_pathway == "State Licence (Form B)" and re.search(
        r"\b(?:you qualify for|aapke liye)\s+(?:basic\s+)?(?:registration|form a)\b",
        summary_text,
        re.IGNORECASE,
    ):
        errors.append("Contradiction: summary claims Form A Registration applies when verdict is State Licence (Form B).")
    if det_pathway == "Registration (Form A)" and re.search(
        r"\b(?:state licence|central licence)\s+(?:is mandatory|is required|laagu hota hai)\b",
        summary_text,
        re.IGNORECASE,
    ):
        errors.append("Contradiction: summary claims Licence is mandatory when verdict is Registration (Form A).")

    # Clause IDs cited must be subset of rule engine's retrieved clause citations
    allowed_clauses = {c["clause_id"] for c in evaluation.get("clause_citations", []) if "clause_id" in c}
    cited = candidate.get("cited_clause_ids") or []
    if allowed_clauses and isinstance(cited, list):
        hallucinated = [c for c in cited if c not in allowed_clauses]
        if hallucinated:
            errors.append(f"Hallucinated clause IDs not returned by rule engine: {hallucinated}")

    return len(errors) == 0, errors


def build_deterministic_explanation(
    evaluation: Dict[str, Any],
    language_code: str = "en-IN",
    fallback_reason: Optional[str] = None,
) -> Dict[str, Any]:
    """Build guaranteed-consistent fallback explanation directly from rule engine output."""
    pathway = evaluation["pathway"]
    form_type = evaluation["form_type"]
    fee_inr = evaluation["fee_inr"]
    citations = evaluation.get("clause_citations", [])
    clause_ids = [c["clause_id"] for c in citations if "clause_id" in c]
    missing_docs = evaluation.get("missing_docs", [])
    next_q = evaluation.get("next_question")

    reasons: List[str] = []
    for row in evaluation.get("decision_pack", []):
        if row["status"] in ("APPLICABLE", "UNRESOLVED"):
            reasons.append(f"{row['item']}: {row['evidence']}")
    if evaluation.get("refusal_message"):
        reasons.insert(0, evaluation["refusal_message"])

    if evaluation.get("escalation_needed"):
        next_step = (
            "Keep the mock draft ON HOLD and download the UP FSDA Escalation Note "
            "for official clarification before applying on FoSCoS."
        )
    elif pathway == "UNRESOLVED" and next_q:
        next_step = next_q["question"]
    elif missing_docs:
        next_step = f"Upload missing document(s): {', '.join(missing_docs)}."
    else:
        next_step = "Review your watermarked mock draft PDF. Sekhi never submits applications to FoSCoS."

    payload = {
        "pathway": pathway,
        "form_type": form_type,
        "fee_inr": fee_inr,
        "summary": evaluation["hinglish_summary"],
        "plain_reasons": reasons[:4],
        "next_step": next_step,
        "cited_clause_ids": clause_ids,
        "is_approved": False,
        "submitted_to_foscos": False,
        "language_code": language_code,
        "explainer_mode": "deterministic_fallback",
        "schema_valid": True,
        "validation_errors": [],
        "fallback_reason": fallback_reason or "SARVAM_API_KEY not configured — using grounded deterministic template.",
        "source": evaluation["source"],
        "effective_date": evaluation["effective_date"],
    }
    return payload


def _extract_json_block(text: str) -> Any:
    clean = text.strip()
    m = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", clean, re.DOTALL)
    if m:
        clean = m.group(1)
    else:
        start = clean.find("{")
        end = clean.rfind("}")
        if start != -1 and end != -1 and end > start:
            clean = clean[start : end + 1]
    return json.loads(clean)


async def generate_grounded_explanation(
    evaluation: Dict[str, Any],
    facts: Dict[str, Any],
    settings: Settings,
    language_code: str = "en-IN",
    client: Optional[SarvamClient] = None,
) -> Dict[str, Any]:
    """Generate a grounded, schema-validated explanation strictly downstream of rule engine."""
    if not settings.has_sarvam_key:
        return build_deterministic_explanation(
            evaluation,
            language_code=language_code,
            fallback_reason="No LLM/Sarvam API key configured — deterministic grounded explanation returned.",
        )

    lang_name = SUPPORTED_LANGUAGES.get(language_code, "Hinglish / English")
    citations = evaluation.get("clause_citations", [])
    allowed_ids = [c["clause_id"] for c in citations if "clause_id" in c]

    system_prompt = (
        "You are Sekhi's grounded explainer for FSSAI food-business eligibility in India. "
        "You have ZERO authority to change the verdict. You MUST copy pathway, form_type, and fee_inr "
        "EXACTLY from the rule engine payload. Never claim approval, guarantee compliance, or say the "
        "form was submitted to FoSCoS. Never ask for bank details, Aadhaar OTP, or passwords. "
        f"Write summary, plain_reasons, and next_step in plain, simple {lang_name} (or Hinglish if hi-IN/en-IN). "
        "Respond with STRICT JSON ONLY containing keys: pathway, form_type, fee_inr, summary, "
        "plain_reasons (array of strings), next_step (string), cited_clause_ids (subset of allowed_clause_ids), "
        "is_approved (must be false), submitted_to_foscos (must be false)."
    )

    user_context = {
        "deterministic_verdict": {
            "pathway": evaluation["pathway"],
            "form_type": evaluation["form_type"],
            "fee_inr": evaluation["fee_inr"],
            "escalation_needed": evaluation.get("escalation_needed", False),
            "refusal_message": evaluation.get("refusal_message"),
            "missing_docs": evaluation.get("missing_docs", []),
            "source_order": evaluation["source"],
            "effective_date": evaluation["effective_date"],
        },
        "allowed_clause_ids": allowed_ids,
        "retrieved_clauses": citations,
        "confirmed_facts": {
            "state": facts.get("state"),
            "primary_kob": facts.get("primary_kob"),
            "annual_turnover_inr": facts.get("annual_turnover_inr"),
            "daily_capacity_kg": facts.get("daily_capacity_kg"),
            "occasional_catering": facts.get("occasional_catering"),
        },
    }

    url = f"{settings.sarvam_base_url.rstrip('/')}/v1/chat/completions"
    body = {
        "model": settings.sarvam_llm_model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": json.dumps(user_context, ensure_ascii=False)},
        ],
        "temperature": 0.1,
        "max_tokens": 500,
    }
    headers = {
        "api-subscription-key": settings.sarvam_api_key.strip(),
        "Content-Type": "application/json",
    }

    try:
        async with httpx.AsyncClient(timeout=settings.request_timeout_seconds) as http:
            response = await http.post(url, json=body, headers=headers)
        response.raise_for_status()
        raw_content = response.json()["choices"][0]["message"]["content"]
        parsed = _extract_json_block(raw_content)
    except Exception as exc:
        return build_deterministic_explanation(
            evaluation,
            language_code=language_code,
            fallback_reason=f"Grounded LLM call failed ({exc.__class__.__name__}); using deterministic template.",
        )

    is_valid, validation_errors = validate_explanation_payload(parsed, evaluation)
    if not is_valid:
        fallback = build_deterministic_explanation(
            evaluation,
            language_code=language_code,
            fallback_reason="LLM output rejected by JSON schema validator: " + "; ".join(validation_errors),
        )
        fallback["validation_errors"] = validation_errors
        return fallback

    return {
        "pathway": parsed["pathway"],
        "form_type": parsed["form_type"],
        "fee_inr": parsed["fee_inr"],
        "summary": parsed["summary"].strip(),
        "plain_reasons": [r.strip() for r in parsed["plain_reasons"] if r.strip()],
        "next_step": parsed["next_step"].strip(),
        "cited_clause_ids": parsed["cited_clause_ids"],
        "is_approved": False,
        "submitted_to_foscos": False,
        "language_code": language_code,
        "explainer_mode": "grounded_llm",
        "schema_valid": True,
        "validation_errors": [],
        "fallback_reason": None,
        "source": evaluation["source"],
        "effective_date": evaluation["effective_date"],
    }
