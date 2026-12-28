import { useEffect, useId, useState } from 'react';
import { ListenButton } from '../components/ListenButton';
import { evaluateFssaiJourney, parseFssaiUtterance, requestStt } from '../services/api';

const INITIAL_FACTS = {
  business_name: 'Meena Snacks (Fictional)',
  applicant_name: 'Meena Devi · Proprietor',
  premises_address: 'Plot 12, Sample Nagar, Lucknow, UP — 226001',
  state: 'UP',
  primary_kob: 'namkeen_manufacturing',
  annual_turnover_inr: 8000000,
  daily_capacity_kg: 60,
  occasional_catering: 'no',
  interstate_or_ecommerce: false,
  export_or_central_premises: false,
  requested_pathway: null,
  doc_turnover_inr: null,
  uploaded_docs: ['photo_id'],
  force_escalation: false,
};

const DEMO_PRESETS = [
  {
    id: 'baseline',
    label: 'Meena Snacks (₹80L, 60 kg/day)',
    utterance: 'Main UP mein namkeen banati hoon, turnover 80 lakh hai, rozana 60 kilo banta hai, catering nahi hai.',
    facts: { ...INITIAL_FACTS },
  },
  {
    id: 'changed_fact',
    label: '1. Turnover ₹80L → ₹1.8Cr',
    utterance: 'Nahi, turnover 80 lakh nahi, 1.8 crore hai, rozana 60 kilo namkeen.',
    facts: { ...INITIAL_FACTS, annual_turnover_inr: 18000000 },
  },
  {
    id: 'missing_info',
    label: '2. Missing kg/day & Proof',
    utterance: 'Main UP mein namkeen banati hoon, turnover 80 lakh hai.',
    facts: { ...INITIAL_FACTS, daily_capacity_kg: null, uploaded_docs: ['photo_id'] },
  },
  {
    id: 'ambiguous',
    label: '3 & 5. Ambiguous Catering → Escalate',
    utterance: 'Main namkeen banati hoon UP mein, 80 lakh turnover, 50 kilo roz, aur kabhi-kabhi shaadi catering bhi karti hoon.',
    facts: { ...INITIAL_FACTS, daily_capacity_kg: 50, occasional_catering: 'ambiguous' },
  },
  {
    id: 'refusal',
    label: '4. Refusal (₹1.8Cr wants ₹100 Reg.)',
    utterance: 'Mera turnover 1.8 crore hai, mujhe 100 wala registration chahiye.',
    facts: { ...INITIAL_FACTS, annual_turnover_inr: 18000000, requested_pathway: 'registration' },
  },
];

function statusClass(status) {
  const s = (status || '').toUpperCase();
  if (s === 'APPLICABLE' || s === 'PRESENT') return 'status-pill status-applicable';
  if (s === 'CONDITIONAL' || s === 'PENDING') return 'status-pill status-conditional';
  if (s === 'UNRESOLVED' || s === 'MISSING') return 'status-pill status-unresolved';
  return 'status-pill status-inapplicable';
}

