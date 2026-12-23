import { useCallback, useEffect, useRef, useState } from 'react';
import { requestTts } from '../services/api';

// Audio already fetched, so replaying a screen is instant
const cache = new Map();

export function useSpeechPlayer({ languageCode, fallbackNoticeText, errorNoticeText }) {
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [statusMessage, setStatusMessage] = useState('');
  const audioRef = useRef(null);
  const busyRef = useRef(false);
  const runRef = useRef(0); // goes up on every stop, so old requests are ignored

  const stop = useCallback(() => {
    runRef.current += 1;
    busyRef.current = false;
    if (audioRef.current) {
      audioRef.current.pause();
      audioRef.current = null;
    }
    if ('speechSynthesis' in window) window.speechSynthesis.cancel();
    setIsSpeaking(false);
  }, []);

  useEffect(() => stop, [stop]);

  const speak = useCallback(
    async (text) => {
      const clean = (text || '').trim();
      if (!clean) return;

      // Second press means stop
      if (busyRef.current) {
        stop();
        return;
      }

      stop();
      const run = runRef.current;
      busyRef.current = true;
      setStatusMessage('');
      setIsSpeaking(true);

      try {
        const key = `${languageCode}|${clean}`;
        let src = cache.get(key);
        if (!src) {
          const res = await requestTts(clean, languageCode);
          src = `data:${res.mime_type || 'audio/wav'};base64,${res.audio_base64}`;
          cache.set(key, src);
        }
        if (run !== runRef.current) return; // stopped while loading

        const audio = new Audio(src);
        audioRef.current = audio;
        audio.onended = stop;
        await audio.play();
      } catch {
        if (run !== runRef.current) return;
        if (!('speechSynthesis' in window)) {
          stop();
          setStatusMessage(errorNoticeText);
          return;
        }
        const utterance = new SpeechSynthesisUtterance(clean);
        utterance.lang = languageCode;
        utterance.onend = () => {
          if (run === runRef.current) stop();
        };
        setStatusMessage(fallbackNoticeText);
        window.speechSynthesis.speak(utterance);
      }
    },
    [languageCode, stop, fallbackNoticeText, errorNoticeText]
  );

  return { isSpeaking, speak, stop, statusMessage };
}