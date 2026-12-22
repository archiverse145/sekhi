import { useRef, useState } from 'react';
import { ListenButton } from '../components/ListenButton';
import { parseCertificateUpload } from '../services/api';

const UDYAM_REGEX = /^UDYAM-[A-Z]{2}-\d{2}-\d{7}$/;

export function UdyamExistingScreen({
  t,
  details,
  onChangeDetails,
  onConfirm,
  isSpeaking,
  onSpeak,
}) {
  const [uploadStatus, setUploadStatus] = useState('');
  const [isParsing, setIsParsing] = useState(false);
  const [touchedNumber, setTouchedNumber] = useState(false);
  const [submitError, setSubmitError] = useState('');
  const numberInputRef = useRef(null);
  const nameInputRef = useRef(null);

  const normalizedNumber = (details.udyamNumber || '').trim().toUpperCase();
  const isNumberValid = UDYAM_REGEX.test(normalizedNumber);
  const showNumberError = touchedNumber && normalizedNumber.length > 0 && !isNumberValid;

  const spokenText = [
    t.s2aTitle,
    t.s2aUploadLabel,
    t.s2aOrManual,
    t.notVerifiedGovtLabel,
    t.s2aDoNotRegisterAgain,
  ].join('. ');

  const handleFileChange = async (event) => {
    const file = event.target.files?.[0];
    if (!file) return;

    setIsParsing(true);
    setUploadStatus('');
    try {
      const res = await parseCertificateUpload(file);
      onChangeDetails({
        ...details,
        udyamNumber: res.udyam_number || details.udyamNumber,
        businessName: res.business_name || details.businessName,
        category: res.category || details.category,
        activity: res.activity || details.activity,
        uploadedFileName: file.name,
      });
      setUploadStatus(res.message);
    } catch {
      setUploadStatus(t.s2aUploadHelp);
    } finally {
      setIsParsing(false);
    }
  };

  const handleSubmit = (event) => {
    event.preventDefault();
    setTouchedNumber(true);

    if (!isNumberValid) {
      setSubmitError(t.s2aUdyamNumberError);
      numberInputRef.current?.focus();
      return;
    }
    if (!(details.businessName || '').trim()) {
      setSubmitError(t.s2aMissingFieldsError);
      nameInputRef.current?.focus();
      return;
    }

    setSubmitError('');
    onChangeDetails({
      ...details,
      udyamNumber: normalizedNumber,
      businessName: details.businessName.trim(),
      activity: (details.activity || '').trim(),
    });
    onConfirm();
  };

  return (
    <section className="screen-card" aria-labelledby="s2a-heading">
      <div className="screen-top">
        <h1 id="s2a-heading" className="screen-title" tabIndex={-1}>
          {t.s2aTitle}
        </h1>
        <ListenButton
          t={t}
          isSpeaking={isSpeaking}
          onClick={() => onSpeak(spokenText)}
        />
      </div>

      <span className="badge-unverified">{t.notVerifiedGovtLabel}</span>

      <div className="upload-box">
        <label htmlFor="udyam-cert-upload">
          <strong>{t.s2aUploadLabel}</strong>
        </label>
        <input
          id="udyam-cert-upload"
          type="file"
          accept=".pdf,image/*"
          onChange={handleFileChange}
          disabled={isParsing}
        />
        <p className="field-hint">{uploadStatus || t.s2aUploadHelp}</p>
      </div>

      <form className="form-stack" onSubmit={handleSubmit} noValidate>
        <p className="screen-subtitle">{t.s2aOrManual}</p>

        <div className="form-grid-2">
          <div className="field">
            <label htmlFor="udyam-number">{t.s2aUdyamNumberLabel}</label>
            <span id="udyam-number-help" className="field-hint">
              {t.s2aUdyamNumberHelp}
            </span>
            <input
              ref={numberInputRef}
              id="udyam-number"
              name="udyamNumber"
              type="text"
              value={details.udyamNumber}
              placeholder="UDYAM-MH-12-0012345"
              aria-describedby="udyam-number-help"
              aria-invalid={showNumberError || Boolean(submitError && !isNumberValid)}
              autoCorrect="off"
              autoCapitalize="characters"
              spellCheck={false}
              enterKeyHint="next"
              required
              onChange={(e) => {
                setSubmitError('');
                onChangeDetails({ ...details, udyamNumber: e.target.value.toUpperCase() });
              }}
              onBlur={() => setTouchedNumber(true)}
            />
            {showNumberError && (
              <p className="field-error" role="alert">
                {t.s2aUdyamNumberError}
              </p>
            )}
          </div>

          <div className="field">
            <label htmlFor="business-name">{t.s2aBusinessNameLabel}</label>
            <input
              ref={nameInputRef}
              id="business-name"
              name="businessName"
              type="text"
              value={details.businessName}
              enterKeyHint="next"
              required
              aria-invalid={Boolean(submitError && !(details.businessName || '').trim())}
              onChange={(e) => {
                setSubmitError('');
                onChangeDetails({ ...details, businessName: e.target.value });
              }}
            />
          </div>

          <div className="field">
            <label htmlFor="udyam-category">{t.s2aCategoryLabel}</label>
            <select
              id="udyam-category"
              name="category"
              value={details.category}
              onChange={(e) => onChangeDetails({ ...details, category: e.target.value })}
            >
              <option value="">{t.s2aSelectCategory}</option>
              <option value="Micro">{t.microName}</option>
              <option value="Small">{t.smallName}</option>
              <option value="Medium">{t.mediumName}</option>
            </select>
          </div>

          <div className="field">
            <label htmlFor="udyam-activity">{t.s2aActivityLabel}</label>
            <input
              id="udyam-activity"
              name="activity"
              type="text"
              value={details.activity}
              enterKeyHint="done"
              onChange={(e) => onChangeDetails({ ...details, activity: e.target.value })}
            />
          </div>
        </div>

        {submitError && (
          <div className="notice-box notice-error" role="alert">
            {submitError}
          </div>
        )}

        <div className="notice-box notice-info" role="status">
          {t.s2aDoNotRegisterAgain}
        </div>

        <button type="submit" className="btn btn-primary">
          {t.s2aConfirmAndContinue}
        </button>
      </form>
    </section>
  );
}
