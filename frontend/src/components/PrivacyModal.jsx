import { useEffect, useRef } from 'react';

export function PrivacyModal({ open, mode = 'privacy', onClose }) {
  const dialogRef = useRef(null);

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;
    if (open && !dialog.open) {
      dialog.showModal();
    } else if (!open && dialog.open) {
      dialog.close();
    }
  }, [open]);

  if (!open) return null;

  const isRules = mode === 'rules';

  return (
    <dialog
      ref={dialogRef}
      className="app-dialog"
      aria-labelledby="sekhi-modal-title"
      onCancel={(e) => {
        e.preventDefault();
        onClose();
      }}
      onClick={(e) => {
        if (e.target === dialogRef.current) onClose();
      }}
    >
      <div className="dialog-inner">
        <div className="screen-top">
          <h2 id="sekhi-modal-title" className="screen-title" style={{ fontSize: '1.25rem' }}>
            {isRules
              ? 'FSSAI Rule Reference (Effective 1 Apr 2026)'
              : 'Privacy Guardrails & Authority Boundaries'}
          </h2>
          <button type="button" className="btn btn-ghost" onClick={onClose} aria-label="Close dialog">
            Close
          </button>
        </div>

        <div className="watermark-banner">
          DRAFT ONLY — NOT SUBMITTED TO FoSCoS PORTAL · NOT AN APPROVAL
        </div>

        {isRules ? (
          <div className="modal-body-stack">
            <p className="field-hint" style={{ fontSize: '0.92rem' }}>
              <strong>Official Basis:</strong> FSSAI F.No. RCD-01002/1/2021-Regulatory-FSSAI-Part(1)
              (Gazette 10 Mar 2026; Order 13 Mar 2026, eff. 1 Apr 2026) &amp; FoSCoS Kind of Business (KoB) Matrix.
            </p>
            <div className="table-wrapper">
              <table className="limits-table">
                <thead>
                  <tr>
                    <th scope="col">Pathway</th>
                    <th scope="col">Turnover</th>
                    <th scope="col">Capacity / KoB Override</th>
                    <th scope="col">Govt Fee</th>
                  </tr>
                </thead>
                <tbody>
                  <tr>
                    <th scope="row">Basic Registration (Form A)</th>
                    <td>Up to ₹1.5 Cr</td>
                    <td>Output ≤ 100 kg/L/day; single-state; no catering KoB</td>
                    <td>₹100/yr</td>
                  </tr>
                  <tr>
                    <th scope="row">State Licence (Form B)</th>
                    <td>&gt; ₹1.5 Cr – ₹50 Cr</td>
                    <td>Or output &gt; 100 kg/L/day; single-state</td>
                    <td>₹2,000–5,000/yr</td>
                  </tr>
                  <tr>
                    <th scope="row">Central Licence (Form B)</th>
                    <td>&gt; ₹50 Cr</td>
                    <td>Or multi-state, e-commerce, import/export, central premises</td>
                    <td>₹7,500/yr</td>
                  </tr>
                </tbody>
              </table>
            </div>
            <div className="notice-box notice-warning">
              <strong>Mixed Catering Rule:</strong> Secondary advisories conflict on sub-₹1.5 Cr occasional
              event catering alongside manufacturing. Sekhi halts the mock draft and generates an escalation
              query for the District Designated Officer (UP FSDA) rather than guessing.
            </div>
          </div>
        ) : (
          <div className="modal-body-stack">
            <div className="notice-box notice-error">
              <strong>NEVER Requested, Collected, or Stored:</strong>
              <ul className="clean-list" style={{ marginTop: '0.4rem' }}>
                <li>Bank account numbers, IFSC codes, or UPI PINs</li>
                <li>Aadhaar OTPs or SMS verification codes</li>
                <li>FoSCoS, email, or any government portal passwords</li>
              </ul>
            </div>
            <ul className="clean-list">
              <li>
                <strong>Raw Voice Audio:</strong> Processed in memory for Sarvam Saaras STT and discarded
                immediately after transcription — never retained.
              </li>
              <li>
                <strong>Document Uploads &amp; OCR:</strong> Explicit consent required before upload. Full
                12-digit Aadhaar numbers are automatically masked. Low-confidence/blurry scans trigger{' '}
                <strong>RE-UPLOAD</strong> and never auto-fill drafts. Delete-on-request is instant.
              </li>
              <li>
                <strong>Zero Portal Submission:</strong> Sekhi never submits applications, handles payments,
                certifies legal validity, or guarantees approval.
              </li>
              <li>
                <strong>Deterministic Rules Decide:</strong> Eligibility is computed solely by versioned
                JSON/Python rules; the downstream LLM explainer is JSON-schema validated.
              </li>
            </ul>
          </div>
        )}

        <button type="button" className="btn btn-primary" onClick={onClose}>
          Understood
        </button>
      </div>
    </dialog>
  );
}
