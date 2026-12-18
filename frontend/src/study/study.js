import { createStudySession, generateStudy } from './session.js';

export function mountStudyView(root, { noteId = '', apiBase = 'http://127.0.0.1:8000' } = {}) {
  root.innerHTML = `
    <div class="study-app">
      <header class="topbar"><a class="brand" href="/">sb<span>StudyBuddy</span></a><span class="section-tag">YOUR STUDY SPACE</span></header>
      <main>
        <section class="intro"><p class="eyebrow">LESS REREADING. MORE UNDERSTANDING.</p><h1>Make your notes<br><em>make sense.</em></h1><p class="lede">See the big picture, connect the concepts, and test your recall. One note at a time.</p></section>
        <section class="note-panel" aria-label="Choose a note">
          <div class="note-input"><label for="study-note">What are we studying?</label><select id="study-note"><option value="">Choose a sample note</option></select><p class="muted note-hint">Choose a supplied sample, or open a saved note from the Notes Library.</p></div>
          <button type="button" class="primary" data-action="generate" disabled>Build my study set <span aria-hidden="true">↗</span></button>
        </section>
        <p class="sample-status muted" role="status"></p>
        <div class="error-panel" role="alert" hidden><strong>Let's try that again.</strong><p class="error-message"></p><button type="button" data-action="retry">Retry generation</button></div>
        <section class="loading-panel" role="status" hidden><span class="spinner" aria-hidden="true"></span><h2>Finding the ideas that matter…</h2><p>Building your summary, concepts and flashcards from this note.</p></section>
        <section class="empty-panel"><span class="empty-symbol" aria-hidden="true">✦</span><h2>A little clarity goes a long way.</h2><p>Select a note above to create your study set.</p><div class="steps"><span>01 &nbsp; Get the overview</span><span>02 &nbsp; Connect the concepts</span><span>03 &nbsp; Practice recall</span></div></section>
        <div class="study-results" hidden>
          <div class="results-heading"><div><p class="eyebrow">YOUR STUDY SET</p><h2 class="note-title"></h2></div><span class="card-count"></span></div>
          <div class="study-grid">
            <div class="reading-column">
              <section class="summary-panel"><p class="eyebrow">01 / THE BIG PICTURE</p><h2>In a nutshell</h2><p class="summary-text"></p></section>
              <section class="concept-panel"><p class="eyebrow">02 / BUILDING BLOCKS</p><h2>Key concepts</h2><dl class="concept-list"></dl></section>
            </div>
            <section class="recall-panel" aria-label="Flashcard practice">
              <div class="recall-heading"><div><p class="eyebrow">03 / ACTIVE RECALL</p><h2>Think. Flip. Remember.</h2></div><span class="position" aria-live="polite"></span></div>
              <button type="button" class="flashcard" data-action="flip" aria-label="Show answer">
                <span class="card-inner"><span class="card-face card-front"><span class="face-label">THE QUESTION</span><span class="question"></span><span class="flip-hint">Think of your answer, then flip ↻</span></span><span class="card-face card-back" aria-hidden="true"><span class="face-label">THE ANSWER</span><span class="answer"></span><span class="flip-hint">Flip back to the question ↻</span></span></span>
              </button>
              <details class="source" hidden><summary>See supporting note excerpt</summary><blockquote></blockquote></details>
              <div class="card-controls"><button type="button" data-action="previous" aria-label="Previous flashcard">← Previous</button><button type="button" data-action="understood" aria-pressed="false">Got it ✓</button><button type="button" data-action="next" aria-label="Next flashcard">Next →</button></div>
              <div class="progress-heading"><span class="progress-label" aria-live="polite"></span><span>THIS SESSION</span></div><progress value="0" max="8" aria-label="Cards understood"></progress>
              <p class="practice-hint muted">Use ← → to navigate. Select a card and press Enter to flip.</p>
            </section>
          </div>
          <p class="ai-note">AI can make mistakes. Check explanations against your notes. Source excerpts support review; they do not guarantee an answer is correct.</p>
        </div>
      </main><footer>Made for the moment it clicks.<span>StudyBuddy · Study View</span></footer>
    </div>`;
  const $ = selector => root.querySelector(selector);
  const noteSelect = $('#study-note');
  const text = (selector, value) => { $(selector).textContent = value; };
  let renderedData;
  let alive = true;
  const lifetime = new AbortController();
  const session = createStudySession((id, signal) => generateStudy(id, signal, apiBase), render);

  function render(state) {
    $('[data-action="generate"]').disabled = !state.noteId || state.status === 'loading';
    $('[data-action="generate"]').textContent = state.status === 'loading' ? 'Building your set…' : state.data ? 'Regenerate study set ↗' : 'Build my study set ↗';
    $('.loading-panel').hidden = state.status !== 'loading';
    $('.error-panel').hidden = state.status !== 'error';
    text('.error-message', state.error);
    $('.empty-panel').hidden = state.status !== 'idle';
    $('.study-results').hidden = state.status !== 'ready';
    $('.note-panel').setAttribute('aria-busy', String(state.status === 'loading'));
    if (!state.data) { renderedData = null; return; }
    const data = state.data;
    if (renderedData !== data) {
      text('.note-title', data.note_title);
      text('.summary-text', data.summary);
      text('.card-count', `${data.flashcards.length} flashcards · ${data.key_concepts.length} concepts`);
      $('.concept-list').replaceChildren(...data.key_concepts.map(concept => {
        const group = document.createElement('div');
        const term = document.createElement('dt');
        const explanation = document.createElement('dd');
        term.textContent = concept.term;
        explanation.textContent = concept.explanation;
        group.append(term, explanation);
        return group;
      }));
      renderedData = data;
    }
    const card = data.flashcards[state.index];
    text('.question', card.question);
    text('.answer', card.answer);
    text('.position', `${state.index + 1} / ${data.flashcards.length}`);
    const flashcard = $('.flashcard');
    flashcard.classList.toggle('is-flipped', state.flipped);
    flashcard.setAttribute('aria-label', state.flipped
      ? `Answer: ${card.answer}. Show question.`
      : `Question ${state.index + 1}: ${card.question}. Show answer.`);
    $('.card-front').setAttribute('aria-hidden', String(state.flipped));
    $('.card-back').setAttribute('aria-hidden', String(!state.flipped));
    $('.source').hidden = !state.flipped;
    if (!state.flipped) $('.source').open = false;
    text('.source blockquote', card.source_excerpt);
    $('[data-action="previous"]').disabled = state.index === 0;
    $('[data-action="next"]').disabled = state.index === data.flashcards.length - 1;
    const understood = state.understood.includes(state.index);
    $('[data-action="understood"]').setAttribute('aria-pressed', String(understood));
    text('[data-action="understood"]', understood ? 'Understood ✓' : 'Got it ✓');
    text('.progress-label', `${state.understood.length} of ${data.flashcards.length} understood`);
    $('progress').max = data.flashcards.length;
    $('progress').value = state.understood.length;
  }

  function setNote(id, title = 'Selected note from library') {
    if (id && !Array.from(noteSelect.options).some(option => option.value === id)) {
      const option = document.createElement('option');
      option.value = id;
      option.textContent = title;
      noteSelect.append(option);
    }
    noteSelect.value = id;
    session.select(id);
  }
  root.addEventListener('click', event => {
    const action = event.target.closest('[data-action]')?.dataset.action;
    if (action === 'generate' || action === 'retry') void session.generate();
    if (action === 'flip') session.flip();
    if (action === 'previous') session.move(-1);
    if (action === 'next') session.move(1);
    if (action === 'understood') session.toggleUnderstood();
  }, { signal: lifetime.signal });
  root.addEventListener('keydown', event => {
    if (event.target.closest('input, select, textarea') || session.state.status !== 'ready') return;
    if (event.key === 'ArrowLeft' || event.key === 'ArrowRight') {
      event.preventDefault();
      session.move(event.key === 'ArrowLeft' ? -1 : 1);
    }
  }, { signal: lifetime.signal });
  noteSelect.addEventListener('change', () => session.select(noteSelect.value), { signal: lifetime.signal });
  setNote(noteId);

  void (async () => {
    try {
      const response = await fetch(`${apiBase}/api/study/samples`, { signal: AbortSignal.any([lifetime.signal, AbortSignal.timeout(10_000)]) });
      if (!response.ok) throw new Error('Samples unavailable');
      const samples = await response.json();
      if (!Array.isArray(samples) || samples.some(note => !note || typeof note.id !== 'string' || typeof note.title !== 'string' || typeof note.subject !== 'string')) throw new Error('Invalid sample list');
      if (!alive) return;
      for (const note of samples) {
        let option = Array.from(noteSelect.options).find(item => item.value === note.id);
        if (!option) { option = document.createElement('option'); option.value = note.id; noteSelect.append(option); }
        option.textContent = `${note.subject} — ${note.title}`;
      }
    } catch {
      if (alive) text('.sample-status', 'Sample notes could not be loaded. Check the backend connection and reload the page.');
    }
  })();
  return {
    setNote,
    destroy() { alive = false; lifetime.abort(); session.destroy(); root.replaceChildren(); },
  };
}
