"""Deterministic FSSAI Eligibility, Decision Pack & Escalation Engine."""
import json
import os
from typing import Any, Dict, List, Optional

RULES_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "fssai_rules_2026_04.json")


def load_rules() -> Dict[str, Any]:
    with open(RULES_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def evaluate_fssai(facts: Dict[str, Any], previous_facts: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Deterministically evaluate FSSAI eligibility, 4-status Decision Pack, Checklist, Mock Draft & Escalation."""
    rules = load_rules()
    th = rules["thresholds"]
    fees = rules["fees_inr_per_year"]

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

    diffs: List[str] = []
    if previous_facts:
        for key in ["annual_turnover_inr", "daily_capacity_kg", "primary_kob", "occasional_catering", "interstate_or_ecommerce"]:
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

    if conflict_reason:
        pathway = "UNRESOLVED"
        escalation_needed = True
        escalation_reason = conflict_reason
    elif export_central or interstate_ecom or (turnover is not None and turnover > th["state_max_turnover_inr"]):
        pathway = "Central Licence (Form B)"
        form_type = "Form B (Central)"
        fee_inr = f"₹{fees['central_licence']}/yr"
    elif occ_catering == "ambiguous":
        pathway = "UNRESOLVED"
        escalation_needed = True
        escalation_reason = "Mixed Kind of Business: namkeen manufacturing + occasional event catering (post-2026 advisories conflict on sub-₹1.5 Cr catering; flagged for UP FSDA clarification)."
    elif occ_catering == "yes" or primary_kob in rules["catering_kobs"]:
        if turnover is not None and turnover <= th["state_max_turnover_inr"]:
            pathway = "State Licence (Form B)"
            form_type = "Form B (State)"
            fee_inr = f"₹{fees['state_licence']}/yr"
    elif turnover is None:
        pathway = "UNRESOLVED"
    elif turnover > th["registration_max_turnover_inr"] or (daily_kg is not None and daily_kg > th["registration_max_daily_kg"]):
        pathway = "State Licence (Form B)"
        form_type = "Form B (State)"
        fee_inr = f"₹{fees['state_licence']}/yr"
    elif primary_kob in ("namkeen_manufacturing", "dairy") and daily_kg is None:
        pathway = "UNRESOLVED"
    else:
        pathway = "Registration (Form A)"
        form_type = "Form A (Registration)"
        fee_inr = f"₹{fees['registration']}/yr"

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
        }
    ]

    if pathway == "Registration (Form A)":
        decision_pack.extend([
            {"item": "FSSAI Registration (Form A · ₹100/yr)", "status": "APPLICABLE",
             "evidence": f"Turnover ₹{turnover / 100_000:.1f}L ≤ ₹1.5 Cr & output ≤ 100 kg/day (Order 13 Mar 2026)."},
            {"item": "State Licence (Form B)", "status": "INAPPLICABLE",
             "evidence": "Not required while turnover ≤ ₹1.5 Cr, output ≤ 100 kg/day, and no catering."},
            {"item": "Central Licence (Form B)", "status": "INAPPLICABLE",
             "evidence": "Turnover < ₹50 Cr and single-state operation."},
        ])
    elif pathway == "State Licence (Form B)":
        decision_pack.extend([
            {"item": "FSSAI Registration (Form A · ₹100/yr)", "status": "INAPPLICABLE",
             "evidence": "Ineligible: exceeds ₹1.5 Cr turnover, >100 kg/day capacity, or Catering KoB."},
            {"item": "State Licence (Form B · ₹2k–5k/yr)", "status": "APPLICABLE",
             "evidence": "Mandatory under FoSCoS KoB Matrix & FSSAI Order 13 Mar 2026 (eff. 1 Apr 2026)."},
            {"item": "Central Licence (Form B)", "status": "INAPPLICABLE",
             "evidence": "Turnover ≤ ₹50 Cr and single-state operation."},
        ])
    elif pathway == "Central Licence (Form B)":
        decision_pack.extend([
            {"item": "FSSAI Registration (Form A)", "status": "INAPPLICABLE", "evidence": "Exceeds scope/turnover limits."},
            {"item": "State Licence (Form B)", "status": "INAPPLICABLE", "evidence": "Superseded by Central trigger."},
            {"item": "Central Licence (Form B · ₹7.5k/yr)", "status": "APPLICABLE",
             "evidence": "Triggered by >₹50 Cr turnover, multi-state/e-commerce, or export/central premises."},
        ])
    else:
        reg_cond = "CONDITIONAL" if (turnover is not None and turnover <= th["registration_max_turnover_inr"] and not interstate_ecom) else "INAPPLICABLE"
        decision_pack.extend([
            {"item": "FSSAI Registration (Form A · ₹100/yr)", "status": reg_cond,
             "evidence": "Turnover fits ≤ ₹1.5 Cr; valid IF output ≤ 100 kg/day and catering KoB is cleared." if reg_cond == "CONDITIONAL" else "Exceeds Form A limits."},
            {"item": "State Licence (Form B · ₹2k–5k/yr)", "status": "CONDITIONAL",
             "evidence": "Required if catering KoB applies or daily output > 100 kg/day."},
            {"item": "Central Licence (Form B)", "status": "INAPPLICABLE",
             "evidence": "Turnover < ₹50 Cr and single-state sales."},
            {"item": "Unresolved Eligibility Fact(s)", "status": "UNRESOLVED",
             "evidence": escalation_reason or "; ".join(missing_questions)},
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

    mock_draft = {
        "watermark": "DRAFT ONLY — NOT SUBMITTED TO FoSCoS PORTAL · NOT AN APPROVAL",
        "form": form_type,
        "status": draft_status,
        "fields": {
            "business_name": facts.get("business_name", "Meena Snacks (Fictional)"),
            "applicant_name": facts.get("applicant_name", "Meena Devi · Proprietor"),
            "kind_of_business": primary_kob.replace("_", " ").title(),
            "premises_address": facts.get("premises_address", "Plot 12, Sample Nagar, Lucknow, UP — 226001"),
            "annual_turnover": f"₹{turnover:,.0f}" if turnover is not None else "UNRESOLVED",
            "daily_capacity": f"{daily_kg:g} kg/day" if daily_kg is not None else "UNRESOLVED",
            "govt_fee_tier": fee_inr,
        },
    }

    escalation_note = None
    if escalation_needed or facts.get("force_escalation"):
        escalation_note = {
            "to": authority,
            "known_facts": (
                f"Business: {mock_draft['fields']['business_name']} ({state_code}), "
                f"Primary KoB: {primary_kob}, Stated Turnover: ₹{turnover:,.0f}" if turnover else "Turnover pending"
            ),
            "issue": escalation_reason or "Eligibility ambiguity requires official clarification.",
            "open_question": (
                "Does intermittent local event catering alongside packaged namkeen manufacturing "
                "require a State Licence (Form B) across the entire unit, or can manufacturing remain under Form A?"
                if occ_catering == "ambiguous"
                else "Please clarify applicable tier given the conflicting/ambiguous facts above."
            ),
        }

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

    return {
        "pathway": pathway,
        "form_type": form_type,
        "fee_inr": fee_inr,
        "source": rules["source_order"],
        "effective_date": rules["effective_date"],
        "diffs": diffs,
        "missing_questions": missing_questions,
        "refusal_message": refusal_message,
        "decision_pack": decision_pack,
        "checklist": checklist,
        "missing_docs": missing_docs,
        "mock_draft": mock_draft,
        "escalation_note": escalation_note,
        "hinglish_summary": hinglish_summary,
    }
