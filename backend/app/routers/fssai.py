"""FSSAI single-journey evaluation, multilingual parsing, explainer & PDF export routes."""
from typing import Any, Dict, List, Literal, Optional
from fastapi import APIRouter, Depends
from fastapi.responses import Response
from pydantic import BaseModel, Field

from app.config import Settings, get_settings
from app.services.fssai_hinglish_parser import parse_hinglish_utterance
from app.services.fssai_rule_engine import evaluate_fssai, load_rules
from app.services.grounded_explainer import generate_grounded_explanation
from app.services.multilingual_canonicalizer import canonicalize_utterance
from app.services.pdf_exporter import generate_fssai_pdf
from app.services.privacy_guard import privacy_policy_summary, sanitize_user_text
from app.services.sarvam_client import SUPPORTED_LANGUAGES, SarvamClient

router = APIRouter(prefix="/api/fssai", tags=["fssai"])


class FssaiParseRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=2000)
    language_code: Optional[str] = Field(default=None, max_length=16)


class FssaiFactsPayload(BaseModel):
    business_name: str = "Meena Snacks (Fictional)"
    applicant_name: str = "Meena Devi · Proprietor"
    premises_address: str = "Plot 12, Sample Nagar, Lucknow, UP — 226001"
    premises_address_verified: bool = False
    food_category: str = "Savouries & Namkeen (Ready-to-eat)"
    state: str = "UP"
    primary_kob: str = "namkeen_manufacturing"
    annual_turnover_inr: Optional[int] = None
    daily_capacity_kg: Optional[float] = None
    occasional_catering: str = "unknown"
    interstate_or_ecommerce: bool = False
    export_or_central_premises: bool = False
    requested_pathway: Optional[str] = None
    doc_turnover_inr: Optional[int] = None
    uploaded_docs: List[str] = Field(default_factory=list)
    fact_sources: Dict[str, str] = Field(default_factory=dict)
    force_escalation: bool = False


class FssaiEvaluateRequest(BaseModel):
    facts: FssaiFactsPayload
    previous_facts: Optional[Dict[str, Any]] = None
    language_code: str = Field(default="en-IN", max_length=16)
    include_explanation: bool = False


class FssaiExplainRequest(BaseModel):
    facts: FssaiFactsPayload
    previous_facts: Optional[Dict[str, Any]] = None
    language_code: str = Field(default="en-IN", max_length=16)


class FssaiExportPdfRequest(BaseModel):
    facts: FssaiFactsPayload
    previous_facts: Optional[Dict[str, Any]] = None
    export_type: Literal["full_pack", "decision_pack", "mock_draft", "escalation_note"] = "full_pack"
    language_code: str = Field(default="en-IN", max_length=16)


@router.get("/rules")
async def get_fssai_rules() -> Dict[str, Any]:
    """Return versioned FSSAI 1 April 2026 ruleset metadata."""
    return load_rules()


@router.get("/privacy")
async def get_privacy_guardrails() -> Dict[str, Any]:
    """Return explicit privacy guardrails and supported 11 Sarvam languages."""
    policy = privacy_policy_summary()
    policy["supported_languages"] = SUPPORTED_LANGUAGES
    return policy


@router.post("/parse")
async def parse_utterance(payload: FssaiParseRequest) -> Dict[str, Any]:
    """Extract FSSAI slots and lookalike warnings from Hinglish text/transcript."""
    pii = sanitize_user_text(payload.text)
    result = parse_hinglish_utterance(pii["sanitized_text"])
    if pii["warnings"]:
        result["privacy_warnings"] = pii["warnings"]
        result["pii_detected"] = True
    return result


@router.post("/parse-multilingual")
async def parse_multilingual_utterance(
    payload: FssaiParseRequest,
    settings: Settings = Depends(get_settings),
) -> Dict[str, Any]:
    """Canonicalize any of the 11 wired Indian scripts -> Hinglish/EN slots."""
    pii = sanitize_user_text(payload.text)
    client = SarvamClient(settings)
    canon = await canonicalize_utterance(
        pii["sanitized_text"],
        client=client,
        source_language_code=payload.language_code,
    )
    parsed = parse_hinglish_utterance(canon["canonical_text"])
    parsed["canonical_text"] = canon["canonical_text"]
    parsed["detected_language"] = canon["detected_language"]
    parsed["translation_used"] = canon["translation_used"]
    parsed["translation_mode"] = canon["translation_mode"]
    parsed["translation_note"] = canon["translation_note"]
    if pii["warnings"]:
        parsed["privacy_warnings"] = pii["warnings"]
        parsed["pii_detected"] = True
    return parsed


@router.post("/evaluate")
async def evaluate_journey(
    payload: FssaiEvaluateRequest,
    settings: Settings = Depends(get_settings),
) -> Dict[str, Any]:
    """Deterministically evaluate FSSAI eligibility, Decision Pack, Draft & Escalation."""
    facts_dict = payload.facts.model_dump()
    result = evaluate_fssai(facts_dict, previous_facts=payload.previous_facts)
    if payload.include_explanation:
        result["explanation"] = await generate_grounded_explanation(
            evaluation=result,
            facts=facts_dict,
            settings=settings,
            language_code=payload.language_code,
        )
    return result


@router.post("/explain")
async def explain_journey(
    payload: FssaiExplainRequest,
    settings: Settings = Depends(get_settings),
) -> Dict[str, Any]:
    """Run deterministic rules first, then grounded schema-validated LLM explainer downstream."""
    facts_dict = payload.facts.model_dump()
    evaluation = evaluate_fssai(facts_dict, previous_facts=payload.previous_facts)
    explanation = await generate_grounded_explanation(
        evaluation=evaluation,
        facts=facts_dict,
        settings=settings,
        language_code=payload.language_code,
    )
    return {
        "deterministic_pathway": evaluation["pathway"],
        "deterministic_form": evaluation["form_type"],
        "deterministic_fee": evaluation["fee_inr"],
        "explanation": explanation,
    }


@router.post("/export/pdf")
async def export_pdf(
    payload: FssaiExportPdfRequest,
    settings: Settings = Depends(get_settings),
) -> Response:
    """Export watermarked PDF for Decision Pack, Mock Draft, Escalation Note, or Full Pack."""
    facts_dict = payload.facts.model_dump()
    evaluation = evaluate_fssai(facts_dict, previous_facts=payload.previous_facts)
    explanation = await generate_grounded_explanation(
        evaluation=evaluation,
        facts=facts_dict,
        settings=settings,
        language_code=payload.language_code,
    )
    pdf_bytes, filename = generate_fssai_pdf(
        evaluation=evaluation,
        export_type=payload.export_type,
        explanation=explanation,
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "X-Sekhi-Draft-Watermark": "DRAFT ONLY - NOT SUBMITTED TO FoSCoS",
        },
    )
