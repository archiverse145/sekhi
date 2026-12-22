import { ListenButton } from '../components/ListenButton';

const DRAFT_PDF_URL = 'https://udyamregistration.gov.in/docs/UdyamApplication.pdf';

export function BeforeRegisterScreen({
  t,
  acceptedWarning,
  onToggleWarning,
  onOpenWhyRegister,
  onContinue,
  isSpeaking,
  onSpeak,
}) {
  const bullets = [
    t.s4Bullet1,
    t.s4Bullet2,
    t.s4Bullet3,
    t.s4Bullet4,
    t.s4Bullet5,
    t.s4Bullet6,
  ];

  const spokenText = [t.s4Title, ...bullets, t.s4WarningText].join(' ');

  return (
    <section className="screen-card" aria-labelledby="s4-heading">
      <div className="screen-top">
        <h1 id="s4-heading" className="screen-title" tabIndex={-1}>
          {t.s4Title}
        </h1>
        <ListenButton
          t={t}
          isSpeaking={isSpeaking}
          onClick={() => onSpeak(spokenText)}
        />
      </div>

      <ul className="clean-list">
        {bullets.map((bullet) => (
          <li key={bullet}>{bullet}</li>
        ))}
      </ul>

      <div className="notice-box notice-warning" role="region" aria-label="Legal warning">
        <p style={{ marginTop: 0 }}>{t.s4WarningText}</p>
        <label className="checkbox-label" htmlFor="section27-ack">
          <input
            id="section27-ack"
            type="checkbox"
            checked={acceptedWarning}
            onChange={(e) => onToggleWarning(e.target.checked)}
            required
          />
          <span>{t.s4CheckboxLabel}</span>
        </label>
      </div>

      {/* Exact required order: 1. Draft link, 2. Why register?, 3. Continue */}
      <div className="action-stack">
        <a
          href={DRAFT_PDF_URL}
          target="_blank"
          rel="noopener noreferrer"
          className="btn btn-secondary btn-link"
        >
          {t.s4DraftLink} <span aria-hidden="true">↗</span>
        </a>

        <button
          type="button"
          className="btn btn-secondary"
          onClick={onOpenWhyRegister}
        >
          {t.s4WhyRegisterBtn}
        </button>

        <button
          type="button"
          className="btn btn-primary"
          disabled={!acceptedWarning}
          onClick={onContinue}
        >
          {t.continueBtn}
        </button>
      </div>
    </section>
  );
}
