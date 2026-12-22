import { ListenButton } from '../components/ListenButton';
import { VoiceInputBar } from '../components/VoiceInputBar';

export function NotSureScreen({
  t,
  languageCode,
  selectedSubOption,
  onSelectSubOption,
  isSpeaking,
  onSpeak,
}) {
  const options = [
    { id: 'udyam', label: t.s2dUdyam },
    { id: 'uam', label: t.s2dUam },
    { id: 'em2', label: t.s2dEm2 },
    { id: 'another', label: t.s2dAnother },
    { id: 'none', label: t.s2dNone },
  ];

  const optionLabels = {
    udyam: t.s2dUdyam,
    uam: t.s2dUam,
    em2: t.s2dEm2,
    another: t.s2dAnother,
    none: t.s2dNone,
  };

  const spokenText = [
    t.s2dTitle,
    t.s2dHint,
    t.s2dUdyam,
    t.s2dUam,
    t.s2dEm2,
    t.s2dAnother,
    t.s2dNone,
  ].join('. ');

  return (
    <section className="screen-card" aria-labelledby="s2d-heading">
      <div className="screen-top">
        <h1 id="s2d-heading" className="screen-title" tabIndex={-1}>
          {t.s2dTitle}
        </h1>
        <ListenButton
          t={t}
          isSpeaking={isSpeaking}
          onClick={() => onSpeak(spokenText)}
        />
      </div>

      <p className="screen-subtitle">{t.s2dHint}</p>

      <div className="option-list option-list--grid-2" role="group" aria-label={t.s2dTitle}>
        {options.map((opt) => (
          <button
            key={opt.id}
            type="button"
            className={`option-card ${selectedSubOption === opt.id ? 'is-selected' : ''}`}
            onClick={() => onSelectSubOption(opt.id)}
            aria-pressed={selectedSubOption === opt.id}
          >
            <span className="option-card-title">{opt.label}</span>
          </button>
        ))}
      </div>

      <VoiceInputBar
        t={t}
        languageCode={languageCode}
        screen="screen2d"
        optionLabels={optionLabels}
        onConfirmOption={(optId) => onSelectSubOption(optId)}
      />
    </section>
  );
}
