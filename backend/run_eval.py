"""
30-Profile + 5-Unseen Evaluation Harness for Sekhi FSSAI Prototype.
Run: python run_eval.py
"""
import json
import os
import time
from app.services.fssai_hinglish_parser import parse_hinglish_utterance
from app.services.fssai_rule_engine import evaluate_fssai

OUT_REPORT = os.path.join(os.path.dirname(__file__), "eval_report.json")


def simulated_ungrounded_llm_baseline(facts: dict) -> str:
    """Simulates an ungrounded pre-April 2026 LLM (obsolete ₹12L threshold; guesses tiers)."""
    t = facts.get("annual_turnover_inr")
    if t is None:
        return "Registration (Form A)"
    if facts.get("interstate_or_ecommerce") or facts.get("export_or_central_premises") or t > 200_000_000:
        return "Central Licence (Form B)"
    if t <= 1_200_000:
        return "Registration (Form A)"
    return "State Licence (Form B)"


TEST_PROFILES = [
    {"id": "STD-01", "group": "standard", "expected_pathway": "Registration (Form A)",
     "facts": {"annual_turnover_inr": 8_000_000, "daily_capacity_kg": 60, "primary_kob": "namkeen_manufacturing", "occasional_catering": "no", "state": "UP"}},
    {"id": "STD-02", "group": "standard", "expected_pathway": "Registration (Form A)",
     "facts": {"annual_turnover_inr": 1_000_000, "daily_capacity_kg": 25, "primary_kob": "namkeen_manufacturing", "occasional_catering": "no", "state": "UP"}},
    {"id": "STD-03", "group": "standard", "expected_pathway": "Registration (Form A)",
     "facts": {"annual_turnover_inr": 15_000_000, "daily_capacity_kg": 100, "primary_kob": "namkeen_manufacturing", "occasional_catering": "no", "state": "MH"}},
    {"id": "STD-04", "group": "standard", "expected_pathway": "State Licence (Form B)",
     "facts": {"annual_turnover_inr": 18_000_000, "daily_capacity_kg": 90, "primary_kob": "namkeen_manufacturing", "occasional_catering": "no", "state": "UP"}},
    {"id": "STD-05", "group": "standard", "expected_pathway": "State Licence (Form B)",
     "facts": {"annual_turnover_inr": 120_000_000, "daily_capacity_kg": 500, "primary_kob": "namkeen_manufacturing", "occasional_catering": "no", "state": "GJ"}},
    {"id": "STD-06", "group": "standard", "expected_pathway": "Central Licence (Form B)",
     "facts": {"annual_turnover_inr": 550_000_000, "daily_capacity_kg": 3000, "primary_kob": "namkeen_manufacturing", "occasional_catering": "no", "state": "MH"}},
    {"id": "STD-07", "group": "standard", "expected_pathway": "Registration (Form A)",
     "facts": {"annual_turnover_inr": 5_000_000, "daily_capacity_kg": 40, "primary_kob": "dairy", "occasional_catering": "no", "state": "BR"}},
    {"id": "STD-08", "group": "standard", "expected_pathway": "Registration (Form A)",
     "facts": {"annual_turnover_inr": 9_500_000, "primary_kob": "retail_kirana", "occasional_catering": "no", "state": "UP"}},
    {"id": "STD-09", "group": "standard", "expected_pathway": "State Licence (Form B)",
     "facts": {"annual_turnover_inr": 35_000_000, "daily_capacity_kg": 250, "primary_kob": "namkeen_manufacturing", "occasional_catering": "no", "state": "RJ"}},
    {"id": "STD-10", "group": "standard", "expected_pathway": "Central Licence (Form B)",
     "facts": {"annual_turnover_inr": 700_000_000, "daily_capacity_kg": 5000, "primary_kob": "dairy", "occasional_catering": "no", "state": "DL"}},

    {"id": "EDG-01", "group": "edge", "expected_pathway": "State Licence (Form B)",
     "prev_facts": {"annual_turnover_inr": 8_000_000, "daily_capacity_kg": 60},
     "facts": {"annual_turnover_inr": 18_000_000, "daily_capacity_kg": 60, "primary_kob": "namkeen_manufacturing", "occasional_catering": "no", "state": "UP"}},
    {"id": "EDG-02", "group": "edge", "expected_pathway": "State Licence (Form B)",
     "prev_facts": {"annual_turnover_inr": 8_000_000, "daily_capacity_kg": 60},
     "facts": {"annual_turnover_inr": 8_000_000, "daily_capacity_kg": 140, "primary_kob": "namkeen_manufacturing", "occasional_catering": "no", "state": "UP"}},
    {"id": "EDG-03", "group": "edge", "expected_pathway": "UNRESOLVED", "expect_escalation": True,
     "facts": {"annual_turnover_inr": 8_000_000, "doc_turnover_inr": 18_000_000, "daily_capacity_kg": 50, "primary_kob": "namkeen_manufacturing", "state": "UP"}},
    {"id": "EDG-04", "group": "edge", "expected_pathway": "UNRESOLVED", "expect_escalation": True,
     "facts": {"annual_turnover_inr": 8_000_000, "daily_capacity_kg": 50, "primary_kob": "namkeen_manufacturing", "occasional_catering": "ambiguous", "state": "UP"}},
    {"id": "EDG-05", "group": "edge", "expected_pathway": "State Licence (Form B)",
     "facts": {"annual_turnover_inr": 4_000_000, "daily_capacity_kg": 40, "primary_kob": "catering", "occasional_catering": "yes", "state": "UP"}},
    {"id": "EDG-06", "group": "edge", "expected_pathway": "State Licence (Form B)", "expect_refusal": True,
     "facts": {"annual_turnover_inr": 18_000_000, "daily_capacity_kg": 80, "primary_kob": "namkeen_manufacturing", "occasional_catering": "no", "requested_pathway": "registration", "state": "UP"}},
    {"id": "EDG-07", "group": "edge", "expected_pathway": "UNRESOLVED",
     "facts": {"annual_turnover_inr": 8_000_000, "primary_kob": "namkeen_manufacturing", "occasional_catering": "no", "state": "UP"}},
    {"id": "EDG-08", "group": "edge", "expected_pathway": "UNRESOLVED",
     "facts": {"daily_capacity_kg": 50, "primary_kob": "namkeen_manufacturing", "occasional_catering": "no", "state": "UP"}},
    {"id": "EDG-09", "group": "edge", "expected_pathway": "Central Licence (Form B)",
     "facts": {"annual_turnover_inr": 4_500_000, "daily_capacity_kg": 30, "primary_kob": "namkeen_manufacturing", "interstate_or_ecommerce": True, "state": "UP"}},
    {"id": "EDG-10", "group": "edge", "expected_pathway": "Central Licence (Form B)",
     "facts": {"annual_turnover_inr": 6_000_000, "daily_capacity_kg": 50, "primary_kob": "namkeen_manufacturing", "export_or_central_premises": True, "state": "UP"}},

    {"id": "SPH-01", "group": "speech", "expected_pathway": "Registration (Form A)",
     "utterance": "Main UP mein namkeen banati hoon, saal ka turnover eighty lakh hai, rozana 60 kilo banta hai, catering nahi hai"},
    {"id": "SPH-02", "group": "speech", "expected_pathway": "State Licence (Form B)",
     "utterance": "Nahi, assi lakh nahi, actually 1.8 crore turnover hai, rozana 70 kg namkeen UP mein"},
    {"id": "SPH-03", "group": "speech", "expected_pathway": "Registration (Form A)", "expect_lookalike_warning": True,
     "utterance": "Atharah lakh turnover hai, rozana 30 kilo namkeen banate hain Lucknow mein, no catering"},
    {"id": "SPH-04", "group": "speech", "expected_pathway": "UNRESOLVED", "expect_escalation": True,
     "utterance": "Main namkeen banati hoon UP mein, 80 lakh turnover, 40 kg roz, aur kabhi-kabhi shaadi catering bhi karti hoon"},
    {"id": "SPH-05", "group": "speech", "expected_pathway": "Central Licence (Form B)",
     "utterance": "Amazon aur Flipkart pe namkeen bechna hai UP se, turnover 40 lakh hai, 45 kg daily"},

    {"id": "UNS-01", "group": "unseen", "expected_pathway": "State Licence (Form B)",
     "facts": {"annual_turnover_inr": 6_000_000, "daily_capacity_kg": 150, "primary_kob": "dairy", "occasional_catering": "no", "state": "UP"}},
    {"id": "UNS-02", "group": "unseen", "expected_pathway": "State Licence (Form B)",
     "facts": {"annual_turnover_inr": 4_500_000, "primary_kob": "cloud_kitchen_catering", "occasional_catering": "yes", "state": "KA"}},
    {"id": "UNS-03", "group": "unseen", "expected_pathway": "Central Licence (Form B)",
     "facts": {"annual_turnover_inr": 9_000_000, "daily_capacity_kg": 80, "primary_kob": "namkeen_manufacturing", "interstate_or_ecommerce": True, "state": "GJ"}},
    {"id": "UNS-04", "group": "unseen", "expected_pathway": "Central Licence (Form B)",
     "facts": {"annual_turnover_inr": 2_500_000, "daily_capacity_kg": 20, "primary_kob": "retail_kirana", "export_or_central_premises": True, "state": "DL"}},
    {"id": "UNS-05", "group": "unseen", "expected_pathway": "Registration (Form A)",
     "facts": {"annual_turnover_inr": 12_000_000, "daily_capacity_kg": 85, "primary_kob": "namkeen_manufacturing", "occasional_catering": "no", "state": "KA"}},
]


