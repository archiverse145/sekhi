# Sekhi — Voice-First FSSAI Registration & Licence Navigator

Voice-first Government Interface Navigator for **EY Techathon 7.0 · Mission III (AI for every business) · Problem Statement 3**.  
Scoped strictly to **one regulatory journey**: determining FSSAI Registration (Form A) vs State Licence (Form B) vs Central Licence (Form B) for a food business, grounded in the **FSSAI Order dated 13 March 2026 (effective 1 April 2026)** and **FoSCoS Kind of Business (KoB) Eligibility Matrix**.

## Key Capabilities
- **Hinglish Voice & Numeral Parser (`backend/app/services/fssai_hinglish_parser.py`):** Extracts annual turnover (`lakh`/`crore`), daily output (`kg/L per day`), state, KoB, catering ambiguity, and mid-flow corrections (`"Nahi, 80 lakh nahi, 1.8 crore hai"`), while flagging phonetic lookalikes (`18` vs `80 lakh`) for mandatory read-back.
- **Deterministic FSSAI Rule Engine (`backend/app/services/fssai_rule_engine.py`):** Separates deterministic eligibility logic from natural-language explanation; outputs `APPLICABLE / CONDITIONAL / INAPPLICABLE / UNRESOLVED` Decision Packs, dynamic Form A/B checklists, `old → new` fact diffs, watermarked Mock Drafts (`NOT SUBMITTED TO FoSCoS`), and structured **UP FSDA / FoSCoS Helpdesk** Escalation Notes.
- **30-Profile + 5-Unseen Evaluation Harness (`backend/run_eval.py`):** Compares Sekhi against a simulated pre-April 2026 ungrounded LLM baseline (`₹12 lakh` threshold trap).
- **Accessible Voice-First UI (`frontend/src/screens/FssaiNavigatorScreen.jsx`):** Hinglish speech/text intake, 5 one-click demo scenarios, read-back confirmation, audio playback (`Listen`), and accessible tables/forms.

## Setup & Verification

### 1. Backend (FastAPI + Sarvam AI)
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate | macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
pytest -v
python run_eval.py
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
