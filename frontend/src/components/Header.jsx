import { INDIAN_LANGUAGES } from '../data/languages';

export function Header({
  t,
  canGoBack,
  onBack,
  onOpenAbout,
  languageCode,
  onChangeLanguage,
}) {
  const isHindi = languageCode === 'hi-IN';

  return (
    <header className="app-header">
      <div className="header-inner">
        <div className="header-left">
          <button
            type="button"
            className="btn btn-ghost"
            onClick={onBack}
            disabled={!canGoBack}
            aria-label={t.back}
          >
            <span aria-hidden="true">←</span> {t.back}
          </button>
          <div className="brand-wrap">
            <img
              src="/logo.png"
              alt="Secksathi"
              className="brand-logo"
              width="32"
              height="32"
            />
            <span className="brand-label">Secksathi · {t.appName}</span>
          </div>
        </div>

        <div className="header-actions">
          <button
            type="button"
            className="btn btn-ghost"
            onClick={onOpenAbout}
          >
            {t.aboutMsme}
          </button>

          <div className="lang-toggle-group">
            <button
              type="button"
              className="btn btn-ghost"
              onClick={() => onChangeLanguage(isHindi ? 'en-IN' : 'hi-IN')}
              aria-pressed={isHindi}
              aria-label="Toggle English and Hindi"
            >
              {isHindi ? 'EN / हिंदी' : 'EN / हिंदी'}
            </button>

            <label htmlFor="indian-lang-select" className="visually-hidden">
              {t.moreLanguages}
            </label>
            <select
              id="indian-lang-select"
              className="lang-select"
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