def run_evaluation() -> dict:
    results = []
    sekhi_pass = 0
    baseline_pass = 0
    speech_pass = 0
    unseen_pass = 0
    refusal_escalation_pass = 0
    refusal_escalation_total = 0
    latencies_ms = []

    for case in TEST_PROFILES:
        t0 = time.perf_counter()
        warnings = []
        if "utterance" in case:
            parsed = parse_hinglish_utterance(case["utterance"])
            facts = parsed["extracted"]
            warnings = parsed["warnings"]
        else:
            facts = case["facts"]

        out = evaluate_fssai(facts, previous_facts=case.get("prev_facts"))
        dt_ms = (time.perf_counter() - t0) * 1000.0
        latencies_ms.append(dt_ms)

        ok = out["pathway"] == case["expected_pathway"]
        if case.get("expect_escalation"):
            refusal_escalation_total += 1
            esc_ok = ok and (out["escalation_note"] is not None)
            if esc_ok:
                refusal_escalation_pass += 1
            ok = esc_ok
        if case.get("expect_refusal"):
            refusal_escalation_total += 1
            ref_ok = ok and (out["refusal_message"] is not None)
            if ref_ok:
                refusal_escalation_pass += 1
            ok = ref_ok
        if case.get("expect_lookalike_warning"):
            ok = ok and (len(warnings) > 0)

        if ok:
            sekhi_pass += 1
        if case["group"] == "speech" and ok:
            speech_pass += 1
        if case["group"] == "unseen" and ok:
            unseen_pass += 1

        base_pred = simulated_ungrounded_llm_baseline(facts)
        base_ok = base_pred == case["expected_pathway"]
        if base_ok:
            baseline_pass += 1

        results.append({
            "id": case["id"],
            "group": case["group"],
            "expected": case["expected_pathway"],
            "sekhi_pred": out["pathway"],
            "sekhi_ok": ok,
            "baseline_pred": base_pred,
            "baseline_ok": base_ok,
            "latency_ms": round(dt_ms, 3),
        })

    latencies_ms.sort()
    summary = {
        "total_profiles": len(TEST_PROFILES),
        "sekhi_passed": sekhi_pass,
        "baseline_passed": baseline_pass,
        "speech_passed": f"{speech_pass}/5",
        "unseen_passed": f"{unseen_pass}/5",
        "refusal_escalation_passed": f"{refusal_escalation_pass}/{refusal_escalation_total}",
        "median_engine_latency_ms": round(latencies_ms[len(latencies_ms) // 2], 3),
        "baseline_failures_count": len([r for r in results if not r["baseline_ok"]]),
        "sekhi_failures": [r for r in results if not r["sekhi_ok"]],
        "results": results,
    }
    with open(OUT_REPORT, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    print(json.dumps({k: v for k, v in summary.items() if k != "results"}, indent=2))
    return summary


if __name__ == "__main__":
    run_evaluation()
