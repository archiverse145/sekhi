import { useEffect, useState } from 'react';
import { EN_COPY } from '../data/translations.en';
import { HI_COPY } from '../data/translations.hi';
import { getLanguageMeta } from '../data/languages';
import { requestTranslateBatch } from '../services/api';

const CACHE_PREFIX = 'udyam_i18n_v1_';

export function useI18n() {
  const [languageCode, setLanguageCode] = useState('en-IN');
  const [dynamicPacks, setDynamicPacks] = useState({});
  const [isTranslating, setIsTranslating] = useState(false);
  const [translateNotice, setTranslateNotice] = useState('');

  useEffect(() => {
    const meta = getLanguageMeta(languageCode);
    document.documentElement.lang = meta.htmlLang;
  }, [languageCode]);

  useEffect(() => {
    let cancelled = false;
    if (languageCode === 'en-IN' || languageCode === 'hi-IN') {
      setTranslateNotice('');
      setIsTranslating(false);
      return;
    }

    if (dynamicPacks[languageCode]) {
      setTranslateNotice('');
      return;
    }

    try {
      const cached = localStorage.getItem(`${CACHE_PREFIX}${languageCode}`);
      if (cached) {
        const parsed = JSON.parse(cached);
        setDynamicPacks((prev) => ({ ...prev, [languageCode]: parsed }));
        return;
      }
    } catch {
      // ignore storage errors
    }

    setIsTranslating(true);
    setTranslateNotice('');

    requestTranslateBatch(EN_COPY, languageCode)
      .then((res) => {
        if (cancelled) return;
        const translated = { ...EN_COPY, ...(res.translations || {}) };
        setDynamicPacks((prev) => ({ ...prev, [languageCode]: translated }));
        try {
          localStorage.setItem(`${CACHE_PREFIX}${languageCode}`, JSON.stringify(translated));
        } catch {
          // ignore quota errors
        }
      })
      .catch(() => {
        if (cancelled) return;
        setTranslateNotice(
          'Live Indian language translation requires Sarvam API key in backend/.env. Showing English text.'
        );
      })
      .finally(() => {
        if (!cancelled) setIsTranslating(false);
      });

    return () => {
      cancelled = true;
    };
  }, [languageCode, dynamicPacks]);

  const t =
    languageCode === 'hi-IN'
      ? HI_COPY
      : languageCode === 'en-IN'
        ? EN_COPY
        : dynamicPacks[languageCode] || EN_COPY;

  return {
    languageCode,
    setLanguageCode,
    t,
    isTranslating,
    translateNotice,
  };
}
