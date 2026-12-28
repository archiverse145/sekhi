const API_BASE = (import.meta.env.VITE_API_BASE_URL || '').replace(/\/$/, '');

function buildUrl(path) {
  return `${API_BASE}${path}`;
}

async function parseError(response) {
  try {
    const data = await response.json();
    if (data?.detail) return String(data.detail);
  } catch {
    // ignore non-json errors
  }
  return `Request failed (${response.status})`;
}

export async function fetchHealth() {
  const res = await fetch(buildUrl('/api/health'));
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function requestTts(text, languageCode) {
  const res = await fetch(buildUrl('/api/voice/tts'), {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text, language_code: languageCode }),
  });
  if (!res.ok) {
    const err = new Error(await parseError(res));
    err.status = res.status;
    throw err;
  }
  return res.json();
}

export async function requestStt(audioBlob, languageCode, screen) {
  const form = new FormData();
  form.append('audio', audioBlob, 'recording.webm');
  form.append('language_code', languageCode);
  form.append('screen', screen);

  const res = await fetch(buildUrl('/api/voice/stt'), {
    method: 'POST',
    body: form,
  });
  if (!res.ok) {
    const err = new Error(await parseError(res));
    err.status = res.status;
    throw err;
  }
  return res.json();
}

export async function requestTranslateBatch(texts, targetLanguageCode) {
  const res = await fetch(buildUrl('/api/translate'), {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      texts,
      source_language_code: 'en-IN',
      target_language_code: targetLanguageCode,
    }),
  });
  if (!res.ok) {
    const err = new Error(await parseError(res));
    err.status = res.status;
    throw err;
  }
  return res.json();
}

export async function parseCertificateUpload(file) {
  const form = new FormData();
  form.append('file', file);

  const res = await fetch(buildUrl('/api/certificate/parse'), {
    method: 'POST',
    body: form,
  });
  if (!res.ok) {
    throw new Error(await parseError(res));
  }
  return res.json();
}

export async function parseFssaiUtterance(text) {
  const res = await fetch(buildUrl('/api/fssai/parse'), {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text }),
  });
  if (!res.ok) {
    throw new Error(await parseError(res));
  }
  return res.json();
}

export async function evaluateFssaiJourney(facts, previousFacts = null) {
  const res = await fetch(buildUrl('/api/fssai/evaluate'), {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ facts, previous_facts: previousFacts }),
  });
  if (!res.ok) {
    throw new Error(await parseError(res));
  }
  return res.json();
}
