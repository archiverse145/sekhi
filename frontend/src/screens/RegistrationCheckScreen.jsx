import { ListenButton } from '../components/ListenButton';
import { VoiceInputBar } from '../components/VoiceInputBar';

export function RegistrationCheckScreen({
  t,
  languageCode,
  selectedOption,
  onSelectOption,
  isSpeaking,
  onSpeak,
}) {
  const options = [
    { id: 'A', label: t.s2OptA },
    { id: 'B', label: t.s2OptB },
    { id: 'C', label: t.s2OptC },
    { id: 'D', label: t.s2OptD },
  ];

  const optionLabels = {
    A: t.s2OptA,
    B: t.s2OptB,
    C: t.s2OptC,
    D: t.s2OptD,
  };

  const spokenText = [
    t.s2Title,
    t.s2Hint,
    t.s2OptA,
    t.s2OptB,
    t.s2OptC,
    t.s2OptD,
  ].join('. ');

  return (
    <section className="screen-card" aria-labelledby="s2-heading">
      <div className="screen-top">
        <h1 id="s2-heading" className="screen-title" tabIndex={-1}>
          {t.s2Title}
        </h1>
        <ListenButton
          t={t}
          isSpeaking={isSpeaking}
          onClick={() => onSpeak(spokenText)}
        />
      </div>

      <p className="screen-subtitle">{t.s2Hint}</p>

      <div className="option-list option-list--grid-2" role="group" aria-label={t.s2Title}>
        {options.map((opt) => (
          <button
            key={opt.id}
            type="button"
            className={`option-card ${selectedOption === opt.id ? 'is-selected' : ''}`}
            onClick={() => onSelectOption(opt.id)}
            aria-pressed={selectedOption === opt.id}
          >
            <span className="option-card-title">{opt.label}</span>
          </button>
        ))}
      </div>

      <VoiceInputBar
        t={t}
        languageCode={languageCode}
        screen="screen2"
        optionLabels={optionLabels}
        onConfirmOption={(optId) => onSelectOption(optId)}
      />
    </section>
  );
}
