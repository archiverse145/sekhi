import { ListenButton } from '../components/ListenButton';
import { VoiceInputBar } from '../components/VoiceInputBar';

export function BusinessTypeScreen({
  t,
  languageCode,
  legacyNotice,
  selectedType,
  onSelectType,
  onContinue,
  isSpeaking,
  onSpeak,
}) {
  const cards = [
    { id: 'micro', title: t.microName, summary: t.microSummary },
    { id: 'small', title: t.smallName, summary: t.smallSummary },
    { id: 'medium', title: t.mediumName, summary: t.mediumSummary },
  ];

  const optionLabels = {
    micro: t.microName,
    small: t.smallName,
    medium: t.mediumName,
  };

  const spokenText = [
    legacyNotice ? legacyNotice : '',
    t.s3Title,
    `${t.microName}: ${t.microSummary}.`,
    `${t.smallName}: ${t.smallSummary}.`,
    `${t.mediumName}: ${t.mediumSummary}.`,
    t.s3Note,
  ]
    .filter(Boolean)
    .join(' ');

  return (
    <section className="screen-card" aria-labelledby="s3-heading">
      {legacyNotice && (
        <div className="notice-box notice-info" role="status">
          {legacyNotice}
        </div>
      )}

      <div className="screen-top">
        <h1 id="s3-heading" className="screen-title" tabIndex={-1}>
          {t.s3Title}
        </h1>
        <ListenButton
          t={t}
          isSpeaking={isSpeaking}
          onClick={() => onSpeak(spokenText)}
        />
      </div>

      <div className="option-list option-list--cards-3" role="group" aria-label={t.s3Title}>
        {cards.map((card) => (
          <button
            key={card.id}
            type="button"
            className={`option-card ${selectedType === card.id ? 'is-selected' : ''}`}
            onClick={() => onSelectType(card.id)}
            aria-pressed={selectedType === card.id}
          >
            <span className="option-card-title">{card.title}</span>
            <span className="option-card-meta">{card.summary}</span>
          </button>
        ))}
      </div>

      {selectedType && (
        <span className="badge-unverified">{t.savedUnverifiedBadge}</span>
      )}

      <p className="field-hint">{t.s3Note}</p>

      <VoiceInputBar
        t={t}
        languageCode={languageCode}
        screen="screen3"
        optionLabels={optionLabels}
        onConfirmOption={(typeId) => onSelectType(typeId)}
      />

      <button
        type="button"
        className="btn btn-primary"
        disabled={!selectedType}
        onClick={onContinue}
      >
        {t.continueBtn}
      </button>
    </section>
  );
}
