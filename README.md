# Sekhi — Voice-First FSSAI Registration & Licence Navigator

Voice-first Government Interface Navigator for **EY Techathon 7.0 · Mission III (AI for every business) · Problem Statement 3**.  
Scoped strictly to **one regulatory journey**: determining FSSAI Registration (Form A) vs State Licence (Form B) vs Central Licence (Form B) for a food business, grounded in **FSSAI F.No. RCD-01002/1/2021-Regulatory-FSSAI-Part(1)** (Gazette 10 March 2026; Order 13 March 2026, effective 1 April 2026) and the **FoSCoS Kind of Business (KoB) Eligibility Matrix**.

## Key Capabilities
- **Mobile-First 4-Step Voice Wizard (`frontend/src/screens/FssaiNavigatorScreen.jsx`):** Matches the final Slide 14 wireframes with full responsive desktop support:
  1. **Speak** — Hinglish & 11-language intake, animated waveform + circular `MIC` button, `LIVE TRANSCRIPT (SARVAM STT)`, 5 PS3 demo presets + Devanagari `"अस्सी लाख"` preset.
  2. **Confirm & Clarify** — Fact Store v2 with source tags, mandatory read-back check (`Listen Read-back`), lookalike number alert (`18` vs `80 lakh`), single `NEXT RULE-NEEDED QUESTION` card, `old → new` audit log, and inline fact corrector.
  3. **Decision Pack** — Grounded schema-validated explainer, 4-status table (`APPLICABLE / CONDITIONAL / INAPPLICABLE / UNRESOLVED`) with clause IDs, dynamic checklist, and **Consent-Gated Document Upload + OCR Panel**.
  4. **Draft & Escalation** — Watermarked Form A / Form B Mock Draft (premises address labeled `User-stated · unverified pending Address Proof OCR`), draft-stage-only identity fields, structured **UP FSDA / FoSCoS Helpdesk** Escalation Note, and downloadable PDF exports.
- **Consent-Gated Document Upload & OCR (`backend/app/routers/documents.py`, `backend/app/services/document_ocr.py`):**
  - Supports Photo ID, Passport Photo, Premises Address Proof, and GST/Turnover Bill.
  - Explicit consent required before upload (`400` if missing); full 12-digit Aadhaar numbers masked (`XXXX-XXXX-1234`); raw file bytes discarded immediately.
  - Instant **delete-on-request** (`DELETE /api/documents/{session_id}/{doc_id}` and session purge).
  - Low-confidence / blurry scans flag **`RE_UPLOAD`** with `extracted_fields: {}` and `auto_filled: false` (never auto-fills drafts).
  - **Verbal-vs-doc conflict detection** (> ₹1 lakh delta) halts the draft (`ON HOLD`) and triggers UP FSDA escalation.
- **Grounded LLM Explainer (`backend/app/services/grounded_explainer.py`):** Strictly downstream of `fssai_rule_engine.py` with a strict JSON schema & semantic consistency validator (blocks contradicting pathway/fee/form verdicts, hallucinated clause IDs, or forbidden claims like "approved", "submitted", "Aadhaar OTP", "bank account", "password"). Cleanly falls back to the deterministic grounded template when no API key is configured.
- **Multilingual Flow (11 Wired Sarvam Languages):** `en-IN`, `hi-IN`, `bn-IN`, `ta-IN`, `te-IN`, `mr-IN`, `gu-IN`, `kn-IN`, `ml-IN`, `pa-IN`, `od-IN` (`Saaras STT` → Translate via `/api/fssai/parse-multilingual` → deterministic rules → `Bulbul TTS`). Includes a transparent offline canonical fallback so native scripts like Devanagari `"अस्सी लाख"` work even without `SARVAM_API_KEY`, while keeping raw `parse_hinglish_utterance` untouched for honest stress-eval disclosure.
- **Watermarked PDF Export (`backend/app/services/pdf_exporter.py`):** Pure-Python PDF 1.4 generator (`POST /api/fssai/export/pdf`) supporting `full_pack`, `decision_pack`, `mock_draft` (with diagonal watermark + unverified address label), and `escalation_note`.
- **Privacy Guardrails (`backend/app/services/privacy_guard.py`):** Never asks for bank details, Aadhaar OTP, or passwords; PII sanitizer redacts accidental sensitive text; raw voice audio discarded immediately after transcription (`audio_retained: false`); permanent red `DRAFT ONLY — NOT SUBMITTED TO FoSCoS` banner on every screen and PDF page.

## Verified Evaluation & Test Suite
- `python -m pytest -v`: **21 / 21** passing (`backend/tests/` — all 12 original tests + 9 new tests for OCR consent/RE-UPLOAD/conflict/delete, grounded explainer validator, Devanagari multilingual canonicalization, all 4 PDF exports, and privacy/PII redaction).
- `python run_eval.py`: **30 / 30** encoded rule-matrix checks (**`0.64 ms`** pure engine median).
- `python run_stress_eval.py`: **15 / 16** adversarial & cliff-boundary stress tests (6/6 lookalikes, 4/4 compounds/negation, 5/5 exact `₹1.5 Cr / 100 kg / ₹50 Cr` boundaries; **1 disclosed failure**: raw Latin-only regex parser returns `None` on native Devanagari `"अस्सी लाख"` without upstream translation).
- `npm run build`: clean Vite production bundle.

## Setup & Running
### 1. Backend (FastAPI + Sarvam AI)
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate | macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python -m pytest -v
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
