import { useCallback, useEffect, useState } from 'react';
import { Header } from './components/Header';
import { WelcomeModal } from './components/WelcomeModal';
import { WhyRegisterModal } from './components/WhyRegisterModal';
import { useI18n } from './hooks/useI18n';
import { useSpeechPlayer } from './hooks/useSpeechPlayer';
import { RegistrationCheckScreen } from './screens/RegistrationCheckScreen';
import { NotSureScreen } from './screens/NotSureScreen';
import { UdyamExistingScreen } from './screens/UdyamExistingScreen';
import { BusinessTypeScreen } from './screens/BusinessTypeScreen';
import { BeforeRegisterScreen } from './screens/BeforeRegisterScreen';
import { WhatYouNeedScreen } from './screens/WhatYouNeedScreen';
import { EndSummaryScreen } from './screens/EndSummaryScreen';

const WELCOME_SEEN_KEY = 'udyam_guide_seen_welcome_v1';

const INITIAL_STATE = {
  registrationChoice: '', // 'A' | 'B' | 'C' | 'D'
  notSureSubChoice: '', // 'udyam' | 'uam' | 'em2' | 'another' | 'none'
  hasLegacyNotice: false,
  udyamDetails: {
    udyamNumber: '',
    businessName: '',
    category: '',
    activity: '',
    uploadedFileName: '',
  },
  businessType: '', // 'micro' | 'small' | 'medium'
  acceptedWarning: false,
};

