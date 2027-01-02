import { INDIAN_LANGUAGES } from '../data/languages';

export function Header({
  t,
  onOpenRules,
  onOpenPrivacy,
  languageCode,
  onChangeLanguage,
}) {
  const isHindi = languageCode === 'hi-IN';

  return (
    <header className="sekhi-topbar">
      <div className="sekhi-topbar-inner">
        <div className="sekhi-brand-group">
          <img
            src="/logo.png"
            alt="Sekhi logo"
            className="brand-logo"
            width="32"
            height="32"
          />
          <div className="sekhi-brand-text">
            Sekhi <span className="brand-accent">FSSAI</span>
          </div>
        </div>

        <div className="sekhi-header-actions">
          <button type="button" className="btn-topbar" onClick={onOpenRules}>
            1 Apr 2026 Rules
          </button>
          <button type="button" className="btn-topbar" onClick={onOpenPrivacy}>
            Privacy
          </button>

          <div className="lang-toggle-group">
            <button
              type="button"
              className="btn-topbar"
              onClick={() => onChangeLanguage(isHindi ? 'en-IN' : 'hi-IN')}
              aria-pressed={isHindi}
              aria-label="Toggle English and Hindi"
            >
              EN / हिंदी
            </button>

            <label htmlFor="indian-lang-select" className="visually-hidden">
              {t.moreLanguages}
            </label>
            <select
              id="indian-lang-select"
              className="lang-select-dark"
              value={languageCode}
              onChange={(e) => onChangeLanguage(e.target.value)}
            >
              {INDIAN_LANGUAGES.map((lang) => (
                <option key={lang.code} value={lang.code}>
                  {lang.nativeLabel}
                </option>
              ))}
            </select>
          </div>
        </div>
      </div>
    </header>
  );
}
