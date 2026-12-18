// State is independent of the DOM so another frontend framework can reuse it.
export function createStudySession(load, onChange = () => {}) {
  let controller;
  let revision = 0;
  let state = { noteId: '', status: 'idle', data: null, error: '', index: 0, flipped: false, understood: [] };
  const update = patch => { state = { ...state, ...patch }; onChange(state); };
  return {
    get state() { return state; },
    select(noteId) {
      revision++;
      controller?.abort();
      update({ noteId, status: 'idle', data: null, error: '', index: 0, flipped: false, understood: [] });
    },
    async generate() {
      if (!state.noteId || state.status === 'loading') return;
      const requestRevision = ++revision;
      controller?.abort();
      controller = new AbortController();
      update({ status: 'loading', error: '', data: null, index: 0, flipped: false, understood: [] });
      try {
        const data = await load(state.noteId, controller.signal);
        if (requestRevision === revision) update({ status: 'ready', data });
      } catch (error) {
        if (requestRevision === revision) update({ status: 'error', error: error.message || 'Could not generate study material. Please try again.' });
      }
    },
    flip() {
      if (state.status === 'ready') update({ flipped: !state.flipped });
    },
    move(delta) {
      if (!state.data) return;
      const index = Math.max(0, Math.min(state.data.flashcards.length - 1, state.index + delta));
      update({ index, flipped: false });
    },
    toggleUnderstood() {
      if (!state.data) return;
      const understood = state.understood.includes(state.index)
        ? state.understood.filter(index => index !== state.index)
        : [...state.understood, state.index];
      update({ understood });
    },
    destroy() { revision++; controller?.abort(); },
  };
}

export function validateResponse(data, noteId) {
  const text = value => typeof value === 'string' && value.trim().length > 0;
  if (!data || data.note_id !== noteId || !text(data.note_title) || !text(data.summary)
      || !Array.isArray(data.key_concepts) || data.key_concepts.length < 3
      || data.key_concepts.some(item => !item || !text(item.term) || !text(item.explanation))
      || !Array.isArray(data.flashcards) || data.flashcards.length < 8 || data.flashcards.length > 16
      || data.flashcards.some(card => !card || !text(card.question) || !text(card.answer) || !text(card.source_excerpt))) {
    throw new Error('The server returned incomplete study material. Please try again.');
  }
  return data;
}

export async function generateStudy(noteId, signal, apiBase, fetcher = fetch) {
  let response;
  try {
    response = await fetcher(`${apiBase}/api/study/generate`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ note_id: noteId }),
      signal: AbortSignal.any([signal, AbortSignal.timeout(110_000)]),
    });
  } catch (error) {
    if (signal.aborted) throw error;
    throw new Error(error.name === 'TimeoutError'
      ? 'Generation took too long. Please try again.'
      : 'Cannot reach the Study service. Check that the backend is running.');
  }
  let data;
  try { data = await response.json(); }
  catch { throw new Error('The server returned an unreadable response. Please try again.'); }
  if (!response.ok) {
    throw new Error(typeof data?.detail?.message === 'string'
      ? data.detail.message : 'Could not generate study material. Check the selected note and try again.');
  }
  return validateResponse(data, noteId);
}
