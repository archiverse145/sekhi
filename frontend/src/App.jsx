import { useCallback, useEffect } from 'react';
import { Header } from './components/Header';
import { useI18n } from './hooks/useI18n';
import { useSpeechPlayer } from './hooks/useSpeechPlayer';
import { FssaiNavigatorScreen } from './screens/FssaiNavigatorScreen';

export function App() {
  const { languageCode, setLanguageCode, t, isTranslating, translateNotice } = useI18n();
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
        t={{ ...t, appName: 'FSSAI Voice Navigator', aboutMsme: '1 Apr 2026 Rules' }}
        canGoBack={false}
        onBack={() => {}}
        onOpenAbout={() =>
          speak(
            '1 April 2026 ke FSSAI rule ke mutabik ₹1.5 crore tak turnover aur 100 kg per day tak manufacturing par Basic Registration Form A laagu hota hai.'
          )
        }
        languageCode={languageCode}
        onChangeLanguage={handleLanguageChange}
      />

      <main id="main-content" className="main-container">
        <div className="step-meta">
          <span>Sekhi · Single-Journey FSSAI Navigator</span>
          {isTranslating && <span className="translating-pill">{t.translating}</span>}
        </div>

        {translateNotice && (
          <div className="notice-box" role="status" style={{ marginBottom: '0.75rem' }}>
            {translateNotice}
          </div>
        )}

        {statusMessage && (
          <div className="notice-box" role="status" style={{ marginBottom: '0.75rem' }}>
            {statusMessage}
          </div>
        )}

        <FssaiNavigatorScreen
          t={t}
          languageCode={languageCode}
          isSpeaking={isSpeaking}
          onSpeak={speak}
        />
      </main>
    </div>
  );
}

export default App;
