"""Deterministic FSSAI Eligibility, Decision Pack & Escalation Engine."""
import json
import os
from typing import Any, Dict, List, Optional

RULES_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "fssai_rules_2026_04.json")

UNVERIFIED_ADDRESS_LABEL = "(User-stated · unverified pending Address Proof OCR)"
VERIFIED_ADDRESS_LABEL = "(OCR-matched from uploaded Premises Proof · not govt verified)"


def load_rules() -> Dict[str, Any]:
    with open(RULES_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def _format_inr(amount: Optional[int]) -> str:
    if amount is None:
        return "UNRESOLVED"
    # Indian digit grouping for clarity (e.g., ₹80,00,000)
    s = str(int(amount))
    if len(s) <= 3:
        return f"₹{s}"
    last3 = s[-3:]
    rest = s[:-3]
    groups = []
    while len(rest) > 2:
        groups.append(rest[-2:])
        rest = rest[:-2]
    if rest:
        groups.append(rest)
    groups.reverse()
    return f"₹{','.join(groups)},{last3}"


def _build_next_question(
    turnover: Optional[int],
    daily_kg: Optional[float],
    primary_kob: str,
    occ_catering: str,
    interstate_ecom: bool,
    export_central: bool,
    conflict_reason: Optional[str],
    missing_docs: List[str],
) -> Optional[Dict[str, str]]:
    if conflict_reason:
        return {
            "field": "doc_turnover_inr",
            "question": "Aapke bole hue turnover aur uploaded bill mein farq hai — sahi annual turnover confirm karein?",
            "reason": "Verbal vs document turnover conflict blocks draft completion and triggers UP FSDA review.",
        }
    if turnover is None:
        return {
            "field": "annual_turnover_inr",
            "question": "Saal ka kul turnover kitna hai? (e.g., 80 lakh ya 1.8 crore)",
            "reason": "Required to check ₹1.5 crore Form A vs ₹50 crore State Licence thresholds.",
        }
    if primary_kob in ("namkeen_manufacturing", "dairy") and daily_kg is None and not interstate_ecom and not export_central:
        return {
            "field": "daily_capacity_kg",
            "question": "Rozana kitna kilo namkeen/food banta hai?" + (" Aur catering mahine mein kitni baar?" if occ_catering == "ambiguous" else ""),
            "reason": "Required to check 100 kg/day manufacturing capacity limit (Order 13 Mar 2026).",
        }
    if occ_catering == "ambiguous":
        return {
            "field": "occasional_catering",
            "question": "Catering mahine mein kitni baar aur kitne logon ke liye hoti hai?",
            "reason": "Required to check Catering State Licence KoB rules (otherwise escalated to UP FSDA).",
        }
    if "Premises Address Proof" in " ".join(missing_docs):
        return {
            "field": "premises_proof",
            "question": "Kripya premises address proof (rent agreement / electricity bill + NOC) upload karein.",
            "reason": "Needed to verify premises address on the mock Form A/B draft.",
        }
    return None


def evaluate_fssai(facts: Dict[str, Any], previous_facts: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Deterministically evaluate FSSAI eligibility, 4-status Decision Pack, Checklist, Mock Draft & Escalation."""
    rules = load_rules()
    th = rules["thresholds"]
    fees = rules["fees_inr_per_year"]
    clauses = rules.get("clauses", {})

    turnover = facts.get("annual_turnover_inr")
    daily_kg = facts.get("daily_capacity_kg")
    primary_kob = facts.get("primary_kob", "namkeen_manufacturing")
    occ_catering = facts.get("occasional_catering", "unknown")
    interstate_ecom = bool(facts.get("interstate_or_ecommerce", False))
    export_central = bool(facts.get("export_or_central_premises", False))
    state_code = facts.get("state", "UP")
    requested_pathway = facts.get("requested_pathway")
    doc_turnover = facts.get("doc_turnover_inr")
    uploaded_docs = set(facts.get("uploaded_docs", []))
    premises_ocr_verified = bool(facts.get("premises_address_verified", False)) and ("premises_proof" in uploaded_docs)
    fact_sources: Dict[str, str] = facts.get("fact_sources") or {}

    diffs: List[str] = []
    if previous_facts:
        for key in ["annual_turnover_inr", "daily_capacity_kg", "primary_kob", "occasional_catering", "interstate_or_ecommerce", "doc_turnover_inr"]:
            old_v = previous_facts.get(key)
            new_v = facts.get(key)
            if old_v != new_v and (old_v is not None or new_v is not None):
                diffs.append(f"{key}: {old_v} -> {new_v}")

    missing_questions: List[str] = []
    conflict_reason: Optional[str] = None

    if turnover is None:
        missing_questions.append("Saal ka kul turnover kitna hai? (Annual turnover in INR)")
    if doc_turnover is not None and turnover is not None and abs(doc_turnover - turnover) > 100_000:
        conflict_reason = (
            f"Conflicting turnover: owner stated ₹{turnover:,.0f}, "
            f"while uploaded document shows ₹{doc_turnover:,.0f}."
        )
    if primary_kob in ("namkeen_manufacturing", "dairy") and daily_kg is None and not interstate_ecom and not export_central:
        missing_questions.append("Rozana kitna kilo/litre production hota hai? (Daily capacity in kg/L per day)")
    if occ_catering == "ambiguous":
        missing_questions.append("Catering kitni baar aur kitne logon ke liye hoti hai? (Scale/frequency)")

    pathway = "UNRESOLVED"
    form_type = "ON HOLD"
    fee_inr = "N/A"
    refusal_message: Optional[str] = None
    escalation_needed = False
    escalation_reason: Optional[str] = None
    selected_clause_keys: List[str] = ["SCHEDULE_4_HYGIENE"]

    if conflict_reason:
        pathway = "UNRESOLVED"
        escalation_needed = True
        escalation_reason = conflict_reason
        selected_clause_keys.append("DOC_CONFLICT_HOLD")
    elif export_central or interstate_ecom or (turnover is not None and turnover > th["state_max_turnover_inr"]):
        pathway = "Central Licence (Form B)"
        form_type = "Form B (Central)"
        fee_inr = f"₹{fees['central_licence']}/yr"
        selected_clause_keys.append("CENTRAL_FORM_B_2026")
    elif occ_catering == "ambiguous":
        pathway = "UNRESOLVED"
        escalation_needed = True
        escalation_reason = "Mixed Kind of Business: namkeen manufacturing + occasional event catering (post-2026 advisories conflict on sub-₹1.5 Cr catering; flagged for UP FSDA clarification)."
        selected_clause_keys.extend(["REG_FORM_A_2026", "STATE_FORM_B_2026", "CATERING_KOB_AMBIGUITY"])
    elif occ_catering == "yes" or primary_kob in rules["catering_kobs"]:
        if turnover is not None and turnover <= th["state_max_turnover_inr"]:
            pathway = "State Licence (Form B)"
            form_type = "Form B (State)"
            fee_inr = f"₹{fees['state_licence']}/yr"
            selected_clause_keys.append("STATE_FORM_B_2026")
    elif turnover is None:
        pathway = "UNRESOLVED"
        selected_clause_keys.append("REG_FORM_A_2026")
    elif turnover > th["registration_max_turnover_inr"] or (daily_kg is not None and daily_kg > th["registration_max_daily_kg"]):
        pathway = "State Licence (Form B)"
        form_type = "Form B (State)"
        fee_inr = f"₹{fees['state_licence']}/yr"
        selected_clause_keys.append("STATE_FORM_B_2026")
    elif primary_kob in ("namkeen_manufacturing", "dairy") and daily_kg is None:
        pathway = "UNRESOLVED"
        selected_clause_keys.extend(["REG_FORM_A_2026", "STATE_FORM_B_2026"])
    else:
        pathway = "Registration (Form A)"
        form_type = "Form A (Registration)"
        fee_inr = f"₹{fees['registration']}/yr"
        selected_clause_keys.append("REG_FORM_A_2026")

    clause_citations = [clauses[k] for k in selected_clause_keys if k in clauses]

    if requested_pathway == "registration" and pathway in ("State Licence (Form B)", "Central Licence (Form B)"):
        reason_parts = []
        if turnover is not None and turnover > th["registration_max_turnover_inr"]:
            reason_parts.append(f"turnover ₹{turnover / 100_000:.1f} lakh exceeds ₹1.5 crore limit")
        if daily_kg is not None and daily_kg > th["registration_max_daily_kg"]:
            reason_parts.append(f"daily output {daily_kg:g} kg/day exceeds 100 kg/day limit")
        if occ_catering == "yes" or primary_kob in rules["catering_kobs"]:
            reason_parts.append("catering KoB requires clarification / State Licence review under post-2026 rules")
        if interstate_ecom or export_central:
            reason_parts.append("inter-state/e-commerce/export requires Central Licence")
        refusal_message = (
            "Refused: You do not qualify for ₹100 FSSAI Registration (Form A) because "
            + "; ".join(reason_parts)
            + f". Required pathway: {pathway} (Source: {rules['source_order']})."
        )

    decision_pack: List[Dict[str, str]] = [
        {
            "item": "Schedule 4 Hygiene & Sanitary Norms",
            "status": "APPLICABLE",
            "evidence": "Mandatory food-safety requirements for all food businesses (FSS Regulations, 2011).",
            "clause_id": "SCH-4-PART-I-II",
        }
    ]

    if pathway == "Registration (Form A)":
        decision_pack.extend([
            {"item": "FSSAI Registration (Form A · ₹100/yr)", "status": "APPLICABLE",
             "evidence": f"Turnover ₹{turnover / 100_000:.1f}L ≤ ₹1.5 Cr & output ≤ 100 kg/day (Order 13 Mar 2026).",
             "clause_id": "ORDER-2026-03-13-REG-LIMIT"},
            {"item": "State Licence (Form B)", "status": "INAPPLICABLE",
             "evidence": "Not required while turnover ≤ ₹1.5 Cr, output ≤ 100 kg/day, and no catering.",
             "clause_id": "ORDER-2026-03-13-STATE-BAND"},
            {"item": "Central Licence (Form B)", "status": "INAPPLICABLE",
             "evidence": "Turnover < ₹50 Cr and single-state operation.",
             "clause_id": "FOSCOS-KOB-CENTRAL-TRIGGERS"},
        ])
    elif pathway == "State Licence (Form B)":
        decision_pack.extend([
            {"item": "FSSAI Registration (Form A · ₹100/yr)", "status": "INAPPLICABLE",
             "evidence": "Ineligible: exceeds ₹1.5 Cr turnover, >100 kg/day capacity, or Catering KoB.",
             "clause_id": "ORDER-2026-03-13-REG-LIMIT"},
            {"item": "State Licence (Form B · ₹2k–5k/yr)", "status": "APPLICABLE",
             "evidence": "Mandatory under FoSCoS KoB Matrix & FSSAI Order 13 Mar 2026 (eff. 1 Apr 2026).",
             "clause_id": "ORDER-2026-03-13-STATE-BAND"},
            {"item": "Central Licence (Form B)", "status": "INAPPLICABLE",
             "evidence": "Turnover ≤ ₹50 Cr and single-state operation.",
             "clause_id": "FOSCOS-KOB-CENTRAL-TRIGGERS"},
        ])
    elif pathway == "Central Licence (Form B)":
        decision_pack.extend([
            {"item": "FSSAI Registration (Form A)", "status": "INAPPLICABLE", "evidence": "Exceeds scope/turnover limits.",
             "clause_id": "ORDER-2026-03-13-REG-LIMIT"},
            {"item": "State Licence (Form B)", "status": "INAPPLICABLE", "evidence": "Superseded by Central trigger.",
             "clause_id": "ORDER-2026-03-13-STATE-BAND"},
            {"item": "Central Licence (Form B · ₹7.5k/yr)", "status": "APPLICABLE",
             "evidence": "Triggered by >₹50 Cr turnover, multi-state/e-commerce, or export/central premises.",
             "clause_id": "FOSCOS-KOB-CENTRAL-TRIGGERS"},
        ])
    else:
        reg_cond = "CONDITIONAL" if (turnover is not None and turnover <= th["registration_max_turnover_inr"] and not interstate_ecom and not conflict_reason) else "INAPPLICABLE"
        decision_pack.extend([
            {"item": "FSSAI Registration (Form A · ₹100/yr)", "status": reg_cond,
             "evidence": "Turnover fits ≤ ₹1.5 Cr; valid IF output ≤ 100 kg/day and catering KoB is cleared." if reg_cond == "CONDITIONAL" else ("Blocked pending turnover conflict resolution." if conflict_reason else "Exceeds Form A limits."),
             "clause_id": "ORDER-2026-03-13-REG-LIMIT"},
            {"item": "State Licence (Form B · ₹2k–5k/yr)", "status": "CONDITIONAL",
             "evidence": "Required if catering KoB applies, daily output > 100 kg/day, or document turnover exceeds ₹1.5 Cr.",
             "clause_id": "ORDER-2026-03-13-STATE-BAND"},
            {"item": "Central Licence (Form B)", "status": "INAPPLICABLE",
             "evidence": "Turnover < ₹50 Cr and single-state sales.",
             "clause_id": "FOSCOS-KOB-CENTRAL-TRIGGERS"},
            {"item": "Unresolved Eligibility Fact(s)", "status": "UNRESOLVED",
             "evidence": escalation_reason or "; ".join(missing_questions),
             "clause_id": "CONFLICT-VERBAL-VS-DOC" if conflict_reason else "KOB-CATERING-MIXED-REVIEW"},
        ])

    doc_tier = "central_licence" if pathway == "Central Licence (Form B)" else ("state_licence" if pathway == "State Licence (Form B)" else "registration")
    checklist = []
    missing_docs = []
    for d in rules["documents"][doc_tier]:
        present = d["id"] in uploaded_docs
        status = "PRESENT" if present else ("PENDING" if d["id"] == "product_fsms" else "MISSING")
        if status == "MISSING":
            missing_docs.append(d["label"])
        checklist.append({"id": d["id"], "label": d["label"], "status": status})

    authority = rules["escalation_authority"].get(state_code, rules["escalation_authority"]["DEFAULT"])
    if escalation_needed:
        draft_status = "DRAFT ON HOLD — ESCALATION REQUIRED"
    elif pathway == "UNRESOLVED" or missing_docs:
        draft_status = "DRAFT INCOMPLETE — MISSING FACTS OR DOCUMENTS"
    else:
        draft_status = "READY FOR OWNER REVIEW (NOT SUBMITTED TO FoSCoS)"

    address_value = facts.get("premises_address", "Plot 12, Sample Nagar, Lucknow, UP — 226001")
    address_label = VERIFIED_ADDRESS_LABEL if premises_ocr_verified else UNVERIFIED_ADDRESS_LABEL

    mock_draft = {
        "watermark": "DRAFT ONLY — NOT SUBMITTED TO FoSCoS PORTAL · NOT AN APPROVAL",
        "form": form_type,
        "status": draft_status,
        "premises_address_verified": premises_ocr_verified,
        "premises_address_label": address_label,
        "fields": {
            "business_name": facts.get("business_name", "Meena Snacks (Fictional)"),
            "applicant_name": facts.get("applicant_name", "Meena Devi · Proprietor"),
            "kind_of_business": primary_kob.replace("_", " ").title(),
            "food_category": facts.get("food_category", "Savouries & Namkeen (Ready-to-eat)"),
            "premises_address": address_value,
            "premises_address_status": address_label,
            "annual_turnover": _format_inr(turnover),
            "daily_capacity": f"{daily_kg:g} kg/day" if daily_kg is not None else "UNRESOLVED",
            "govt_fee_tier": fee_inr,
            "attachments_summary": (
                f"{len(uploaded_docs)} uploaded · "
                + (f"{len(missing_docs)} missing" if missing_docs else "Checklist complete")
            ),
        },
    }

    escalation_note = None
    if escalation_needed or facts.get("force_escalation"):
        if conflict_reason:
            open_q = (
                f"Verbal turnover ({_format_inr(turnover)}) conflicts with uploaded GST/turnover document "
                f"({_format_inr(doc_turnover)}). Which figure governs Form A vs State Licence (Form B) eligibility?"
            )
            evidence_gap = f"Turnover mismatch: verbal {_format_inr(turnover)} vs document {_format_inr(doc_turnover)}."
        elif occ_catering == "ambiguous":
            open_q = (
                "Does intermittent local event catering alongside packaged namkeen manufacturing "
                "require a State Licence (Form B) across the entire unit, or can manufacturing remain under Form A?"
            )
            evidence_gap = "Catering frequency and scale unconfirmed; post-2026 advisories conflict on sub-₹1.5 Cr catering."
        else:
            open_q = "Please clarify applicable tier given the conflicting/ambiguous facts above."
            evidence_gap = escalation_reason or "Eligibility ambiguity flagged for official clarification."

        escalation_note = {
            "to": authority,
            "known_facts": (
                f"Business: {mock_draft['fields']['business_name']} ({state_code}), "
                f"Primary KoB: {primary_kob}, Stated Turnover: {_format_inr(turnover)}, "
                f"Daily Output: {mock_draft['fields']['daily_capacity']}"
                if turnover is not None
                else "Turnover pending"
            ),
            "evidence_gap": evidence_gap,
            "rule_citation": rules["source_order"],
            "clause_ids": [c["clause_id"] for c in clause_citations],
            "issue": escalation_reason or "Eligibility ambiguity requires official clarification.",
            "open_question": open_q,
            "action_until_answered": "Mock draft remains ON HOLD; no submission advice given.",
        }

    # Structured versioned Fact Store for Step 2 read-back UI
    fact_store = [
        {
            "key": "state",
            "label": "State",
            "value": state_code,
            "source": fact_sources.get("state", "Voice"),
            "status": "CONFIRMED",
        },
        {
            "key": "primary_kob",
            "label": "Primary Activity",
            "value": primary_kob.replace("_", " ").title(),
            "source": fact_sources.get("primary_kob", "Voice"),
            "status": "CONFIRMED",
        },
        {
            "key": "annual_turnover_inr",
            "label": "Annual Turnover",
            "value": _format_inr(turnover) if turnover is not None else "MISSING",
            "source": fact_sources.get("annual_turnover_inr", "Voice"),
            "status": "CONFLICT" if conflict_reason else ("CONFIRMED" if turnover is not None else "MISSING"),
        },
        {
            "key": "daily_capacity_kg",
            "label": "Daily Capacity",
            "value": f"{daily_kg:g} kg/day" if daily_kg is not None else "MISSING (kg/day?)",
            "source": fact_sources.get("daily_capacity_kg", "Voice"),
            "status": "CONFIRMED" if daily_kg is not None else "MISSING",
        },
        {
            "key": "occasional_catering",
            "label": "Catering Activity",
            "value": occ_catering.upper(),
            "source": fact_sources.get("occasional_catering", "Voice"),
            "status": "AMBIGUOUS" if occ_catering == "ambiguous" else ("CONFIRMED" if occ_catering in ("yes", "no") else "MISSING"),
        },
    ]
    if doc_turnover is not None:
        fact_store.append({
            "key": "doc_turnover_inr",
            "label": "Uploaded Bill Turnover",
            "value": _format_inr(doc_turnover),
            "source": "OCR",
            "status": "CONFLICT" if conflict_reason else "MATCHED",
        })

    if escalation_needed:
        hinglish_summary = (
            f"Abhi aapka draft ON HOLD hai kyunki: {escalation_reason} "
            f"Hamne {authority} ke liye ek Escalation Note tayyar kiya hai."
        )
    elif pathway == "UNRESOLVED":
        hinglish_summary = f"Final pathway lock karne ke liye pehle yeh batayein: {' '.join(missing_questions)}"
    else:
        hinglish_summary = (
            f"1 April 2026 ke FSSAI rule ke mutabik aapke liye {pathway} ({fee_inr}) laagu hota hai. "
            + (f"Abhi yeh documents baaki hain: {', '.join(missing_docs)}." if missing_docs else "Saare zaroori documents uplabdh hain; aap mock draft review kar sakte hain.")
        )

    next_question = _build_next_question(
        turnover, daily_kg, primary_kob, occ_catering,
        interstate_ecom, export_central, conflict_reason, missing_docs,
    )

    return {
        "rule_version": rules["version"],
        "doc_id": rules["doc_id"],
        "pathway": pathway,
        "form_type": form_type,
        "fee_inr": fee_inr,
        "source": rules["source_order"],
        "effective_date": rules["effective_date"],
        "clause_citations": clause_citations,
        "diffs": diffs,
        "fact_store": fact_store,
        "missing_questions": missing_questions,
        "next_question": next_question,
        "conflict_detected": bool(conflict_reason),
        "conflict_reason": conflict_reason,
        "escalation_needed": escalation_needed,
        "refusal_message": refusal_message,
        "decision_pack": decision_pack,
        "checklist": checklist,
        "missing_docs": missing_docs,
        "mock_draft": mock_draft,
        "escalation_note": escalation_note,
        "hinglish_summary": hinglish_summary,
    }
