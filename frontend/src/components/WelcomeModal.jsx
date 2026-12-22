import { useId } from 'react';
import { ListenButton } from './ListenButton';
import { LimitsTable } from './LimitsTable';
import { ModalDialog } from './ModalDialog';

export function WelcomeModal({ isOpen, onClose, t, isSpeaking, onSpeak }) {
  const titleId = useId();

  const spokenText = [
    t.welcomeTitle,
    t.welcomeText,
    `${t.microName}: ${t.microSummary}.`,
    `${t.smallName}: ${t.smallSummary}.`,
    `${t.mediumName}: ${t.mediumSummary}.`,
  ].join(' ');

  return (
    <ModalDialog isOpen={isOpen} onClose={onClose} titleId={titleId}>
      <div className="screen-top">
        <div className="brand-wrap">
          <img
            src="/logo.png"
            alt=""
            aria-hidden="true"
            className="brand-logo brand-logo--sm"
            width="28"
            height="28"
          />
          <h1 id={titleId} className="screen-title">
            {t.welcomeTitle}
          </h1>
        </div>
        <ListenButton
          t={t}
          isSpeaking={isSpeaking}
          onClick={() => onSpeak(spokenText)}
        />
      </div>

      <p>{t.welcomeText}</p>

      <LimitsTable t={t} />

      <button type="button" className="btn btn-primary" onClick={onClose} autoFocus>
        {t.close}
      </button>
    </ModalDialog>
  );
}
