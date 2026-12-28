"""FSSAI single-journey evaluation and Hinglish parsing API routes."""
from typing import Any, Dict, List, Optional
from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.services.fssai_hinglish_parser import parse_hinglish_utterance
from app.services.fssai_rule_engine import evaluate_fssai, load_rules

router = APIRouter(prefix="/api/fssai", tags=["fssai"])


class FssaiParseRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=2000)


class FssaiFactsPayload(BaseModel):
    business_name: str = "Meena Snacks (Fictional)"
    applicant_name: str = "Meena Devi · Proprietor"
    premises_address: str = "Plot 12, Sample Nagar, Lucknow, UP — 226001"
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
    force_escalation: bool = False


class FssaiEvaluateRequest(BaseModel):
    facts: FssaiFactsPayload
    previous_facts: Optional[Dict[str, Any]] = None


@router.get("/rules")
async def get_fssai_rules() -> Dict[str, Any]:
    """Return versioned FSSAI 1 April 2026 ruleset metadata."""
    return load_rules()


@router.post("/parse")
async def parse_utterance(payload: FssaiParseRequest) -> Dict[str, Any]:
    """Extract FSSAI slots and lookalike warnings from Hinglish text/transcript."""
    return parse_hinglish_utterance(payload.text)


@router.post("/evaluate")
async def evaluate_journey(payload: FssaiEvaluateRequest) -> Dict[str, Any]:
    """Deterministically evaluate FSSAI eligibility, Decision Pack, Draft & Escalation."""
    return evaluate_fssai(payload.facts.model_dump(), previous_facts=payload.previous_facts)
