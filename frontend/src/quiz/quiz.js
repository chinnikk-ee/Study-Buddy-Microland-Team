/** Mount the quiz screen. The host supplies the selected note and handles completed answers. */
export function mountQuiz(container, { getSelectedNoteId, onComplete, apiBase = 'http://127.0.0.1:8000', durationSeconds = 300 }) {
  let quiz = null, answers = [], index = 0, timer = null, remaining = durationSeconds;
  const make = (tag, text) => { const node = document.createElement(tag); if (text !== undefined) node.textContent = text; return node; };
  container.replaceChildren();
  const title = make('h2', 'Quiz setup');
  const form = document.createElement('form');
  form.innerHTML = '<label>Questions <input name="count" type="number" min="5" max="10" value="5" required></label> <label>Difficulty <select name="difficulty"><option>easy</option><option selected>medium</option><option>hard</option></select></label> <label>Type <select name="type"><option value="mcq">Multiple choice</option><option value="true_false">True / False</option></select></label> <button type="submit">Generate quiz</button>';
  const status = make('p'); status.setAttribute('role', 'status');
  const output = make('div');
  container.append(title, form, status, output);
  function render() {
    const q = quiz.questions[index]; output.replaceChildren();
    output.append(make('p', `Question ${index + 1} of ${quiz.questions.length} · ${q.topic}`));
    const clock = make('p', ''); clock.id = 'quiz-timer'; output.append(clock);
    output.append(make('h3', q.question));
    for (const option of q.options) {
      const label = make('label'), radio = make('input'); radio.type = 'radio'; radio.name = 'quiz-answer'; radio.value = option;
      radio.checked = answers[index] === option; radio.addEventListener('change', () => { answers[index] = option; });
      label.append(radio, document.createTextNode(' ' + option)); output.append(label, make('br'));
    }
    if (index > 0) { const previous = make('button', 'Previous'); previous.type = 'button'; previous.onclick = () => { index--; render(); }; output.append(previous); }
    const next = make('button', index === answers.length - 1 ? 'Finish quiz' : 'Next'); next.type = 'button';
    next.onclick = () => { if (answers[index] === null) { status.textContent = 'Choose an answer before continuing.'; return; } status.textContent = ''; if (index < answers.length - 1) { index++; render(); } else finish(); };
    output.append(next); updateClock();
  }
  function updateClock() { const clock = output.querySelector('#quiz-timer'); if (clock) clock.textContent = `Time remaining: ${Math.floor(remaining / 60)}:${String(remaining % 60).padStart(2, '0')}`; }
  function finish() { clearInterval(timer); timer = null; output.replaceChildren(make('p', 'Quiz complete.')); onComplete({ quiz_id: quiz.quiz_id, note_id: quiz.note_id, answers: answers.slice() }); }
  form.addEventListener('submit', async event => {
    event.preventDefault(); const noteId = getSelectedNoteId();
    if (!noteId) { status.textContent = 'Select a note before generating a quiz.'; return; }
    const values = new FormData(form); form.querySelector('button').disabled = true; status.textContent = 'Generating quiz…';
    try {
      const response = await fetch(`${apiBase}/api/quizzes/generate`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ note_id: String(noteId), count: Number(values.get('count')), difficulty: values.get('difficulty'), type: values.get('type') }) });
      const data = await response.json(); if (!response.ok) throw new Error(typeof data.detail === 'string' ? data.detail : 'Could not generate the quiz.');
      clearInterval(timer); quiz = data; index = 0; answers = Array(quiz.questions.length).fill(null); remaining = durationSeconds; status.textContent = ''; render();
      timer = setInterval(() => { remaining--; updateClock(); if (remaining <= 0) finish(); }, 1000);
    } catch (error) { status.textContent = error.message || 'Could not connect to the server.'; }
    finally { form.querySelector('button').disabled = false; }
  });
  return () => { clearInterval(timer); container.replaceChildren(); };
}
