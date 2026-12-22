import { useCallback, useEffect, useRef, useState } from 'react';
import { requestStt } from '../services/api';

export function useVoiceRecorder({ languageCode, screen }) {
  const [status, setStatus] = useState('idle'); // idle | recording | processing | denied | error
  const [result, setResult] = useState(null);
  const [errorMessage, setErrorMessage] = useState('');
  const mediaRecorderRef = useRef(null);
  const streamRef = useRef(null);
  const chunksRef = useRef([]);

  const cleanupStream = useCallback(() => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }
  }, []);

  useEffect(() => cleanupStream, [cleanupStream]);

  const clearResult = useCallback(() => {
    setResult(null);
    setErrorMessage('');
    if (status !== 'denied') {
      setStatus('idle');
    }
  }, [status]);

  const stopRecording = useCallback(() => {
    if (mediaRecorderRef.current && mediaRecorderRef.current.state === 'recording') {
      mediaRecorderRef.current.stop();
    }
  }, []);

  const startOrToggleRecording = useCallback(async () => {
    if (status === 'recording') {
      stopRecording();
      return;
    }

    if (
      typeof navigator === 'undefined' ||
      !navigator.mediaDevices?.getUserMedia ||
      typeof MediaRecorder === 'undefined'
    ) {
      setStatus('denied');
      return;
    }

    setErrorMessage('');
    setResult(null);

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;
      chunksRef.current = [];

      const recorder = new MediaRecorder(stream);
      mediaRecorderRef.current = recorder;

      recorder.ondataavailable = (event) => {
        if (event.data && event.data.size > 0) {
          chunksRef.current.push(event.data);
        }
      };

      recorder.onstop = async () => {
        cleanupStream();
        const blob = new Blob(chunksRef.current, {
          type: recorder.mimeType || 'audio/webm',
        });
        if (!blob.size) {
          setStatus('idle');
          return;
        }
        setStatus('processing');
        try {
          const stt = await requestStt(blob, languageCode, screen);
          setResult(stt);
          setStatus('idle');
        } catch (err) {
          setErrorMessage(err?.message || 'Voice processing failed.');
          setStatus('error');
        }
      };

      recorder.start();
      setStatus('recording');
    } catch {
      cleanupStream();
      setStatus('denied');
    }
  }, [status, stopRecording, cleanupStream, languageCode, screen]);

  return {
    status,
    result,
    errorMessage,
    startOrToggleRecording,
    clearResult,
  };
}
