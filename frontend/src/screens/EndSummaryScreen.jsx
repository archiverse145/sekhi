import { ListenButton } from '../components/ListenButton';

export function EndSummaryScreen({
  t,
  state,
  onRestart,
  isSpeaking,
  onSpeak,
}) {
  const regLabelMap = {
    A: t.s2OptA,
    B: t.s2OptB,
    C: t.s2OptC,
    D: t.s2OptD,
  };

  const businessLabelMap = {
    micro: t.microName,
    small: t.smallName,
    medium: t.mediumName,
  };

  const regDisplay = regLabelMap[state.registrationChoice] || state.registrationChoice;
  const businessDisplay = businessLabelMap[state.businessType] || '-';

  const summaryParts = [
    t.endTitle,
    t.endSummaryHeading,
    `${t.endRegStatusLabel}: ${regDisplay}`,
  ];
  if (state.registrationChoice === 'A') {
    summaryParts.push(
      `${t.endUdyamNumberLabel}: ${state.udyamDetails.udyamNumber || '-'}`,
      `${t.endBusinessNameLabel}: ${state.udyamDetails.businessName || '-'}`,
      t.s2aDoNotRegisterAgain
    );
  } else {
    summaryParts.push(
      `${t.endBusinessTypeLabel}: ${businessDisplay} (${t.s3SavedLabel})`,
      `${t.endDeclarationLabel}: ${state.acceptedWarning ? 'Yes' : 'No'}`
    );
  }
  summaryParts.push(t.endDisclaimer);

  return (
    <section className="screen-card" aria-labelledby="end-heading">
      <div className="screen-top">
        <h1 id="end-heading" className="screen-title" tabIndex={-1}>
          {t.endTitle}
        </h1>
        <ListenButton
          t={t}
          isSpeaking={isSpeaking}
          onClick={() => onSpeak(summaryParts.join('. '))}
        />
      </div>

      <h2 style={{ fontSize: '1.05rem', color: 'var(--color-navy)' }}>
        {t.endSummaryHeading}
      </h2>

      <dl className="summary-list">
        <div className="summary-row">
          <dt>{t.endRegStatusLabel}</dt>
          <dd>{regDisplay}</dd>
        </div>

        {state.registrationChoice === 'A' ? (
          <>
            <div className="summary-row">
              <dt>{t.endUdyamNumberLabel}</dt>
              <dd>{state.udyamDetails.udyamNumber || '-'}</dd>
            </div>
            <div className="summary-row">
              <dt>{t.endBusinessNameLabel}</dt>
              <dd>{state.udyamDetails.businessName || '-'}</dd>
            </div>
            <div className="summary-row">
              <dt>{t.endCategoryLabel}</dt>
              <dd>{state.udyamDetails.category || '-'}</dd>
            </div>
            <div className="summary-row">
              <dt>{t.endActivityLabel}</dt>
              <dd>{state.udyamDetails.activity || '-'}</dd>
            </div>
          </>
        ) : (
          <>
            {state.legacyNotice && (
              <div className="summary-row">
                <dt>{t.endLegacyNoticeLabel}</dt>
                <dd>{state.legacyNotice}</dd>
              </div>
            )}
            <div className="summary-row">
              <dt>{t.endBusinessTypeLabel}</dt>
              <dd>
                {businessDisplay} ({t.s3SavedLabel})
              </dd>
            </div>
            <div className="summary-row">
              <dt>{t.endDeclarationLabel}</dt>
              <dd>{state.acceptedWarning ? '✓' : '—'}</dd>
            </div>
          </>
        )}
      </dl>

      <div className="notice-box" role="status">
        {state.registrationChoice === 'A' ? (
          <p style={{ margin: '0 0 0.45rem 0', fontWeight: 700 }}>
            {t.s2aDoNotRegisterAgain} ({t.notVerifiedGovtLabel})
          </p>
        ) : null}
        <p style={{ margin: 0 }}>{t.endDisclaimer}</p>
      </div>

      <button type="button" className="btn btn-secondary" onClick={onRestart}>
        {t.endStartOver}
      </button>
    </section>
  );
}
