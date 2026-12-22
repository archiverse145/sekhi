import { ListenButton } from '../components/ListenButton';

const OFFICIAL_PORTAL_URL = 'https://udyamregistration.gov.in';

export function WhatYouNeedScreen({ t, onContinue, isSpeaking, onSpeak }) {
  const items = [t.s5Item1, t.s5Item2, t.s5Item3];

  const spokenText = [
    t.s5Title,
    t.s5MandatoryNote,
    ...items,
    t.s5SelfSubmitLabel,
    t.s5NoSensitiveHint,
  ].join('. ');

  return (
    <section className="screen-card" aria-labelledby="s5-heading">
      <div className="screen-top">
        <div>
          <h1 id="s5-heading" className="screen-title" tabIndex={-1}>
            {t.s5Title}
          </h1>
          <p className="screen-subtitle">{t.s5MandatoryNote}</p>
        </div>
        <ListenButton
          t={t}
          isSpeaking={isSpeaking}
          onClick={() => onSpeak(spokenText)}
        />
      </div>

      <ul className="clean-list">
        {items.map((item) => (
          <li key={item}>{item}</li>
        ))}
      </ul>

      <div className="notice-box notice-info">
        <p style={{ margin: '0 0 0.5rem 0' }}>{t.s5SelfSubmitLabel}</p>
        <a
          href={OFFICIAL_PORTAL_URL}
          target="_blank"
          rel="noopener noreferrer"
          className="btn btn-secondary btn-link"
        >
          {t.s5PortalLinkLabel} <span aria-hidden="true">↗</span>
        </a>
      </div>

      <p className="field-hint">{t.s5NoSensitiveHint}</p>

      <button type="button" className="btn btn-primary" onClick={onContinue}>
        {t.continueBtn}
      </button>
    </section>
  );
}
