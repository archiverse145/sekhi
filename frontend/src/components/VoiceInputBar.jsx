import { useEffect } from 'react';
import { useVoiceRecorder } from '../hooks/useVoiceRecorder';

export function VoiceInputBar({ t, languageCode, screen, optionLabels, onConfirmOption }) {
  const { status, result, errorMessage, startOrToggleRecording, clearResult } =
    useVoiceRecorder({ languageCode, screen });

  useEffect(() => {
    clearResult();
    // reset voice prompt when navigating across screens/sub-views
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [screen]);

  const matchedDisplay =
    result?.matched_option && optionLabels[result.matched_option]
      ? optionLabels[result.matched_option]
      : result?.matched_label;

  return (
    <section className="voice-panel" aria-label="Voice answer">
      <div className="mic-row">
        <button
          type="button"
          className={`btn btn-mic ${status === 'recording' ? 'is-recording' : ''}`}
          onClick={startOrToggleRecording}
          disabled={status === 'processing'}
        >
          <span aria-hidden="true">{status === 'recording' ? '■' : '🎙️'}</span>
          <span>
            {status === 'recording'
              ? t.micRecording
              : status === 'processing'
                ? t.micProcessing
                : t.micTapToSpeak}
          </span>
        </button>

        {status === 'denied' && (
          <p className="field-hint" role="status">
            {t.micDeniedHint}
          </p>
        )}
      </div>

      {status === 'error' && errorMessage && (
        <div className="notice-box notice-error" role="alert">
          {errorMessage}. {t.micDeniedHint}
        </div>
      )}

      {result && (
        <div className="heard-confirm-box" role="region" aria-live="polite">
          <div>
            <strong>{t.micHeardLabel}</strong>{' '}
            <span>"{result.transcript || '...'}"</span>
          </div>

          {result.matched_option ? (
            <>
              <div>
                <strong>{t.micMatchedLabel}</strong> <span>{matchedDisplay}</span>
              </div>
              <p className="field-hint">{t.micConfirmPrompt}</p>
              <div className="confirm-actions">
                <button
                  type="button"
                  className="btn btn-primary"
                  onClick={() => {
                    const chosen = result.matched_option;
                    clearResult();
                    onConfirmOption(chosen);
                  }}
                >
                  {t.confirmBtn}
                </button>
                <button
                  type="button"
                  className="btn btn-secondary"
                  onClick={clearResult}
                >
                  {t.tryAgainBtn}
                </button>
              </div>
            </>
          ) : (
            <div className="confirm-actions">
              <p className="field-hint">{t.micNoMatch}</p>
              <button
                type="button"
                className="btn btn-secondary"
                onClick={clearResult}
              >
                {t.tryAgainBtn}
              </button>
            </div>
          )}
        </div>
      )}
    </section>
  );
}
