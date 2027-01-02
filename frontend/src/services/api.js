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

export async function fetchPrivacyGuardrails() {
  const res = await fetch(buildUrl('/api/fssai/privacy'));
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

export async function requestStt(audioBlob, languageCode, screen = 'fssai_step1') {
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

export async function parseFssaiMultilingual(text, languageCode = 'auto') {
  const res = await fetch(buildUrl('/api/fssai/parse-multilingual'), {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      text,
      language_code: languageCode === 'auto' ? null : languageCode,
    }),
  });
  if (!res.ok) {
    throw new Error(await parseError(res));
  }
  return res.json();
}

export async function evaluateFssaiJourney(
  facts,
  previousFacts = null,
  languageCode = 'en-IN',
  includeExplanation = true
) {
  const res = await fetch(buildUrl('/api/fssai/evaluate'), {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      facts,
      previous_facts: previousFacts,
      language_code: languageCode,
      include_explanation: includeExplanation,
    }),
  });
  if (!res.ok) {
    throw new Error(await parseError(res));
  }
  return res.json();
}

export async function requestGroundedExplanation(facts, previousFacts = null, languageCode = 'en-IN') {
  const res = await fetch(buildUrl('/api/fssai/explain'), {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      facts,
      previous_facts: previousFacts,
      language_code: languageCode,
    }),
  });
  if (!res.ok) {
    throw new Error(await parseError(res));
  }
  return res.json();
}

export async function uploadFssaiDocument(file, { sessionId, docType, consentGiven, verbalTurnoverInr }) {
  const form = new FormData();
  form.append('file', file);
  form.append('session_id', sessionId);
  form.append('doc_type', docType);
  form.append('consent_given', String(Boolean(consentGiven)));
  if (verbalTurnoverInr !== null && verbalTurnoverInr !== undefined) {
    form.append('verbal_turnover_inr', String(verbalTurnoverInr));
  }

  const res = await fetch(buildUrl('/api/documents/upload'), {
    method: 'POST',
    body: form,
  });
  if (!res.ok) {
    throw new Error(await parseError(res));
  }
  return res.json();
}

export async function uploadSampleDocument({ sessionId, docType, scenario, consentGiven, verbalTurnoverInr }) {
  const res = await fetch(buildUrl('/api/documents/sample'), {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      session_id: sessionId,
      doc_type: docType,
      scenario,
      consent_given: Boolean(consentGiven),
      verbal_turnover_inr: verbalTurnoverInr ?? null,
    }),
  });
  if (!res.ok) {
    throw new Error(await parseError(res));
  }
  return res.json();
}

export async function deleteSessionDocument(sessionId, docId) {
  const res = await fetch(buildUrl(`/api/documents/${encodeURIComponent(sessionId)}/${encodeURIComponent(docId)}`), {
    method: 'DELETE',
  });
  if (!res.ok) {
    throw new Error(await parseError(res));
  }
  return res.json();
}

export async function purgeSessionDocuments(sessionId) {
  const res = await fetch(buildUrl(`/api/documents/${encodeURIComponent(sessionId)}`), {
    method: 'DELETE',
  });
  if (!res.ok) {
    throw new Error(await parseError(res));
  }
  return res.json();
}

export async function exportFssaiPdf(facts, previousFacts = null, exportType = 'full_pack', languageCode = 'en-IN') {
  const res = await fetch(buildUrl('/api/fssai/export/pdf'), {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      facts,
      previous_facts: previousFacts,
      export_type: exportType,
      language_code: languageCode,
    }),
  });
  if (!res.ok) {
    throw new Error(await parseError(res));
  }
  const blob = await res.blob();
  const disposition = res.headers.get('Content-Disposition') || '';
  const match = disposition.match(/filename="([^"]+)"/);
  const filename = match ? match[1] : `sekhi-${exportType}.pdf`;

  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
  return { filename, size: blob.size };
}
