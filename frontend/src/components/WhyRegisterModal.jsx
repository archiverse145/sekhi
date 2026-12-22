import { useId } from 'react';
import { ListenButton } from './ListenButton';
import { ModalDialog } from './ModalDialog';

export function WhyRegisterModal({ isOpen, onClose, t, isSpeaking, onSpeak }) {
  const titleId = useId();

  const bullets = [
    t.whyBullet1,
    t.whyBullet2,
    t.whyBullet3,
    t.whyBullet4,
    t.whyBullet5,
    t.whyBullet6,
  ];

  const spokenText = `${t.whyTitle}. ${bullets.join(' ')}`;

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
            {t.whyTitle}
          </h1>
        </div>
        <ListenButton
          t={t}
          isSpeaking={isSpeaking}
          onClick={() => onSpeak(spokenText)}
        />
      </div>

      <ul className="clean-list">
        {bullets.map((item) => (
          <li key={item}>{item}</li>
        ))}
      </ul>

      <button type="button" className="btn btn-navy" onClick={onClose} autoFocus>
        {t.close}
      </button>
    </ModalDialog>
  );
}
