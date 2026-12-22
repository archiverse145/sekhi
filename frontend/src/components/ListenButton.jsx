export function ListenButton({ t, isSpeaking, onClick }) {
  return (
    <button
      type="button"
      className="btn btn-listen"
      aria-pressed={isSpeaking}
      onClick={onClick}
    >
      <span aria-hidden="true">{isSpeaking ? '■' : '🔊'}</span>
      <span>{isSpeaking ? t.stopListening : t.listen}</span>
    </button>
  );
}
