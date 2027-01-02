import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { DocumentUploadPanel } from '../components/DocumentUploadPanel';
import {
  evaluateFssaiJourney,
  exportFssaiPdf,
  parseFssaiMultilingual,
  requestStt,
} from '../services/api';

const INITIAL_FACTS = {
  business_name: 'Meena Snacks (Fictional)',
  applicant_name: 'Meena Devi · Proprietor',
  premises_address: 'Plot 12, Sample Nagar, Lucknow, UP — 226001',
  premises_address_verified: false,
  food_category: 'Savouries & Namkeen (Ready-to-eat)',
  state: 'UP',
  primary_kob: 'namkeen_manufacturing',
  annual_turnover_inr: 8000000,
  daily_capacity_kg: null,
  occasional_catering: 'ambiguous',
  interstate_or_ecommerce: false,
  export_or_central_premises: false,
  requested_pathway: null,
  doc_turnover_inr: null,
  uploaded_docs: ['photo_id'],
  fact_sources: {
    state: 'Voice',
    primary_kob: 'Voice',
    annual_turnover_inr: 'Voice',
    daily_capacity_kg: 'Missing',
    occasional_catering: 'Voice',
  },
  force_escalation: false,
};

const DEMO_PRESETS = [
  {
    id: 'wireframe_default',
    label: 'Meena Snacks (Slide 14 Demo)',
    utterance:
      'Main UP mein namkeen banati hoon. Saal ka turnover eighty lakh hai, aur kabhi-kabhi shaadi catering bhi karti hoon.',
    facts: { ...INITIAL_FACTS },
  },
  {
    id: 'happy_form_a',
    label: 'Form A Ready (₹80L, 60 kg/day)',
    utterance:
      'Main UP mein namkeen banati hoon, turnover 80 lakh hai, rozana 60 kilo banta hai, catering nahi hai.',
    facts: {
      ...INITIAL_FACTS,
      daily_capacity_kg: 60,
      occasional_catering: 'no',
      fact_sources: {
        state: 'Voice',
        primary_kob: 'Voice',
        annual_turnover_inr: 'Voice',
        daily_capacity_kg: 'Voice',
        occasional_catering: 'Voice',
      },
    },
  },
  {
    id: 'changed_fact',
    label: '1. Turnover ₹80L → ₹1.8Cr',
    utterance: 'Nahi, turnover 80 lakh nahi, 1.8 crore hai, rozana 60 kilo namkeen.',
    facts: {
      ...INITIAL_FACTS,
      annual_turnover_inr: 18000000,
      daily_capacity_kg: 60,
      occasional_catering: 'no',
      fact_sources: {
        state: 'Voice',
        primary_kob: 'Voice',
        annual_turnover_inr: 'Voice (Corrected)',
        daily_capacity_kg: 'Voice',
        occasional_catering: 'Voice',
      },
    },
  },
  {
    id: 'missing_info',
    label: '2. Missing kg/day & Proof',
    utterance: 'Main UP mein namkeen banati hoon, turnover 80 lakh hai.',
    facts: {
      ...INITIAL_FACTS,
      daily_capacity_kg: null,
      occasional_catering: 'no',
      uploaded_docs: ['photo_id'],
    },
  },
  {
    id: 'refusal',
    label: '4. Refusal (₹1.8Cr wants ₹100 Reg.)',
    utterance: 'Mera turnover 1.8 crore hai, mujhe 100 wala registration chahiye.',
    facts: {
      ...INITIAL_FACTS,
      annual_turnover_inr: 18000000,
      daily_capacity_kg: 80,
      occasional_catering: 'no',
      requested_pathway: 'registration',
    },
  },
  {
    id: 'devanagari',
    label: 'हिंदी: अस्सी लाख (Native Script)',
    utterance: 'मैं यूपी में नमकीन बनाती हूँ, टर्नओवर अस्सी लाख है, रोज़ाना 60 किलो',
    facts: null, // runs through real /api/fssai/parse-multilingual
  },
];

const STEPS = [
  { id: 1, short: 'Speak', barLabel: 'Step 1 of 4 · Speak' },
  { id: 2, short: 'Confirm', barLabel: 'Step 2 of 4 · Confirm & Clarify' },
  { id: 3, short: 'Decision', barLabel: 'Step 3 of 4 · Decision Pack' },
  { id: 4, short: 'Draft', barLabel: 'Step 4 of 4 · Draft & Escalation' },
];

const WAVE_HEIGHTS = [18, 34, 48, 26, 42, 20, 36, 14];

const KOB_OPTIONS = [
  { value: 'namkeen_manufacturing', label: 'Namkeen / Snack Manufacturing' },
  { value: 'dairy', label: 'Dairy Processing' },
  { value: 'catering', label: 'Catering / Event Food' },
  { value: 'cloud_kitchen_catering', label: 'Cloud Kitchen / Tiffin Delivery' },
  { value: 'retail_kirana', label: 'Retail / Kirana Store' },
];

const STATE_OPTIONS = [
  { value: 'UP', label: 'Uttar Pradesh (UP)' },
  { value: 'MH', label: 'Maharashtra (MH)' },
  { value: 'KA', label: 'Karnataka (KA)' },
  { value: 'DL', label: 'Delhi (DL)' },
  { value: 'GJ', label: 'Gujarat (GJ)' },
  { value: 'RJ', label: 'Rajasthan (RJ)' },
  { value: 'BR', label: 'Bihar (BR)' },
];

function formatInr(amount) {
  if (amount === null || amount === undefined || Number.isNaN(amount)) return 'MISSING';
  return `₹${Number(amount).toLocaleString('en-IN')}`;
}

function statusClass(status) {
  const s = (status || '').toUpperCase();
  if (s === 'APPLICABLE' || s === 'PRESENT' || s === 'CONFIRMED' || s === 'MATCHED') {
    return 'status-pill status-applicable';
  }
  if (s === 'CONDITIONAL' || s === 'PENDING' || s === 'AMBIGUOUS') {
    return 'status-pill status-conditional';
  }
  if (s === 'UNRESOLVED' || s === 'MISSING' || s === 'CONFLICT' || s === 'RE_UPLOAD') {
    return 'status-pill status-unresolved';
  }
  return 'status-pill status-inapplicable';
}

