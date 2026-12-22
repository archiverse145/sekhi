# Voice-First Udyam Registration Guide (Part 1)

Mobile-first, voice-enabled Udyam registration guide for Indian MSMEs built with **React (Vite)** + **Python FastAPI** + **Sarvam AI** (TTS, STT, and real-time Indian language translation).

## Features (Part 1)
- **Screen 1 (Welcome Popup):** First-visit-only `"What is an MSME?"` modal with classification table and `"About MSME"` header reopen button.
- **Screen 2 (Existing Registration):** Options `A` (Udyam PDF/image upload or manual entry with edit/confirm), `B` (EM-II / UAM / other MSME -> re-register notice -> Screen 3), `C` (No registration -> Screen 3), `D` (Not sure -> certificate follow-up -> A, B, or C).
- **Screen 3 (Business Type):** `Micro`, `Small`, and `Medium` cards saved as unverified.
- **Screen 4 (Before You Register):** Key facts, required Section 27 MSMED Act 2006 warning checkbox, Udyam form draft link, `"Why register?"` popup, and `"Continue"`.
- **Screen 5 (What You Need) & End Summary:** Required documents overview, official portal link (`udyamregistration.gov.in`), and `"Next step coming soon."` summary.
- **Multilingual & Voice-First:** Instant `EN / हिंदी` toggle + live Sarvam translation to Bengali, Tamil, Telugu, Marathi, Gujarati, Kannada, Malayalam, Punjabi, and Odia; `"Listen"` button on every screen/popup; mic input + transcript confirmation on Screens 2 and 3; full tap fallback if voice fails or mic is denied.

## Setup

### 1. Backend (FastAPI + Sarvam AI)
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate | macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Add your SARVAM_API_KEY in backend/.env
uvicorn app.main:app --reload --port 8000
```

### 2. Frontend (React + Vite)
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`.

### 3. Deploying on Vercel (Multi-Service)
- Root `vercel.json` configures both `backend` (FastAPI) and `frontend` (Vite) services and rewrites `/api/(.*)` to `backend`.
- Add `SARVAM_API_KEY` in **Vercel Project Settings -> Environment Variables** (no `VITE_API_BASE_URL` needed when deployed together via `vercel.json`).

## Security Notes
- `SARVAM_API_KEY` stays strictly on the backend (`backend/.env` or hosting env vars) and is never placed in frontend code.
- Never collects Udyam passwords, OTPs, or Aadhaar numbers, and never claims anything is submitted, verified, or approved.
