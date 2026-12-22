import { useCallback, useEffect, useRef, useState } from 'react';
import { requestTts } from '../services/api';

function base64ToBlobUrl(base64, mimeType) {
  const byteChars = atob(base64);
  const bytes = new Uint8Array(byteChars.length);
  for (let i = 0; i < byteChars.length; i += 1) {
    bytes[i] = byteChars.charCodeAt(i);
  }
  const blob = new Blob([bytes], { type: mimeType });
  return URL.createObjectURL(blob);
}

export function useSpeechPlayer({ languageCode, fallbackNoticeText, errorNoticeText }) {
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [statusMessage, setStatusMessage] = useState('');
  const audioRef = useRef(null);
  const objectUrlRef = useRef('');

  const stop = useCallback(() => {
    if (audioRef.current) {
      audioRef.current.pause();
      audioRef.current.currentTime = 0;
      audioRef.current = null;
    }
    if (objectUrlRef.current) {
      URL.revokeObjectURL(objectUrlRef.current);
      objectUrlRef.current = '';
    }
    if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
      window.speechSynthesis.cancel();
    }
    setIsSpeaking(false);
  }, []);

  useEffect(() => stop, [stop]);

  const speak = useCallback(
    async (text) => {
      const clean = (text || '').trim();
      if (!clean) return;

      if (isSpeaking) {
        stop();
        return;
      }

      setStatusMessage('');
      setIsSpeaking(true);

      try {
        const res = await requestTts(clean, languageCode);
        const url = base64ToBlobUrl(res.audio_base64, res.mime_type || 'audio/wav');
        objectUrlRef.current = url;
        const audio = new Audio(url);
        audioRef.current = audio;
        audio.onended = () => stop();
        audio.onerror = () => {
          stop();
          setStatusMessage(errorNoticeText);
        };
        await audio.play();
        return;
      } catch {
        // Fallback to browser Web Speech API so "Listen" remains helpful if Sarvam key is not set yet
        if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
          const utterance = new SpeechSynthesisUtterance(clean);
          utterance.lang = languageCode;
          utterance.onend = () => setIsSpeaking(false);
          utterance.onerror = () => {
            setIsSpeaking(false);
            setStatusMessage(errorNoticeText);
          };
          setStatusMessage(fallbackNoticeText);
          window.speechSynthesis.speak(utterance);
          return;
        }
        setIsSpeaking(false);
        setStatusMessage(errorNoticeText);
      }
    },
    [isSpeaking, languageCode, stop, fallbackNoticeText, errorNoticeText]
  );

  return { isSpeaking, speak, stop, statusMessage };
}