function makeSessionId() {
  if (typeof crypto !== 'undefined' && crypto.randomUUID) {
    return `sekhi-${crypto.randomUUID().slice(0, 10)}`;
  }
  return `sekhi-${Date.now().toString(36)}`;
}

export function FssaiNavigatorScreen({
  languageCode,
  isSpeaking,
  onSpeak,
  step,
  onStepChange,
}) {
  const sessionId = useMemo(() => makeSessionId(), []);
  const [utterance, setUtterance] = useState(DEMO_PRESETS[0].utterance);
  const [facts, setFacts] = useState(INITIAL_FACTS);
  const [previousFacts, setPreviousFacts] = useState(null);
  const [result, setResult] = useState(null);
  const [warnings, setWarnings] = useState([]);
  const [privacyWarnings, setPrivacyWarnings] = useState([]);
  const [translationMeta, setTranslationMeta] = useState(null);
  const [statusNote, setStatusNote] = useState('');
  const [isRecording, setIsRecording] = useState(false);
  const [audioDiscardedNote, setAudioDiscardedNote] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [confirmed, setConfirmed] = useState(false);
  const [showCorrector, setShowCorrector] = useState(false);
  const [showTypeBox, setShowTypeBox] = useState(true);
  const [showOcrPanel, setShowOcrPanel] = useState(false);
  const [ocrConsent, setOcrConsent] = useState(false);
  const [ocrDocs, setOcrDocs] = useState([]);
  const [exportStatus, setExportStatus] = useState('');
  const [isExporting, setIsExporting] = useState(false);

  const mediaRecorderRef = useRef(null);
  const streamRef = useRef(null);
  const chunksRef = useRef([]);
  const ocrAnchorRef = useRef(null);

  const stopMediaStream = useCallback(() => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((tr) => tr.stop());
      streamRef.current = null;
    }
  }, []);

  useEffect(() => stopMediaStream, [stopMediaStream]);

  const runEvaluation = useCallback(
    async (nextFacts, prevFacts = null, lang = languageCode) => {
      setIsSubmitting(true);
      try {
        const data = await evaluateFssaiJourney(nextFacts, prevFacts, lang, true);
        setResult(data);
        setStatusNote('');
      } catch (err) {
        setStatusNote(err.message || 'Could not reach FSSAI rule service.');
      } finally {
        setIsSubmitting(false);
      }
    },
    [languageCode]
  );

  useEffect(() => {
    runEvaluation(INITIAL_FACTS, null, languageCode);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const parseAndApply = async (rawText, goToStep = 2) => {
    if (!rawText.trim()) return;
    setIsSubmitting(true);
    setStatusNote('');
    try {
      const parsed = await parseFssaiMultilingual(rawText, languageCode);
      const nextSources = { ...(facts.fact_sources || {}) };
      for (const k of Object.keys(parsed.extracted || {})) {
        nextSources[k] =
          parsed.translation_mode === 'sarvam_translate'
            ? 'Sarvam STT/Translate'
            : parsed.translation_mode === 'offline_canonical_fallback'
              ? 'Offline Canonical'
              : 'Voice';
      }
      const nextFacts = {
        ...facts,
        ...parsed.extracted,
        requested_pathway: parsed.extracted?.requested_pathway ?? null,
        fact_sources: nextSources,
      };
      setPreviousFacts(facts);
      setFacts(nextFacts);
      setWarnings(parsed.warnings || []);
      setPrivacyWarnings(parsed.privacy_warnings || []);
      setTranslationMeta({
        mode: parsed.translation_mode,
        note: parsed.translation_note,
        canonicalText: parsed.canonical_text,
        detectedLanguage: parsed.detected_language,
      });
      setConfirmed(false);
      await runEvaluation(nextFacts, facts);
      if (goToStep) onStepChange(goToStep);
    } catch (err) {
      setStatusNote(err.message || 'Failed to parse utterance.');
    } finally {
      setIsSubmitting(false);
    }
  };

  const handlePreset = async (preset, jumpToStep = null) => {
    setUtterance(preset.utterance);
    setWarnings([]);
    setPrivacyWarnings([]);
    setTranslationMeta(null);
    if (!preset.facts) {
      await parseAndApply(preset.utterance, jumpToStep ?? 2);
      return;
    }
    setPreviousFacts(facts);
    setFacts(preset.facts);
    setConfirmed(false);
    await runEvaluation(preset.facts, facts);
    if (jumpToStep) onStepChange(jumpToStep);
  };

  const handleMicToggle = async () => {
    if (isRecording) {
      if (mediaRecorderRef.current && mediaRecorderRef.current.state === 'recording') {
        mediaRecorderRef.current.stop();
      }
      setIsRecording(false);
      return;
    }

    setStatusNote('');
    setAudioDiscardedNote('');

    // Prefer MediaRecorder -> backend Sarvam Saaras STT (with immediate raw-audio discard)
    const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (navigator.mediaDevices?.getUserMedia && typeof MediaRecorder !== 'undefined') {
      try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        streamRef.current = stream;
        chunksRef.current = [];
        const recorder = new MediaRecorder(stream);
        mediaRecorderRef.current = recorder;

        recorder.ondataavailable = (ev) => {
          if (ev.data && ev.data.size > 0) chunksRef.current.push(ev.data);
        };

        recorder.onstop = async () => {
          stopMediaStream();
          const blob = new Blob(chunksRef.current, { type: recorder.mimeType || 'audio/webm' });
          chunksRef.current = [];
          if (!blob.size) return;
          setIsSubmitting(true);
          try {
            const stt = await requestStt(blob, languageCode, 'fssai_step1');
            const text = stt.transcript || stt.english_text || '';
            setAudioDiscardedNote(
              stt.privacy_note || 'Raw voice audio discarded immediately after transcription.'
            );
            if (text) {
              setUtterance(text);
              await parseAndApply(text, 2);
            }
          } catch (err) {
            setIsSubmitting(false);
            // Graceful fallback when SARVAM_API_KEY is missing (503)
            if (err.status === 503 && SpeechRec) {
              setStatusNote('Sarvam API key not set — switching to browser speech recognition.');
              startBrowserSpeech(SpeechRec);
            } else {
              setStatusNote(
                'Sarvam STT unavailable (missing API key in backend/.env). Type Hinglish / Hindi below or pick a demo scenario.'
              );
              setAudioDiscardedNote('Audio buffer discarded locally (never uploaded or retained).');
            }
          }
        };

        recorder.start();
        setIsRecording(true);
        return;
      } catch {
        stopMediaStream();
        if (SpeechRec) {
          startBrowserSpeech(SpeechRec);
          return;
        }
        setStatusNote('Microphone permission denied or unavailable — type below or use a demo case.');
        return;
      }
    }

    if (SpeechRec) {
      startBrowserSpeech(SpeechRec);
      return;
    }

    setStatusNote('Microphone unavailable in this browser — type Hinglish/Hindi below or pick a demo case.');
  };

  const startBrowserSpeech = (SpeechRec) => {
    const rec = new SpeechRec();
    rec.lang = languageCode === 'en-IN' ? 'en-IN' : languageCode;
    rec.interimResults = false;
    setIsRecording(true);
    rec.onresult = async (ev) => {
      const transcript = ev.results?.[0]?.[0]?.transcript || '';
      setIsRecording(false);
      setAudioDiscardedNote('Raw voice audio processed ephemerally and discarded immediately.');
      if (transcript.trim()) {
        setUtterance(transcript);
        await parseAndApply(transcript, 2);
      }
    };
    rec.onerror = () => {
      setIsRecording(false);
      setStatusNote('Browser mic unavailable here — type Hinglish or pick a demo scenario below.');
    };
    rec.onend = () => setIsRecording(false);
    rec.start();
  };

  const updateFactField = async (patch, sourceLabel = 'Manual', rerun = true) => {
    const nextSources = { ...(facts.fact_sources || {}) };
    for (const k of Object.keys(patch)) {
      nextSources[k] = sourceLabel;
    }
    const nextFacts = { ...facts, ...patch, fact_sources: nextSources };
    setPreviousFacts(facts);
    setFacts(nextFacts);
    if (rerun) {
      await runEvaluation(nextFacts, facts);
    }
  };

  const handleDocumentProcessed = async (record) => {
    setOcrDocs((prev) => [record, ...prev]);

    // Strict safety invariant: NEVER auto-fill drafts on RE_UPLOAD!
    if (record.ocr_status === 'RE_UPLOAD') {
      return;
    }

    const nextUploaded = Array.from(new Set([...(facts.uploaded_docs || []), record.doc_type]));
    const patch = { uploaded_docs: nextUploaded };
    const ext = record.extracted_fields || {};

    if (record.doc_type === 'premises_proof' && ext.premises_address) {
      patch.premises_address_verified = true;
    }
    if (ext.doc_turnover_inr !== undefined && ext.doc_turnover_inr !== null) {
      patch.doc_turnover_inr = ext.doc_turnover_inr;
    }

    await updateFactField(patch, 'OCR', true);
  };

  const handleDocumentDeleted = async (doc) => {
    const remaining = ocrDocs.filter((d) => d.doc_id !== doc.doc_id);
    setOcrDocs(remaining);

    const stillHasType = remaining.some(
      (d) => d.doc_type === doc.doc_type && d.ocr_status === 'OK'
    );
    const nextUploaded = stillHasType
      ? facts.uploaded_docs
      : facts.uploaded_docs.filter((id) => id !== doc.doc_type);

    const stillHasTurnover = remaining.find(
      (d) => d.ocr_status === 'OK' && d.extracted_fields?.doc_turnover_inr !== undefined
    );

    const nextFacts = {
      ...facts,
      uploaded_docs: nextUploaded,
      premises_address_verified:
        doc.doc_type === 'premises_proof' && !stillHasType
          ? false
          : facts.premises_address_verified,
      doc_turnover_inr: stillHasTurnover
        ? stillHasTurnover.extracted_fields.doc_turnover_inr
        : null,
    };
    setPreviousFacts(facts);
    setFacts(nextFacts);
    await runEvaluation(nextFacts, facts);
  };

  const handleAllDocumentsDeleted = async () => {
    setOcrDocs([]);
    const nextFacts = {
      ...facts,
      uploaded_docs: [],
      premises_address_verified: false,
      doc_turnover_inr: null,
    };
    setPreviousFacts(facts);
    setFacts(nextFacts);
    await runEvaluation(nextFacts, facts);
  };

  const toggleChecklistDoc = async (docId) => {
    const has = facts.uploaded_docs.includes(docId);
    const nextDocs = has
      ? facts.uploaded_docs.filter((d) => d !== docId)
      : [...facts.uploaded_docs, docId];
    await updateFactField(
      {
        uploaded_docs: nextDocs,
        premises_address_verified:
          docId === 'premises_proof' && !has ? false : facts.premises_address_verified,
      },
      'Checklist Toggle',
      true
    );
  };

  const handlePdfExport = async (exportType) => {
    setIsExporting(true);
    setExportStatus('');
    try {
      const { filename } = await exportFssaiPdf(facts, previousFacts, exportType, languageCode);
      setExportStatus(`Downloaded ${filename} (watermarked DRAFT ONLY).`);
    } catch (err) {
      setExportStatus(err.message || 'PDF export failed.');
    } finally {
      setIsExporting(false);
    }
  };

  const jumpToUpload = () => {
    onStepChange(3);
    setShowOcrPanel(true);
    setTimeout(() => {
      ocrAnchorRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }, 80);
  };

  const currentStepMeta = STEPS.find((s) => s.id === step) || STEPS[0];
  const readBackHeadline = `Turnover ${
    facts.annual_turnover_inr ? `₹${(facts.annual_turnover_inr / 100000).toFixed(facts.annual_turnover_inr % 100000 === 0 ? 0 : 1)} lakh` : 'MISSING'
  }, ${facts.state} ${facts.primary_kob.replace(/_/g, ' ').split(' ')[0]} — sahi hai?`;

  const stepRightMeta =
    step === 1
      ? isRecording
        ? 'Listening · Audio ephemeral'
        : 'Hinglish · Mic Ready'
      : step === 2
        ? 'Fact Store v2'
        : step === 3
          ? `Rule Engine v${result?.rule_version || '2026.04'}`
          : result?.escalation_needed
            ? 'ON HOLD'
            : result?.missing_docs?.length
              ? 'INCOMPLETE'
              : 'REVIEW READY';

  const listenTextForStep =
    step === 1
      ? 'Apne food business ke baare mein bataiye. Turnover, state, aur rozana kitna kilo banta hai.'
      : step === 2
        ? readBackHeadline + (result?.next_question ? ` ${result.next_question.question}` : '')
        : step === 3
          ? result?.explanation?.summary || result?.hinglish_summary || readBackHeadline
          : result?.escalation_note
            ? `Draft ON HOLD. Escalation note ready for ${result.escalation_note.to}. ${result.escalation_note.open_question}`
            : `Draft only, not submitted to FoSCoS. ${result?.hinglish_summary || ''}`;

  const draftBadgeText = result?.escalation_needed
    ? 'DRAFT ON HOLD'
    : result?.pathway === 'UNRESOLVED' || result?.missing_docs?.length
      ? 'DRAFT INCOMPLETE'
      : 'READY FOR REVIEW';

  return (
    <div className="wizard-shell">
      {/* Slide 14 Stepper Rail (Mobile & Desktop) */}
      <nav className="wizard-stepper" aria-label="FSSAI 4-step wizard progress">
        {STEPS.map((s) => {
          const isActive = s.id === step;
          const isDone = s.id < step;
          return (
            <button
              key={s.id}
              type="button"
              className={`step-node ${isActive ? 'is-active' : ''} ${isDone ? 'is-done' : ''}`}
              aria-current={isActive ? 'step' : undefined}
              onClick={() => onStepChange(s.id)}
            >
              <span className="step-num">{isDone ? '✓' : s.id}</span>
              <span className="step-name">{s.short}</span>
            </button>
          );
        })}
      </nav>

      {/* Main Wizard Card */}
      <section className="wizard-card" aria-label={currentStepMeta.barLabel}>
        {/* Slide 14 Step Bar */}
        <div className="wizard-step-bar">
          <span className="step-bar-left">{currentStepMeta.barLabel}</span>
          <div className="step-bar-right">
            <span className="step-bar-meta">{stepRightMeta}</span>
            <button
              type="button"
              className={`btn-listen-pill ${isSpeaking ? 'is-playing' : ''}`}
              onClick={() => onSpeak(listenTextForStep)}
              aria-pressed={isSpeaking}
            >
              {isSpeaking ? 'Stop Audio' : step === 2 ? 'Listen Read-back' : step === 3 ? 'Listen Summary' : step === 4 ? 'Listen Draft' : 'Listen (HI)'}
            </button>
          </div>
        </div>

        {/* PERMANENT RED DRAFT BANNER (Slide 14, 19, Guardrail #6) */}
        <div className="watermark-banner-permanent" role="status">
          DRAFT ONLY — NOT SUBMITTED TO FoSCoS PORTAL · NOT AN APPROVAL
        </div>

        <div className="wizard-body">
          {/* ============ STEP 1: SPEAK (Hinglish & 11-Lang Intake) ============ */}
          {step === 1 && (
            <div className="step-pane step-pane--speak">
              <div className="speak-hero-col">
                <div className="prompt-block">
                  <h1 className="prompt-title">&ldquo;Apne food business ke baare mein bataiye&rdquo;</h1>
                  <p className="prompt-subtitle">
                    Tell us what you make, where you sell, and annual turnover. Works in Hinglish &amp; 11 wired Indian languages.
                  </p>
                </div>

                {/* Animated Waveform + Big Circular MIC */}
                <div className={`mic-stage-card ${isRecording ? 'is-listening' : ''}`}>
                  <div className="waveform-bars" aria-hidden="true">
                    {WAVE_HEIGHTS.map((h, i) => (
                      <span
                        key={i}
                        className="wave-bar"
                        style={{
                          height: `${h}px`,
                          animationDelay: `${i * 0.09}s`,
                        }}
                      />
                    ))}
                  </div>
                  <button
                    type="button"
                    className={`mic-circle-btn ${isRecording ? 'is-recording' : ''}`}
                    onClick={handleMicToggle}
                    aria-pressed={isRecording}
                    aria-label={isRecording ? 'Stop listening' : 'Tap microphone to speak'}
                  >
                    {isRecording ? 'STOP' : 'MIC'}
                  </button>
                  <div className="mic-stage-label">
                    {isRecording ? 'Listening... Tap to stop & extract' : 'Tap MIC to speak · Raw audio discarded after STT'}
                  </div>
                </div>
              </div>

              <div className="speak-detail-col">
                {/* Live Transcript Card (Slide 14 amber box) */}
                <div className="transcript-card">
                  <div className="transcript-eyebrow">
                    LIVE TRANSCRIPT (SARVAM STT)
                    {translationMeta?.mode && translationMeta.mode !== 'passthrough' && (
                      <span className="mini-tag">
                        {translationMeta.mode === 'sarvam_translate' ? 'Sarvam Translate' : 'Offline Fallback'}
                      </span>
                    )}
                  </div>
                  {showTypeBox ? (
                    <textarea
                      id="hinglish-input"
                      aria-label="Spoken or typed business description"
                      rows={3}
                      className="transcript-textarea"
                      value={utterance}
                      onChange={(e) => setUtterance(e.target.value)}
                      placeholder="e.g., Main UP mein namkeen banati hoon, turnover 80 lakh hai..."
                    />
                  ) : (
                    <p className="transcript-quote">&ldquo;{utterance}&rdquo;</p>
                  )}
                  {translationMeta?.canonicalText && translationMeta.mode !== 'passthrough' && (
                    <div className="field-hint" style={{ marginTop: '0.35rem' }}>
                      <strong>Canonical facts text:</strong> {translationMeta.canonicalText}
                    </div>
                  )}
                </div>

                {audioDiscardedNote && (
                  <div className="privacy-micro-note" role="status">
                    {audioDiscardedNote}
                  </div>
                )}

                {statusNote && (
                  <div className="notice-box notice-warning" role="status">
                    {statusNote}
                  </div>
                )}

                {privacyWarnings.length > 0 && (
                  <div className="notice-box notice-error" role="alert">
                    <strong>Privacy Guardrail Triggered:</strong> {privacyWarnings.join(' ')}
                  </div>
                )}

                {/* Quick Demo Scenarios */}
                <div className="demo-strip">
                  <div className="demo-strip-label">Quick Demo Scenarios (PS3 + Native Script):</div>
                  <div className="demo-chip-row">
                    {DEMO_PRESETS.map((preset) => (
                      <button
                        key={preset.id}
                        type="button"
                        className="btn btn-secondary btn-chip"
                        onClick={() => handlePreset(preset, preset.id === 'devanagari' ? 2 : null)}
                      >
                        {preset.label}
                      </button>
                    ))}
                  </div>
                </div>

                <div className="privacy-guard-strip">
                  Never asks for bank details, Aadhaar OTP, or passwords · Session-only data
                </div>

                <div className="wizard-actions-stack">
                  <button
                    type="button"
                    className="btn btn-wizard-primary"
                    disabled={isSubmitting || !utterance.trim()}
                    onClick={() => parseAndApply(utterance, 2)}
                  >
                    {isSubmitting ? 'Extracting Facts...' : 'Continue to Fact Check'}
                  </button>
                  <div className="wizard-actions-split">
                    <button
                      type="button"
                      className="btn btn-wizard-secondary"
                      onClick={() => setShowTypeBox((v) => !v)}
                    >
                      {showTypeBox ? 'Hide Text Editor' : 'Type Instead'}
                    </button>
                    <button
                      type="button"
                      className="btn btn-wizard-secondary"
                      onClick={jumpToUpload}
                    >
                      Upload Document (OCR)
                    </button>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* ============ STEP 2: CONFIRM & CLARIFY (Fact Store v2) ============ */}
          {step === 2 && (
            <div className="step-pane step-pane--confirm">
              <div className="confirm-head-block">
                <h1 className="confirm-headline">&ldquo;{readBackHeadline}&rdquo;</h1>
                {warnings.length > 0 && (
                  <div className="notice-box notice-warning" role="alert">
                    <strong>Lookalike Number Alert:</strong> {warnings.join(' ')}
                  </div>
                )}
                {privacyWarnings.length > 0 && (
                  <div className="notice-box notice-error" role="alert">
                    <strong>Privacy Guardrail:</strong> {privacyWarnings.join(' ')}
                  </div>
                )}
                {translationMeta?.note && translationMeta.mode !== 'passthrough' && (
                  <div className="notice-box notice-info" role="status">
                    {translationMeta.note}
                  </div>
                )}
                {result?.diffs?.length > 0 && (
                  <div className="diff-audit-banner" role="status">
                    <strong>Fact Change Audit (old → new):</strong> {result.diffs.join(' · ')}
                  </div>
                )}
              </div>

              <div className="desktop-two-col">
                {/* Fact Store Table Card (Slide 14 style) */}
                <div className="clean-card">
                  <div className="card-section-title">EXTRACTED FACTS (FACT STORE v2)</div>
                  <div className="fact-list">
                    {(result?.fact_store || []).map((row) => (
                      <div key={row.key} className="fact-row">
                        <div className="fact-row-label">
                          <span>{row.label}</span>
                          <small className="fact-source-tag">{row.source}</small>
                        </div>
                        <div className="fact-row-val">
                          {row.status === 'CONFIRMED' || row.status === 'MATCHED' ? (
                            <span className="fact-val-strong">{row.value}</span>
                          ) : (
                            <span className={statusClass(row.status)}>{row.value}</span>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>

                {/* Next Rule-Needed Question + Inline Corrector */}
                <div className="confirm-side-stack">
                  {result?.next_question ? (
                    <div className="ask-blue-card" role="region" aria-label="Next rule-needed question">
                      <div className="ask-eyebrow">NEXT RULE-NEEDED QUESTION</div>
                      <div className="ask-question">&ldquo;{result.next_question.question}&rdquo;</div>
                      <p className="ask-reason">{result.next_question.reason}</p>

                      {/* One-tap quick answers for missing facts */}
                      <div className="quick-answer-row">
                        {result.next_question.field === 'daily_capacity_kg' && (
                          <>
                            <button
                              type="button"
                              className="btn btn-secondary btn-chip"
                              onClick={() => updateFactField({ daily_capacity_kg: 60 }, 'User Answer')}
                            >
                              60 kg/day (≤100)
                            </button>
                            <button
                              type="button"
                              className="btn btn-secondary btn-chip"
                              onClick={() => updateFactField({ daily_capacity_kg: 120 }, 'User Answer')}
                            >
                              120 kg/day (&gt;100)
                            </button>
                          </>
                        )}
                        {result.next_question.field === 'occasional_catering' && (
                          <>
                            <button
                              type="button"
                              className="btn btn-secondary btn-chip"
                              onClick={() => updateFactField({ occasional_catering: 'no' }, 'User Answer')}
                            >
                              No catering
                            </button>
                            <button
                              type="button"
                              className="btn btn-secondary btn-chip"
                              onClick={() => updateFactField({ occasional_catering: 'yes' }, 'User Answer')}
                            >
                              Regular catering
                            </button>
                            <button
                              type="button"
                              className="btn btn-secondary btn-chip"
                              onClick={() => updateFactField({ occasional_catering: 'ambiguous' }, 'User Answer')}
                            >
                              Unsure (Escalate)
                            </button>
                          </>
                        )}
                        {result.next_question.field === 'doc_turnover_inr' && (
                          <button
                            type="button"
                            className="btn btn-secondary btn-chip"
                            onClick={() => onStepChange(4)}
                          >
                            View UP FSDA Escalation
                          </button>
                        )}
                        {result.next_question.field === 'premises_proof' && (
                          <button
                            type="button"
                            className="btn btn-secondary btn-chip"
                            onClick={jumpToUpload}
                          >
                            Upload Premises Proof
                          </button>
                        )}
                      </div>
                    </div>
                  ) : (
                    <div className="notice-box notice-success">
                      <strong>All rule-needed facts confirmed!</strong> Ready to inspect your 4-status Decision Pack.
                    </div>
                  )}

                  {/* Inline Fact Corrector */}
                  {showCorrector && (
                    <div className="clean-card" aria-label="Edit extracted facts">
                      <div className="card-section-title">CORRECT ANY FACT (LOGS OLD → NEW)</div>
                      <div className="form-grid-2">
                        <div className="field">
                          <label htmlFor="edit-turnover">Annual Turnover (INR)</label>
                          <input
                            id="edit-turnover"
                            type="text"
                            inputMode="numeric"
                            value={facts.annual_turnover_inr ?? ''}
                            onChange={(e) => {
                              const raw = e.target.value.replace(/[^0-9]/g, '');
                              updateFactField(
                                { annual_turnover_inr: raw ? Number(raw) : null },
                                'Edited',
                                false
                              );
                            }}
                            onBlur={() => runEvaluation(facts, previousFacts)}
                          />
                        </div>
                        <div className="field">
                          <label htmlFor="edit-capacity">Daily Output (kg/L per day)</label>
                          <input
                            id="edit-capacity"
                            type="text"
                            inputMode="decimal"
                            value={facts.daily_capacity_kg ?? ''}
                            onChange={(e) => {
                              const raw = e.target.value.replace(/[^0-9.]/g, '');
                              updateFactField(
                                { daily_capacity_kg: raw ? Number(raw) : null },
                                'Edited',
                                false
                              );
                            }}
                            onBlur={() => runEvaluation(facts, previousFacts)}
                          />
                        </div>
                        <div className="field">
                          <label htmlFor="edit-state">State</label>
                          <select
                            id="edit-state"
                            value={facts.state}
                            onChange={(e) => updateFactField({ state: e.target.value }, 'Edited')}
                          >
                            {STATE_OPTIONS.map((opt) => (
                              <option key={opt.value} value={opt.value}>
                                {opt.label}
                              </option>
                            ))}
                          </select>
                        </div>
                        <div className="field">
                          <label htmlFor="edit-kob">Kind of Business (KoB)</label>
                          <select
                            id="edit-kob"
                            value={facts.primary_kob}
                            onChange={(e) => updateFactField({ primary_kob: e.target.value }, 'Edited')}
                          >
                            {KOB_OPTIONS.map((opt) => (
                              <option key={opt.value} value={opt.value}>
                                {opt.label}
                              </option>
                            ))}
                          </select>
                        </div>
                        <div className="field">
                          <label htmlFor="edit-catering">Occasional Catering</label>
                          <select
                            id="edit-catering"
                            value={facts.occasional_catering}
                            onChange={(e) =>
                              updateFactField({ occasional_catering: e.target.value }, 'Edited')
                            }
                          >
                            <option value="no">No catering</option>
                            <option value="yes">Yes — regular catering</option>
                            <option value="ambiguous">Occasional / ambiguous (Escalate)</option>
                          </select>
                        </div>
                        <div className="field">
                          <label htmlFor="edit-request-pathway">Requested Pathway</label>
                          <select
                            id="edit-request-pathway"
                            value={facts.requested_pathway || ''}
                            onChange={(e) =>
                              updateFactField(
                                { requested_pathway: e.target.value || null },
                                'Edited'
                              )
                            }
                          >
                            <option value="">Auto (let rules decide)</option>
                            <option value="registration">I want ₹100 Form A (test refusal)</option>
                          </select>
                        </div>
                      </div>
                      <label className="checkbox-label" htmlFor="edit-interstate">
                        <input
                          id="edit-interstate"
                          type="checkbox"
                          checked={facts.interstate_or_ecommerce}
                          onChange={(e) =>
                            updateFactField({ interstate_or_ecommerce: e.target.checked }, 'Edited')
                          }
                        />
                        <span>Inter-state sales or e-commerce (Amazon/Flipkart)</span>
                      </label>
                      <button
                        type="button"
                        className="btn btn-secondary"
                        style={{ marginTop: '0.35rem' }}
                        onClick={() => runEvaluation(facts, previousFacts)}
                      >
                        Re-run Deterministic Rules
                      </button>
                    </div>
                  )}
                </div>
              </div>

              <div className="wizard-actions-split wizard-actions-bottom">
                <button
                  type="button"
                  className="btn btn-wizard-secondary"
                  aria-expanded={showCorrector}
                  onClick={() => setShowCorrector((v) => !v)}
                >
                  {showCorrector ? 'Hide Fact Editor' : 'Correct a fact'}
                </button>
                <button
                  type="button"
                  className="btn btn-wizard-primary"
                  onClick={async () => {
                    setConfirmed(true);
                    await runEvaluation(facts, previousFacts);
                    onStepChange(3);
                  }}
                >
                  {confirmed ? 'View Decision Pack →' : 'Sahi hai · Answer Next'}
                </button>
              </div>
            </div>
          )}

          {/* ============ STEP 3: 4-STATUS DECISION PACK & OCR ============ */}
          {step === 3 && result && (
            <div className="step-pane step-pane--decision">
              {result.refusal_message && (
                <div className="notice-box notice-error" role="alert">
                  <strong>Requirement Not Met:</strong> {result.refusal_message}
                </div>
              )}

              {result.conflict_detected && (
                <div className="notice-box notice-error" role="alert">
                  <strong>Verbal vs Document Conflict Detected:</strong> {result.conflict_reason}
                </div>
              )}

              {/* Grounded Explainer Box (strictly downstream of rule engine) */}
              <div
                className={`explainer-card ${
                  result.escalation_needed
                    ? 'explainer-card--hold'
                    : result.pathway === 'UNRESOLVED'
                      ? 'explainer-card--warn'
                      : ''
                }`}
                role="region"
                aria-label="Grounded explanation"
              >
                <div className="explainer-head">
                  <span className="explainer-verdict">
                    {result.pathway} ({result.fee_inr})
                  </span>
                  <span className="schema-badge">
                    {result.explanation?.schema_valid ? '✓ Schema Validated' : 'Deterministic'} ·{' '}
                    {result.explanation?.explainer_mode === 'grounded_llm'
                      ? 'Grounded LLM'
                      : 'Rule Template Fallback'}
                  </span>
                </div>
                <p className="explainer-summary">
                  {result.explanation?.summary || result.hinglish_summary}
                </p>
                {result.explanation?.next_step && (
                  <p className="field-hint" style={{ marginTop: '0.35rem' }}>
                    <strong>Next Action:</strong> {result.explanation.next_step}
                  </p>
                )}
              </div>

              <div className="desktop-two-col">
                {/* 4-Status Decision Pack */}
                <div className="clean-card">
                  <div className="card-section-title">PATHWAY &amp; REQUIREMENT STATUS</div>
                  <div className="req-list">
                    {result.decision_pack.map((row) => (
                      <div key={row.item} className="req-item">
                        <div className="req-item-text">
                          <div className="req-item-title">{row.item}</div>
                          <div className="req-item-ev">{row.evidence}</div>
                        </div>
                        <span className={statusClass(row.status)}>{row.status}</span>
                      </div>
                    ))}
                  </div>
                </div>

                {/* Dynamic Document Checklist */}
                <div className="clean-card">
                  <div className="card-section-title">
                    DOCUMENT CHECKLIST ({result.form_type})
                  </div>
                  <div className="checklist-stack">
                    {result.checklist.map((doc) => (
                      <label key={doc.id} className="checklist-row" htmlFor={`chk-${doc.id}`}>
                        <input
                          id={`chk-${doc.id}`}
                          type="checkbox"
                          checked={facts.uploaded_docs.includes(doc.id)}
                          onChange={() => toggleChecklistDoc(doc.id)}
                        />
                        <span className="checklist-row-label">{doc.label}</span>
                        <span className={statusClass(doc.status)}>{doc.status}</span>
                      </label>
                    ))}
                  </div>
                </div>
              </div>

              {/* Official Source Citation Pill */}
              <div className="source-pill">
                <strong>Official Source:</strong> {result.source}
                {result.clause_citations?.length > 0 && (
                  <span className="clause-chip-row">
                    {result.clause_citations.map((c) => (
                      <span key={c.clause_id} className="clause-chip">
                        {c.clause_id} ({c.effective_date})
                      </span>
                    ))}
                  </span>
                )}
              </div>

              {/* Document Upload + OCR Panel */}
              <div ref={ocrAnchorRef}>
                {showOcrPanel && (
                  <DocumentUploadPanel
                    sessionId={sessionId}
                    verbalTurnoverInr={facts.annual_turnover_inr}
                    documents={ocrDocs}
                    consentGiven={ocrConsent}
                    onConsentChange={setOcrConsent}
                    onDocumentProcessed={handleDocumentProcessed}
                    onDocumentDeleted={handleDocumentDeleted}
                    onAllDocumentsDeleted={handleAllDocumentsDeleted}
                  />
                )}
              </div>

              <div className="wizard-actions-split wizard-actions-bottom">
                <button
                  type="button"
                  className="btn btn-wizard-secondary"
                  aria-expanded={showOcrPanel}
                  onClick={() => {
                    const next = !showOcrPanel;
                    setShowOcrPanel(next);
                    if (next) {
                      setTimeout(() => ocrAnchorRef.current?.scrollIntoView({ behavior: 'smooth' }), 60);
                    }
                  }}
                >
                  {showOcrPanel ? 'Hide OCR Upload' : 'Upload Doc (OCR)'}
                </button>
                <button
                  type="button"
                  className="btn btn-wizard-primary"
                  onClick={() => onStepChange(4)}
                >
                  View Draft / Escalate
                </button>
              </div>
            </div>
          )}

          {/* ============ STEP 4: WATERMARKED MOCK DRAFT & UP FSDA ESCALATION ============ */}
          {step === 4 && result && (
            <div className="step-pane step-pane--draft">
              <div className="desktop-two-col">
                {/* Watermarked Form A / Form B Mock Draft */}
                <div className="clean-card draft-card-watermarked">
                  <div className="draft-diagonal-watermark" aria-hidden="true">
                    DRAFT ONLY · NOT SUBMITTED
                  </div>
                  <div className="draft-card-head">
                    <span className="card-section-title" style={{ margin: 0 }}>
                      {result.mock_draft.form === 'ON HOLD'
                        ? 'FORM A / B MOCK DRAFT'
                        : `${result.mock_draft.form.toUpperCase()} MOCK DRAFT`}
                    </span>
                    <span className={statusClass(result.escalation_needed ? 'UNRESOLVED' : result.missing_docs.length ? 'PENDING' : 'APPLICABLE')}>
                      {draftBadgeText}
                    </span>
                  </div>

                  <dl className="draft-kv-list">
                    <div className="draft-kv-row">
                      <dt>Business / Trade Name</dt>
                      <dd>{result.mock_draft.fields.business_name}</dd>
                    </div>
                    <div className="draft-kv-row">
                      <dt>Applicant Name &amp; Role</dt>
                      <dd>{result.mock_draft.fields.applicant_name}</dd>
                    </div>
                    <div className="draft-kv-row">
                      <dt>Kind of Business</dt>
                      <dd>{result.mock_draft.fields.kind_of_business}</dd>
                    </div>
                    <div className="draft-kv-row">
                      <dt>Food Category</dt>
                      <dd>{result.mock_draft.fields.food_category}</dd>
                    </div>
                    <div className="draft-kv-row">
                      <dt>Turnover / Output</dt>
                      <dd>
                        {formatInr(facts.annual_turnover_inr)} · {result.mock_draft.fields.daily_capacity}
                      </dd>
                    </div>
                    <div className="draft-kv-row">
                      <dt>Premises ({facts.state})</dt>
                      <dd>
                        <div>{result.mock_draft.fields.premises_address}</div>
                        <div
                          className={
                            result.mock_draft.premises_address_verified
                              ? 'address-verified-tag'
                              : 'address-unverified-tag'
                          }
                        >
                          {result.mock_draft.premises_address_label}
                        </div>
                      </dd>
                    </div>
                    <div className="draft-kv-row">
                      <dt>Govt Fee Tier</dt>
                      <dd>{result.mock_draft.fields.govt_fee_tier}</dd>
                    </div>
                    <div className="draft-kv-row">
                      <dt>Attachments</dt>
                      <dd>{result.mock_draft.fields.attachments_summary}</dd>
                    </div>
                  </dl>

                  {/* Draft-stage-only identity fields (Slide 8 data minimization) */}
                  <details className="draft-edit-details">
                    <summary>Edit Draft Applicant &amp; Premises Details (requested only at draft stage)</summary>
                    <div className="form-stack" style={{ marginTop: '0.65rem' }}>
                      <div className="field">
                        <label htmlFor="draft-bname">Business / Trade Name</label>
                        <input
                          id="draft-bname"
                          type="text"
                          value={facts.business_name}
                          onChange={(e) => updateFactField({ business_name: e.target.value }, 'Draft', false)}
                          onBlur={() => runEvaluation(facts, previousFacts)}
                        />
                      </div>
                      <div className="field">
                        <label htmlFor="draft-aname">Applicant Name &amp; Role</label>
                        <input
                          id="draft-aname"
                          type="text"
                          value={facts.applicant_name}
                          onChange={(e) => updateFactField({ applicant_name: e.target.value }, 'Draft', false)}
                          onBlur={() => runEvaluation(facts, previousFacts)}
                        />
                      </div>
                      <div className="field">
                        <label htmlFor="draft-addr">Premises Address (unverified until Address Proof OCR)</label>
                        <input
                          id="draft-addr"
                          type="text"
                          value={facts.premises_address}
                          onChange={(e) =>
                            updateFactField(
                              { premises_address: e.target.value, premises_address_verified: false },
                              'Draft',
                              false
                            )
                          }
                          onBlur={() => runEvaluation(facts, previousFacts)}
                        />
                      </div>
                    </div>
                  </details>
                </div>

                {/* UP FSDA Escalation Note & PDF Downloads */}
                <div className="confirm-side-stack">
                  {result.escalation_note ? (
                    <div className="escalation-amber-card" role="alert">
                      <div className="esc-title">ESCALATION QUERY TO UP FSDA / FoSCoS HELPDESK</div>
                      <p>
                        <strong>To:</strong> {result.escalation_note.to}
                      </p>
                      <p>
                        <strong>Verified Facts:</strong> {result.escalation_note.known_facts}
                      </p>
                      <p>
                        <strong>Evidence Gap:</strong> {result.escalation_note.evidence_gap}
                      </p>
                      <p>
                        <strong>Open Question:</strong> {result.escalation_note.open_question}
                      </p>
                      <p>
                        <strong>Action Until Answered:</strong> {result.escalation_note.action_until_answered}
                      </p>
                      <p className="field-hint" style={{ color: '#78350F', marginTop: '0.35rem' }}>
                        <strong>Citations:</strong> {(result.escalation_note.clause_ids || []).join(', ')}
                      </p>
                    </div>
                  ) : (
                    <div className="notice-box notice-success">
                      <strong>No Automatic Escalation Triggered.</strong>
                      <p style={{ margin: '0.35rem 0 0' }}>
                        Your deterministic verdict is clear under the 1 Apr 2026 rules. You can still download all
                        watermarked PDFs below or request a manual District Designated Officer query.
                      </p>
                      <button
                        type="button"
                        className="btn btn-secondary btn-chip"
                        style={{ marginTop: '0.6rem' }}
                        onClick={() => updateFactField({ force_escalation: true }, 'User Request')}
                      >
                        Generate UP FSDA Escalation Note Anyway
                      </button>
                    </div>
                  )}

                  {/* PDF Export Buttons */}
                  <div className="clean-card pdf-export-card">
                    <div className="card-section-title">DOWNLOADABLE WATERMARKED PDFs</div>
                    <div className="pdf-grid">
                      <button
                        type="button"
                        className="btn btn-wizard-primary"
                        disabled={isExporting}
                        onClick={() => handlePdfExport('full_pack')}
                      >
                        {isExporting ? 'Generating PDF...' : 'Download Decision Pack & Escalation Note (PDF)'}
                      </button>
                      <div className="pdf-sub-btns">
                        <button
                          type="button"
                          className="btn btn-wizard-secondary btn-chip"
                          disabled={isExporting}
                          onClick={() => handlePdfExport('decision_pack')}
                        >
                          Decision Pack PDF
                        </button>
                        <button
                          type="button"
                          className="btn btn-wizard-secondary btn-chip"
                          disabled={isExporting}
                          onClick={() => handlePdfExport('mock_draft')}
                        >
                          Mock Draft PDF
                        </button>
                        <button
                          type="button"
                          className="btn btn-wizard-secondary btn-chip"
                          disabled={isExporting}
                          onClick={() => handlePdfExport('escalation_note')}
                        >
                          Escalation Note PDF
                        </button>
                      </div>
                    </div>
                    {exportStatus && (
                      <p className="field-hint" role="status" style={{ marginTop: '0.5rem', fontWeight: 600 }}>
                        {exportStatus}
                      </p>
                    )}
                  </div>
                </div>
              </div>

              <div className="wizard-actions-split wizard-actions-bottom">
                <button
                  type="button"
                  className="btn btn-wizard-secondary"
                  onClick={() => {
                    setShowCorrector(true);
                    onStepChange(2);
                  }}
                >
                  Edit Facts &amp; Re-run Rules
                </button>
                <button
                  type="button"
                  className="btn btn-wizard-secondary"
                  onClick={() => onStepChange(1)}
                >
                  Start New Voice Check
                </button>
              </div>
            </div>
          )}
        </div>
      </section>
    </div>
  );
}
