import { useRef, useState } from 'react';
import {
  deleteSessionDocument,
  purgeSessionDocuments,
  uploadFssaiDocument,
  uploadSampleDocument,
} from '../services/api';

const UPLOAD_OPTIONS = [
  { id: 'photo_id', label: 'Photo ID (Aadhaar / PAN / Voter ID)' },
  { id: 'premises_proof', label: 'Premises Address Proof (Rent / Utility Bill + NOC)' },
  { id: 'gst_turnover_bill', label: 'GST Return / Annual Turnover Bill' },
  { id: 'passport_photo', label: 'Passport-size Photograph' },
];

export function DocumentUploadPanel({
  sessionId,
  verbalTurnoverInr,
  documents,
  consentGiven,
  onConsentChange,
  onDocumentProcessed,
  onDocumentDeleted,
  onAllDocumentsDeleted,
}) {
  const [selectedDocType, setSelectedDocType] = useState('premises_proof');
  const [isUploading, setIsUploading] = useState(false);
  const [errorMsg, setErrorMsg] = useState('');
  const [statusMsg, setStatusMsg] = useState('');
  const fileInputRef = useRef(null);

  const handleFileChange = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setErrorMsg('');
    setStatusMsg('');

    if (!consentGiven) {
      setErrorMsg('Please tick the consent box before uploading any document.');
      if (fileInputRef.current) fileInputRef.current.value = '';
      return;
    }

    setIsUploading(true);
    try {
      const record = await uploadFssaiDocument(file, {
        sessionId,
        docType: selectedDocType,
        consentGiven,
        verbalTurnoverInr,
      });
      onDocumentProcessed(record);
      setStatusMsg(record.message);
    } catch (err) {
      setErrorMsg(err.message || 'Document upload failed.');
    } finally {
      setIsUploading(false);
      if (fileInputRef.current) fileInputRef.current.value = '';
    }
  };

  const handleSample = async (scenario, docType, label) => {
    setErrorMsg('');
    setStatusMsg('');
    if (!consentGiven) {
      setErrorMsg('Please tick the consent box above before running OCR on any document.');
      return;
    }
    setIsUploading(true);
    try {
      const record = await uploadSampleDocument({
        sessionId,
        docType,
        scenario,
        consentGiven,
        verbalTurnoverInr,
      });
      onDocumentProcessed(record);
      setStatusMsg(`${label}: ${record.message}`);
    } catch (err) {
      setErrorMsg(err.message || 'Sample OCR failed.');
    } finally {
      setIsUploading(false);
    }
  };

  const handleDelete = async (doc) => {
    setErrorMsg('');
    try {
      await deleteSessionDocument(sessionId, doc.doc_id);
      onDocumentDeleted(doc);
      setStatusMsg(`Deleted "${doc.filename}" immediately from session memory.`);
    } catch (err) {
      setErrorMsg(err.message || 'Failed to delete document.');
    }
  };

  const handlePurgeAll = async () => {
    setErrorMsg('');
    try {
      await purgeSessionDocuments(sessionId);
      onAllDocumentsDeleted();
      setStatusMsg('All uploaded documents permanently removed from session.');
    } catch (err) {
      setErrorMsg(err.message || 'Failed to clear documents.');
    }
  };

  return (
    <div className="ocr-panel" id="document-upload-panel">
      <div className="ocr-panel-head">
        <div>
          <h3 className="card-section-title">UPLOAD &amp; OCR CHECK (CONSENT REQUIRED)</h3>
          <p className="field-hint">
            Photo ID, Premises Proof, or GST/Turnover bill (PDF, image, or text). Low-confidence scans trigger{' '}
            <strong>RE-UPLOAD</strong> and never auto-fill drafts. Delete anytime.
          </p>
        </div>
        {documents.length > 0 && (
          <button type="button" className="btn btn-ghost btn-danger-ghost" onClick={handlePurgeAll}>
            Delete All Docs
          </button>
        )}
      </div>

      {/* Explicit Consent Box */}
      <label className="consent-box" htmlFor="ocr-consent-check">
        <input
          id="ocr-consent-check"
          type="checkbox"
          checked={consentGiven}
          onChange={(e) => {
            onConsentChange(e.target.checked);
            if (e.target.checked) setErrorMsg('');
          }}
        />
        <span>
          <strong>I consent to session-only OCR processing.</strong> Raw files are discarded after reading,
          12-digit Aadhaar numbers are masked, bank details/OTPs/passwords are never requested, and I can delete
          any document immediately.
        </span>
      </label>

      <div className="ocr-controls-grid">
        <div className="field">
          <label htmlFor="ocr-doc-type">Document Type</label>
          <select
            id="ocr-doc-type"
            value={selectedDocType}
            onChange={(e) => setSelectedDocType(e.target.value)}
          >
            {UPLOAD_OPTIONS.map((opt) => (
              <option key={opt.id} value={opt.id}>
                {opt.label}
              </option>
            ))}
          </select>
        </div>

        <div className="field">
          <label htmlFor="ocr-file-input">Choose File (PDF / PNG / JPG / TXT)</label>
          <input
            ref={fileInputRef}
            id="ocr-file-input"
            type="file"
            accept=".pdf,.png,.jpg,.jpeg,.webp,.txt"
            disabled={!consentGiven || isUploading}
            onChange={handleFileChange}
            className="file-input-styled"
          />
        </div>
      </div>

      {/* Quick Demo OCR buttons so judges can test OK, RE-UPLOAD & CONFLICT paths instantly */}
      <div className="ocr-demo-strip">
        <span className="field-hint" style={{ fontWeight: 700 }}>
          Quick Demo OCR Tests:
        </span>
        <div className="demo-chip-row">
          <button
            type="button"
            className="btn btn-secondary btn-chip"
            disabled={isUploading}
            onClick={() => handleSample('clear_premises', 'premises_proof', 'Clear Rent Agreement')}
          >
            Clear Rent Proof (OK)
          </button>
          <button
            type="button"
            className="btn btn-secondary btn-chip"
            disabled={isUploading}
            onClick={() => handleSample('blurry_scan', 'premises_proof', 'Blurry Utility Bill')}
          >
            Blurry Scan (RE-UPLOAD)
          </button>
          <button
            type="button"
            className="btn btn-secondary btn-chip"
            disabled={isUploading}
            onClick={() => handleSample('gst_conflict_1_8cr', 'gst_turnover_bill', 'GST Bill ₹1.8 Cr')}
          >
            GST Bill ₹1.8 Cr (Conflict)
          </button>
          <button
            type="button"
            className="btn btn-secondary btn-chip"
            disabled={isUploading}
            onClick={() => handleSample('gst_match_80l', 'gst_turnover_bill', 'GST Bill ₹80L')}
          >
            GST Bill ₹80L (Match)
          </button>
        </div>
      </div>

      {errorMsg && (
        <div className="notice-box notice-error" role="alert">
          {errorMsg}
        </div>
      )}
      {statusMsg && !errorMsg && (
        <div className="notice-box" role="status" aria-live="polite">
          {statusMsg}
        </div>
      )}

      {/* Uploaded Document Cards */}
      {documents.length > 0 && (
        <div className="ocr-doc-list" aria-label="Uploaded OCR documents">
          {documents.map((doc) => {
            const isReupload = doc.ocr_status === 'RE_UPLOAD';
            const isConflict = doc.conflict_detected;
            return (
              <div
                key={doc.doc_id}
                className={`ocr-doc-card ${
                  isConflict ? 'ocr-card-conflict' : isReupload ? 'ocr-card-reupload' : 'ocr-card-ok'
                }`}
              >
                <div className="ocr-doc-top">
                  <div>
                    <div className="ocr-doc-name">{doc.doc_label}</div>
                    <div className="field-hint">
                      {doc.filename} · Confidence: <strong>{Math.round((doc.confidence || 0) * 100)}%</strong> ·{' '}
                      {doc.verification_label}
                    </div>
                  </div>
                  <div className="ocr-doc-badges">
                    <span
                      className={`status-pill ${
                        isConflict
                          ? 'status-unresolved'
                          : isReupload
                            ? 'status-unresolved'
                            : 'status-applicable'
                      }`}
                    >
                      {isConflict ? 'CONFLICT' : isReupload ? 'RE-UPLOAD' : 'OCR OK'}
                    </span>
                    <button
                      type="button"
                      className="btn btn-ghost btn-chip btn-danger-ghost"
                      onClick={() => handleDelete(doc)}
                      aria-label={`Delete ${doc.filename}`}
                    >
                      Delete
                    </button>
                  </div>
                </div>

                <p className="ocr-doc-msg">{doc.conflict_message || doc.message}</p>

                {Object.keys(doc.extracted_fields || {}).length > 0 && (
                  <div className="ocr-extracted-chips">
                    {Object.entries(doc.extracted_fields).map(([k, v]) => (
                      <span key={k} className="extracted-chip">
                        <b>{k.replace(/_/g, ' ')}:</b>{' '}
                        {k === 'doc_turnover_inr' ? `₹${Number(v).toLocaleString('en-IN')}` : String(v)}
                      </span>
                    ))}
                  </div>
                )}

                {isReupload && (
                  <p className="reupload-guard-note">
                    Safety guard active: auto_filled = false. Draft fields were NOT modified.
                  </p>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
