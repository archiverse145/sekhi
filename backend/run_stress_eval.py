"""Reproducible 16-case adversarial/boundary stress suite + FastAPI ASGI latency benchmark."""
import json
import os
import statistics
import time

from fastapi.testclient import TestClient

from app.main import app
from app.services.fssai_hinglish_parser import parse_hinglish_utterance
from app.services.fssai_rule_engine import evaluate_fssai

OUT_REPORT = os.path.join(os.path.dirname(__file__), "stress_report.json")


def bench_endpoint(client: TestClient, name: str, fn, n: int = 50) -> dict:
    for _ in range(5):
        fn()
    times = []
    for _ in range(n):
        t0 = time.perf_counter()
        res = fn()
        dt = (time.perf_counter() - t0) * 1000.0
        assert res.status_code == 200, f"{name} failed: {res.status_code} {res.text}"
        times.append(dt)
    times.sort()
    return {
        "endpoint": name,
        "n": n,
        "p50_ms": round(statistics.median(times), 2),
        "p95_ms": round(times[int(0.95 * (len(times) - 1))], 2),
        "max_ms": round(times[-1], 2),
    }


STRESS_CASES = [
    {"id": "LK-18", "type": "lookalike", "text": "atharah lakh turnover hai UP namkeen 30 kg", "exp_t": 1_800_000, "exp_warn": True},
    {"id": "LK-80", "type": "lookalike", "text": "assi lakh turnover hai UP namkeen 60 kg", "exp_t": 8_000_000, "exp_warn": True},
    {"id": "LK-15", "type": "lookalike", "text": "pandrah lakh turnover hai Pune dairy 40 l", "exp_t": 1_500_000, "exp_warn": True},
    {"id": "LK-50", "type": "lookalike", "text": "pachas lakh turnover hai Delhi namkeen 50 kg", "exp_t": 5_000_000, "exp_warn": True},
    {"id": "LK-13", "type": "lookalike", "text": "13 lakh turnover hai namkeen UP 20 kg", "exp_t": 1_300_000, "exp_warn": True},
    {"id": "LK-30", "type": "lookalike", "text": "tees lakh turnover hai namkeen UP 20 kg", "exp_t": 3_000_000, "exp_warn": True},
    {"id": "CP-01", "type": "compound", "text": "ek crore assi lakh turnover UP namkeen 80 kg", "exp_t": 18_000_000, "exp_warn": False},
    {"id": "CP-02", "type": "compound", "text": "dedh crore turnover hai namkeen 100 kg UP", "exp_t": 15_000_000, "exp_warn": False},
    {"id": "CP-03", "type": "compound", "text": "dhai crore turnover hai namkeen 90 kg UP", "exp_t": 25_000_000, "exp_warn": False},
    {"id": "CP-04", "type": "correction", "text": "uhh 80 lac nahi matlab 1.8 crores turnover hai 60 kilo", "exp_t": 18_000_000, "exp_warn": False},
    {"id": "BD-T1", "type": "boundary", "facts": {"annual_turnover_inr": 15_000_000, "daily_capacity_kg": 100, "primary_kob": "namkeen_manufacturing", "occasional_catering": "no", "state": "UP"}, "exp_p": "Registration (Form A)"},
    {"id": "BD-T2", "type": "boundary", "facts": {"annual_turnover_inr": 15_000_001, "daily_capacity_kg": 100, "primary_kob": "namkeen_manufacturing", "occasional_catering": "no", "state": "UP"}, "exp_p": "State Licence (Form B)"},
    {"id": "BD-C1", "type": "boundary", "facts": {"annual_turnover_inr": 8_000_000, "daily_capacity_kg": 100.1, "primary_kob": "namkeen_manufacturing", "occasional_catering": "no", "state": "UP"}, "exp_p": "State Licence (Form B)"},
    {"id": "BD-S1", "type": "boundary", "facts": {"annual_turnover_inr": 500_000_000, "daily_capacity_kg": 500, "primary_kob": "namkeen_manufacturing", "occasional_catering": "no", "state": "UP"}, "exp_p": "State Licence (Form B)"},
    {"id": "BD-S2", "type": "boundary", "facts": {"annual_turnover_inr": 500_000_001, "daily_capacity_kg": 500, "primary_kob": "namkeen_manufacturing", "occasional_catering": "no", "state": "UP"}, "exp_p": "Central Licence (Form B)"},
    # Disclosed limitation: native Devanagari script requires Sarvam Translate before local regex parsing
    {"id": "HI-DV", "type": "devanagari", "text": "मैं यूपी में नमकीन बनाती हूँ, टर्नओवर अस्सी लाख है, रोज़ाना 60 किलो", "exp_t": 8_000_000, "exp_warn": False},
]


def main() -> None:
    client = TestClient(app)
    api_latency_ms = [
        bench_endpoint(client, "GET /api/health", lambda: client.get("/api/health")),
        bench_endpoint(client, "POST /api/fssai/parse", lambda: client.post(
            "/api/fssai/parse",
            json={"text": "Main UP mein namkeen banati hoon, turnover eighty lakh hai, rozana 60 kilo banta hai"},
        )),
        bench_endpoint(client, "POST /api/fssai/evaluate", lambda: client.post(
            "/api/fssai/evaluate",
            json={"facts": {
                "business_name": "Meena Snacks", "state": "UP",
                "primary_kob": "namkeen_manufacturing", "annual_turnover_inr": 8_000_000,
                "daily_capacity_kg": 60, "occasional_catering": "no", "uploaded_docs": ["photo_id"],
            }},
        )),
    ]

    stress_results = []
    for sc in STRESS_CASES:
        if "text" in sc:
            parsed = parse_hinglish_utterance(sc["text"])
            got_t = parsed["extracted"].get("annual_turnover_inr")
            got_w = len(parsed.get("warnings", [])) > 0
            ok = (got_t == sc["exp_t"]) and (not sc["exp_warn"] or got_w)
            stress_results.append({"id": sc["id"], "type": sc["type"], "ok": ok, "got_t": got_t, "exp_t": sc["exp_t"], "warn_triggered": got_w})
        else:
            ev = evaluate_fssai(sc["facts"])
            ok = ev["pathway"] == sc["exp_p"]
            stress_results.append({"id": sc["id"], "type": sc["type"], "ok": ok, "got_p": ev["pathway"], "exp_p": sc["exp_p"]})

    report = {
        "api_latency_ms": api_latency_ms,
        "stress_total": len(stress_results),
        "stress_passed": sum(1 for r in stress_results if r["ok"]),
        "stress_failures": [r for r in stress_results if not r["ok"]],
        "stress_results": stress_results,
    }
    with open(OUT_REPORT, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    print(json.dumps({k: v for k, v in report.items() if k != "stress_results"}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