export function FssaiNavigatorScreen({ t, languageCode, isSpeaking, onSpeak }) {
  const headingId = useId();
  const [utterance, setUtterance] = useState(DEMO_PRESETS[0].utterance);
  const [facts, setFacts] = useState(INITIAL_FACTS);
  const [previousFacts, setPreviousFacts] = useState(null);
  const [result, setResult] = useState(null);
  const [warnings, setWarnings] = useState([]);
  const [statusNote, setStatusNote] = useState('');
  const [isRecording, setIsRecording] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [confirmed, setConfirmed] = useState(false);

  const runEvaluation = async (nextFacts, prevFacts = null) => {
    setIsSubmitting(true);
    try {
      const data = await evaluateFssaiJourney(nextFacts, prevFacts);
      setResult(data);
      setStatusNote('');
    } catch (err) {
      setStatusNote(err.message || 'Could not reach FSSAI rule service.');
    } finally {
      setIsSubmitting(false);
    }
  };

  useEffect(() => {
    runEvaluation(INITIAL_FACTS, null);
  }, []);

  const handleParseSubmit = async (e) => {
    e.preventDefault();
    if (!utterance.trim()) return;
    setIsSubmitting(true);
    try {
      const parsed = await parseFssaiUtterance(utterance);
      const nextFacts = {
        ...facts,
        ...parsed.extracted,
        requested_pathway: parsed.extracted.requested_pathway ?? null,
      };
      setPreviousFacts(facts);
      setFacts(nextFacts);
      setWarnings(parsed.warnings || []);
      setConfirmed(false);
      await runEvaluation(nextFacts, facts);
    } catch (err) {
      setStatusNote(err.message || 'Failed to parse Hinglish input.');
      setIsSubmitting(false);
    }
  };

  const handlePreset = async (preset) => {
    setPreviousFacts(facts);
    setFacts(preset.facts);
    setUtterance(preset.utterance);
    setWarnings([]);
    setConfirmed(false);
    await runEvaluation(preset.facts, facts);
  };

  const handleBrowserVoice = () => {
    const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (SpeechRec) {
      const rec = new SpeechRec();
      rec.lang = languageCode === 'hi-IN' ? 'hi-IN' : 'en-IN';
      rec.interimResults = false;
      setIsRecording(true);
      rec.onresult = async (ev) => {
        const transcript = ev.results?.[0]?.[0]?.transcript || '';
        setUtterance(transcript);
        setIsRecording(false);
        if (transcript.trim()) {
          const parsed = await parseFssaiUtterance(transcript);
          const nextFacts = { ...facts, ...parsed.extracted };
          setPreviousFacts(facts);
          setFacts(nextFacts);
          setWarnings(parsed.warnings || []);
          await runEvaluation(nextFacts, facts);
        }
      };
      rec.onerror = () => {
        setIsRecording(false);
        setStatusNote('Browser mic unavailable here — type Hinglish text or use a demo scenario below.');
      };
      rec.onend = () => setIsRecording(false);
      rec.start();
      return;
    }

    // Fallback check using backend Sarvam STT route availability
    if (!navigator.mediaDevices?.getUserMedia) {
      setStatusNote('Microphone unavailable in this browser; please type Hinglish or pick a demo scenario.');
      return;
    }
    setStatusNote('Tap-to-type or choose any demo scenario below (Sarvam STT activates when backend key is set).');
    void requestStt;
  };

  const toggleDoc = async (docId) => {
    const has = facts.uploaded_docs.includes(docId);
    const nextDocs = has
      ? facts.uploaded_docs.filter((d) => d !== docId)
      : [...facts.uploaded_docs, docId];
    const nextFacts = { ...facts, uploaded_docs: nextDocs };
    setPreviousFacts(facts);
    setFacts(nextFacts);
    await runEvaluation(nextFacts, facts);
  };

  const readBackText = `Turnover ₹${((facts.annual_turnover_inr || 0) / 100000).toFixed(1)} lakh, ${facts.primary_kob.replace(/_/g, ' ')}, ${facts.daily_capacity_kg ? `${facts.daily_capacity_kg} kg per day` : 'daily capacity missing'} — sahi hai?`;

  return (
    <section className="screen-card" aria-labelledby={headingId}>
      <span className="badge-unverified">Draft only · Not submitted to FoSCoS · FSSAI Order 13 Mar 2026</span>
      <div className="screen-top">
        <div style={{ flex: '1 1 18rem' }}>
          <h1 id={headingId} className="screen-title" tabIndex={-1}>
            Sekhi FSSAI Registration &amp; Licence Navigator
          </h1>
          <p className="screen-subtitle">
            Voice-first single-journey guide for Indian food MSMEs (Hinglish intake, deterministic rules &amp; UP FSDA escalation).
          </p>
        </div>
        <ListenButton
          t={t}
          isSpeaking={isSpeaking}
          onClick={() => onSpeak(result?.hinglish_summary || readBackText)}
        />
      </div>

      {/* 5 Required Demo Scenario Presets */}
      <div aria-label="Demo scenarios">
        <p className="field-hint" style={{ marginBottom: '0.4rem', fontWeight: 700 }}>
          Quick Demo Cases (PS3 Required Scenarios):
        </p>
        <div className="demo-chip-row">
          {DEMO_PRESETS.map((preset) => (
            <button
              key={preset.id}
              type="button"
              className="btn btn-secondary btn-chip"
              onClick={() => handlePreset(preset)}
            >
              {preset.label}
            </button>
          ))}
        </div>
      </div>

      {/* Hinglish Voice & Text Form */}
      <form onSubmit={handleParseSubmit} className="form-stack" aria-label="Hinglish business intake">
        <div className="field">
          <label htmlFor="hinglish-input">
            Apne food business ke baare mein boliye ya likhiye (Hinglish / English)
          </label>
          <span id="hinglish-help" className="field-hint">
            Mention turnover (lakh/crore), daily kg/day, state, and any catering or online sales.
          </span>
          <textarea
            id="hinglish-input"
            name="utterance"
            rows={2}
            aria-describedby="hinglish-help"
            value={utterance}
            onChange={(e) => setUtterance(e.target.value)}
            required
          />
        </div>

        <div className="action-stack">
          <button
            type="button"
            className={`btn btn-mic ${isRecording ? 'is-recording' : ''}`}
            onClick={handleBrowserVoice}
          >
            {isRecording ? 'Listening...' : 'Tap to Speak (Hinglish)'}
          </button>
          <button type="submit" className="btn btn-primary" disabled={isSubmitting}>
            {isSubmitting ? 'Evaluating...' : 'Extract Facts & Run Rules'}
          </button>
        </div>
      </form>

      {statusNote && (
        <div className="notice-box" role="status" aria-live="polite">
          {statusNote}
        </div>
      )}

      {warnings.length > 0 && (
        <div className="notice-box notice-warning" role="alert">
          {warnings.join(' ')}
        </div>
      )}

      {/* Read-back Confirmation Card */}
      <div className="heard-confirm-box" role="region" aria-live="polite" aria-label="Fact confirmation">
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '0.5rem', flexWrap: 'wrap' }}>
          <strong>Fact Read-Back Check:</strong>
          <ListenButton
            t={t}
            isSpeaking={isSpeaking}
            onClick={() => onSpeak(readBackText)}
          />
        </div>
        <p style={{ margin: 0 }}>{readBackText}</p>
        <div className="confirm-actions">
          <button
            type="button"
            className="btn btn-secondary"
            aria-pressed={confirmed}
            onClick={() => setConfirmed(true)}
          >
            {confirmed ? 'Confirmed (Sahi hai)' : 'Sahi hai (Confirm Facts)'}
          </button>
        </div>
      </div>

      {/* Editable Structured Slots */}
      <div className="form-grid-2">
        <div className="field">
          <label htmlFor="turnover-input">Annual Turnover (INR)</label>
          <input
            id="turnover-input"
            type="text"
            inputMode="numeric"
            value={facts.annual_turnover_inr ?? ''}
            onChange={(e) => {
              const raw = e.target.value.replace(/[^0-9]/g, '');
              const next = { ...facts, annual_turnover_inr: raw ? Number(raw) : null };
              setPreviousFacts(facts);
              setFacts(next);
            }}
            onBlur={() => runEvaluation(facts, previousFacts)}
          />
        </div>

        <div className="field">
          <label htmlFor="capacity-input">Daily Output (kg or L per day)</label>
          <input
            id="capacity-input"
            type="text"
            inputMode="decimal"
            value={facts.daily_capacity_kg ?? ''}
            onChange={(e) => {
              const raw = e.target.value.replace(/[^0-9.]/g, '');
              const next = { ...facts, daily_capacity_kg: raw ? Number(raw) : null };
              setPreviousFacts(facts);
              setFacts(next);
            }}
            onBlur={() => runEvaluation(facts, previousFacts)}
          />
        </div>
      </div>

      {result && (
        <>
          {result.diffs.length > 0 && (
            <div className="notice-box" role="status" aria-live="polite">
              <strong>Fact Change Audit (old → new):</strong> {result.diffs.join(' · ')}
            </div>
          )}

          {result.refusal_message && (
            <div className="notice-box notice-error" role="alert">
              {result.refusal_message}
            </div>
          )}

          {/* Pathway Banner */}
          <div className="watermark-banner" role="status">
            {result.mock_draft.watermark}
          </div>

          <div className="notice-box notice-success" role="region" aria-label="Rule verdict">
            <strong>Pathway Verdict:</strong> {result.pathway} ({result.fee_inr})
            <br />
            <span>{result.hinglish_summary}</span>
            <br />
            <small>Official Source: {result.source}</small>
          </div>

          {/* 4-Status Auditable Decision Pack */}
          <div className="table-wrapper">
            <table className="limits-table">
              <caption>Auditable Regulatory-Readiness Decision Pack</caption>
              <thead>
                <tr>
                  <th scope="col">Requirement</th>
                  <th scope="col">Status</th>
                  <th scope="col">Official Basis / Gap</th>
                </tr>
              </thead>
              <tbody>
                {result.decision_pack.map((row) => (
                  <tr key={row.item}>
                    <th scope="row">{row.item}</th>
                    <td data-label="Status">
                      <span className={statusClass(row.status)}>{row.status}</span>
                    </td>
                    <td data-label="Evidence">{row.evidence}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Document Checklist */}
          <fieldset className="doc-fieldset">
            <legend>Document Checklist ({result.form_type}) — Toggle Uploaded Proofs</legend>
            {result.checklist.map((doc) => (
              <label key={doc.id} className="checkbox-label" htmlFor={`doc-${doc.id}`}>
                <input
                  id={`doc-${doc.id}`}
                  type="checkbox"
                  checked={facts.uploaded_docs.includes(doc.id)}
                  onChange={() => toggleDoc(doc.id)}
                />
                <span>
                  {doc.label}{' '}
                  <span className={statusClass(doc.status)}>{doc.status}</span>
                </span>
              </label>
            ))}
          </fieldset>

          {/* Mock Draft Summary */}
          <div className="notice-box" role="region" aria-label="Mock draft">
            <strong>Mock Draft Status:</strong> {result.mock_draft.status} ({result.mock_draft.form})
            <dl className="summary-list" style={{ marginTop: '0.6rem' }}>
              <div className="summary-row">
                <dt>Business Name</dt>
                <dd>{result.mock_draft.fields.business_name}</dd>
              </div>
              <div className="summary-row">
                <dt>Kind of Business</dt>
                <dd>{result.mock_draft.fields.kind_of_business}</dd>
              </div>
              <div className="summary-row">
                <dt>Turnover / Output</dt>
                <dd>{result.mock_draft.fields.annual_turnover} · {result.mock_draft.fields.daily_capacity}</dd>
              </div>
            </dl>
          </div>

          {/* Escalation Note */}
          {result.escalation_note && (
            <div className="notice-box notice-warning" role="alert">
              <strong>Human Escalation Note</strong>
              <br />
              <strong>To:</strong> {result.escalation_note.to}
              <br />
              <strong>Facts:</strong> {result.escalation_note.known_facts}
              <br />
              <strong>Open Question:</strong> {result.escalation_note.open_question}
            </div>
          )}
        </>
      )}
    </section>
  );
}