export function App() {
  const { languageCode, setLanguageCode, t, isTranslating, translateNotice } = useI18n();
  const { isSpeaking, speak, stop, statusMessage } = useSpeechPlayer({
    languageCode,
    fallbackNoticeText: t.ttsFallbackNotice,
    errorNoticeText: t.ttsErrorNotice,
  });

  const [history, setHistory] = useState(['screen2']);
  const [guideState, setGuideState] = useState(INITIAL_STATE);
  const [welcomeOpen, setWelcomeOpen] = useState(() => {
    try {
      return !localStorage.getItem(WELCOME_SEEN_KEY);
    } catch {
      return true;
    }
  });
  const [whyRegisterOpen, setWhyRegisterOpen] = useState(false);

  const currentScreen = history[history.length - 1];
  const canGoBack = history.length > 1;

  useEffect(() => {
    const titleMap = {
      screen2: t.s2Title,
      screen2a: t.s2aTitle,
      screen2d: t.s2dTitle,
      screen3: t.s3Title,
      screen4: t.s4Title,
      screen5: t.s5Title,
      end: t.endTitle,
    };
    document.title = `${titleMap[currentScreen] || t.appName} | ${t.appName}`;

    // Move focus to the new screen heading on navigation (excluding initial mount if modal is open)
    if (history.length > 1) {
      const heading = document.querySelector('main h1');
      if (heading instanceof HTMLElement) {
        heading.focus();
      }
    }
  }, [currentScreen, history.length, t]);

  const navigateTo = useCallback(
    (nextScreen) => {
      stop();
      setHistory((prev) => [...prev, nextScreen]);
    },
    [stop]
  );

  const handleBack = useCallback(() => {
    if (history.length <= 1) return;
    stop();
    setHistory((prev) => prev.slice(0, -1));
  }, [history.length, stop]);

  const handleCloseWelcome = useCallback(() => {
    stop();
    try {
      localStorage.setItem(WELCOME_SEEN_KEY, '1');
    } catch {
      // ignore storage errors
    }
    setWelcomeOpen(false);
  }, [stop]);

  const handleOpenWelcome = useCallback(() => {
    stop();
    setWelcomeOpen(true);
  }, [stop]);

  const handleCloseWhyRegister = useCallback(() => {
    stop();
    setWhyRegisterOpen(false);
  }, [stop]);

  const handleLanguageChange = useCallback(
    (nextLang) => {
      stop();
      setLanguageCode(nextLang);
    },
    [setLanguageCode, stop]
  );

  const handleSelectScreen2 = (option) => {
    if (option === 'A') {
      setGuideState((prev) => ({
        ...prev,
        registrationChoice: 'A',
        notSureSubChoice: '',
        hasLegacyNotice: false,
      }));
      navigateTo('screen2a');
    } else if (option === 'B') {
      setGuideState((prev) => ({
        ...prev,
        registrationChoice: 'B',
        notSureSubChoice: '',
        hasLegacyNotice: true,
      }));
      navigateTo('screen3');
    } else if (option === 'C') {
      setGuideState((prev) => ({
        ...prev,
        registrationChoice: 'C',
        notSureSubChoice: '',
        hasLegacyNotice: false,
      }));
      navigateTo('screen3');
    } else if (option === 'D') {
      setGuideState((prev) => ({
        ...prev,
        registrationChoice: 'D',
      }));
      navigateTo('screen2d');
    }
  };

  const handleSelectNotSure = (subOption) => {
    if (subOption === 'udyam') {
      setGuideState((prev) => ({
        ...prev,
        registrationChoice: 'A',
        notSureSubChoice: 'udyam',
        hasLegacyNotice: false,
      }));
      navigateTo('screen2a');
    } else if (subOption === 'uam' || subOption === 'em2' || subOption === 'another') {
      setGuideState((prev) => ({
        ...prev,
        registrationChoice: 'B',
        notSureSubChoice: subOption,
        hasLegacyNotice: true,
      }));
      navigateTo('screen3');
    } else {
      setGuideState((prev) => ({
        ...prev,
        registrationChoice: 'C',
        notSureSubChoice: 'none',
        hasLegacyNotice: false,
      }));
      navigateTo('screen3');
    }
  };

  const handleRestart = () => {
    stop();
    setGuideState(INITIAL_STATE);
    setHistory(['screen2']);
  };

  const legacyNotice = guideState.hasLegacyNotice ? t.s2LegacyMessage : '';

  return (
    <div className="app-shell">
      <a href="#main-content" className="skip-link visually-hidden">
        {t.skipToContent}
      </a>

      <Header
        t={t}
        canGoBack={canGoBack}
        onBack={handleBack}
        onOpenAbout={handleOpenWelcome}
        languageCode={languageCode}
        onChangeLanguage={handleLanguageChange}
      />

      <main id="main-content" className="main-container">
        <div className="step-meta">
          <span>{t.appName}</span>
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

        {currentScreen === 'screen2' && (
          <RegistrationCheckScreen
            t={t}
            languageCode={languageCode}
            selectedOption={guideState.registrationChoice}
            onSelectOption={handleSelectScreen2}
            isSpeaking={isSpeaking}
            onSpeak={speak}
          />
        )}

        {currentScreen === 'screen2d' && (
          <NotSureScreen
            t={t}
            languageCode={languageCode}
            selectedSubOption={guideState.notSureSubChoice}
            onSelectSubOption={handleSelectNotSure}
            isSpeaking={isSpeaking}
            onSpeak={speak}
          />
        )}

        {currentScreen === 'screen2a' && (
          <UdyamExistingScreen
            t={t}
            details={guideState.udyamDetails}
            onChangeDetails={(udyamDetails) =>
              setGuideState((prev) => ({ ...prev, udyamDetails }))
            }
            onConfirm={() => navigateTo('end')}
            isSpeaking={isSpeaking}
            onSpeak={speak}
          />
        )}

        {currentScreen === 'screen3' && (
          <BusinessTypeScreen
            t={t}
            languageCode={languageCode}
            legacyNotice={legacyNotice}
            selectedType={guideState.businessType}
            onSelectType={(businessType) =>
              setGuideState((prev) => ({ ...prev, businessType }))
            }
            onContinue={() => navigateTo('screen4')}
            isSpeaking={isSpeaking}
            onSpeak={speak}
          />
        )}

        {currentScreen === 'screen4' && (
          <BeforeRegisterScreen
            t={t}
            acceptedWarning={guideState.acceptedWarning}
            onToggleWarning={(acceptedWarning) =>
              setGuideState((prev) => ({ ...prev, acceptedWarning }))
            }
            onOpenWhyRegister={() => {
              stop();
              setWhyRegisterOpen(true);
            }}
            onContinue={() => navigateTo('screen5')}
            isSpeaking={isSpeaking}
            onSpeak={speak}
          />
        )}

        {currentScreen === 'screen5' && (
          <WhatYouNeedScreen
            t={t}
            onContinue={() => navigateTo('end')}
            isSpeaking={isSpeaking}
            onSpeak={speak}
          />
        )}

        {currentScreen === 'end' && (
          <EndSummaryScreen
            t={t}
            state={{ ...guideState, legacyNotice }}
            onRestart={handleRestart}
            isSpeaking={isSpeaking}
            onSpeak={speak}
          />
        )}
      </main>

      <footer className="app-footer">
        <img
          src="/logo.png"
          alt=""
          aria-hidden="true"
          className="brand-logo brand-logo--sm"
          width="24"
          height="24"
        />
        <span>Secksathi · {t.appName}</span>
      </footer>

      <WelcomeModal
        isOpen={welcomeOpen}
        onClose={handleCloseWelcome}
        t={t}
        isSpeaking={isSpeaking}
        onSpeak={speak}
      />

      <WhyRegisterModal
        isOpen={whyRegisterOpen}
        onClose={handleCloseWhyRegister}
        t={t}
        isSpeaking={isSpeaking}
        onSpeak={speak}
      />
    </div>
  );
}

export default App;
