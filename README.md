# Sekhi — Voice-First FSSAI Registration & Licence Navigator

Voice-first Government Interface Navigator for **EY Techathon 7.0 · Mission III (AI for every business) · Problem Statement 3**.  
Scoped strictly to **one regulatory journey**: determining FSSAI Registration (Form A) vs State Licence (Form B) vs Central Licence (Form B) for a food business, grounded in **FSSAI F.No. RCD-01002/1/2021-Regulatory-FSSAI-Part(1)** (Gazette 10 March 2026; Order 13 March 2026, effective 1 April 2026) and the **FoSCoS Kind of Business (KoB) Eligibility Matrix**.

## Key Capabilities
- **Multilingual Sarvam AI Stack (11 Languages Wired):** `en-IN`, `hi-IN`, `bn-IN`, `ta-IN`, `te-IN`, `mr-IN`, `gu-IN`, `kn-IN`, `ml-IN`, `pa-IN`, `od-IN` (`Saaras STT` · `Bulbul TTS` · `Translate`). Demoed and stress-tested first in **Hinglish** for the fictional UP namkeen persona (*Meena Snacks*).
- **Hinglish Voice & Numeral Parser (`backend/app/services/fssai_hinglish_parser.py`):** Extracts annual turnover (`lakh`/`crore`), daily output (`kg/L per day`), state, KoB, catering ambiguity, and mid-flow corrections (`"Nahi, 80 lakh nahi, 1.8 crore hai"`), while flagging phonetic lookalikes (`18` vs `80 lakh`, `15` vs `50`, `13` vs `30`) for mandatory read-back.
- **Deterministic FSSAI Rule Engine (`backend/app/services/fssai_rule_engine.py`):** Separates deterministic eligibility logic from natural-language explanation; outputs `APPLICABLE / CONDITIONAL / INAPPLICABLE / UNRESOLVED` Decision Packs, dynamic Form A/B checklists, `old → new` fact diffs, watermarked Mock Drafts (`NOT SUBMITTED TO FoSCoS`), and structured **UP FSDA / FoSCoS Helpdesk** Escalation Notes (flagging ambiguous sub-₹1.5 Cr catering rather than guessing).
- **Verified Evaluation & Stress Suite:**
  - `pytest`: **12 / 12** passing (`backend/tests/`).
  - `python run_eval.py`: **30 / 30** encoded rule-matrix checks (**`0.438 ms`** pure engine median).
  - `python run_stress_eval.py`: **15 / 16** adversarial & cliff-boundary stress tests (6/6 lookalikes, 4/4 compounds/negation, 5/5 exact `₹1.5 Cr / 100 kg / ₹50 Cr` boundaries; **1 disclosed failure**: native Devanagari `"अस्सी लाख"` requires Sarvam Translate upstream).
  - **Measured FastAPI ASGI latency (n=50, `backend/stress_report.json`):** `GET /api/health` p50 `1.98 ms` · `POST /api/fssai/parse` p50 `2.75 ms` (p95 `19.3 ms`) · `POST /api/fssai/evaluate` p50 `2.75 ms` (p95 `21.0 ms`).
- **Accessible Voice-First UI (`frontend/src/screens/FssaiNavigatorScreen.jsx`):** Speech/text intake, 5 one-click PS3 demo scenarios, read-back confirmation, audio playback (`Listen`), and accessible tables/forms.

## Setup & Verification

### 1. Backend (FastAPI + Sarvam AI)
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate | macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
pytest -v
python run_eval.py
python run_stress_eval.py
uvicorn app.main:app --reload --port 8000
```

### 2. Frontend (React + Vite)
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`.

## Guardrails
- `SARVAM_API_KEY` stays strictly on the backend (`backend/.env`).
- Never submits applications to FoSCoS, never collects bank details/OTPs/passwords, and never claims regulatory approval or compliance certification.
