import { useCallback, useEffect, useState } from 'react';
import { Header } from './components/Header';
import { PrivacyModal } from './components/PrivacyModal';
import { useI18n } from './hooks/useI18n';
import { useSpeechPlayer } from './hooks/useSpeechPlayer';
import { FssaiNavigatorScreen } from './screens/FssaiNavigatorScreen';

export function App() {
  const { languageCode, setLanguageCode, t, isTranslating, translateNotice } = useI18n();
  const [step, setStep] = useState(1);
  const [modalMode, setModalMode] = useState(null); // null | 'rules' | 'privacy'

  const handleStepChange = useCallback((nextStep) => {
    setStep(nextStep);
    window.scrollTo({ top: 0, behavior: 'auto' });
  }, []);

  const { isSpeaking, speak, stop, statusMessage } = useSpeechPlayer({
    languageCode,
    fallbackNoticeText: t.ttsFallbackNotice,
    errorNoticeText: t.ttsErrorNotice,
  });

  useEffect(() => {
    document.title = 'Sekhi · FSSAI Voice-First Navigator';
  }, []);

  const handleLanguageChange = useCallback(
    (nextLang) => {
      stop();
      setLanguageCode(nextLang);
    },
    [setLanguageCode, stop]
  );

  return (
    <div className="app-shell">
      <a href="#main-content" className="skip-link visually-hidden">
        {t.skipToContent}
      </a>

      <Header
        t={t}
        onOpenRules={() => setModalMode('rules')}
        onOpenPrivacy={() => setModalMode('privacy')}
        languageCode={languageCode}
        onChangeLanguage={handleLanguageChange}
      />

      <main id="main-content" className="main-container">
        {isTranslating && (
          <div className="notice-box" role="status" style={{ marginBottom: '0.6rem' }}>
            {t.translating}
          </div>
        )}
        {translateNotice && (
          <div className="notice-box" role="status" style={{ marginBottom: '0.6rem' }}>
            {translateNotice}
          </div>
        )}
        {statusMessage && (
          <div className="notice-box" role="status" style={{ marginBottom: '0.6rem' }}>
            {statusMessage}
          </div>
        )}

        <FssaiNavigatorScreen
          languageCode={languageCode}
          isSpeaking={isSpeaking}
          onSpeak={speak}
          step={step}
          onStepChange={handleStepChange}
        />
      </main>

      <footer className="app-footer sekhi-footer">
        <span>
          <strong>Privacy Guardrail:</strong> Never asks for bank details, Aadhaar OTP, or passwords ·
          Raw audio discarded after transcription · Single-journey FSSAI navigator (1 Apr 2026 rules)
        </span>
      </footer>

      <PrivacyModal
        open={Boolean(modalMode)}
        mode={modalMode || 'privacy'}
        onClose={() => setModalMode(null)}
      />
    </div>
  );
}

export default App;
