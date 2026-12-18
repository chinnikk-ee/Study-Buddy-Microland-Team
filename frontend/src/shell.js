import { mountStudyView } from './study/study.js';
import { mountQuiz } from './quiz/quiz.js';

const api = 'http://127.0.0.1:8000';
const select = document.querySelector('#note-select');
const notice = document.querySelector('#notice');
const study = mountStudyView(document.querySelector('#study-root'));
function page(id) { for (const s of document.querySelectorAll('.shell-main > section')) s.hidden = s.id !== id; }
document.querySelector('.shell-nav').addEventListener('click', e => { if (e.target.dataset.page) page(e.target.dataset.page); });
select.addEventListener('change', () => study.setNote(select.value));
const element = (tag, text) => { const e = document.createElement(tag); e.textContent = text; return e; };
mountQuiz(document.querySelector('#quiz-root'), {
  getSelectedNoteId: () => select.value,
  onComplete: async ({ quiz_id, answers }) => {
    notice.textContent = 'Saving your attempt…';
    try {
      const response = await fetch(`${api}/api/attempts`, {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({quiz_id, answers:answers.map((selected, question_id) => ({question_id:String(question_id), selected}))})});
      const data = await response.json(); if (!response.ok) throw new Error(typeof data.detail === 'string' ? data.detail : 'Could not save your attempt.');
      const root = document.querySelector('#results-root'); root.replaceChildren(element('h2', `Score: ${data.score} / ${data.total}`));
      if (data.topics?.length) { root.append(element('h3', 'Scores by topic')); for (const t of data.topics) root.append(element('p', `${t.topic}: ${t.score} / ${t.total}`)); }
      for (const q of data.questions || []) { const card=element('article',''); card.append(element('h3',q.question || 'Question'), element('p',`Your answer: ${q.selected ?? 'Unanswered'}`), element('p',`Correct answer: ${q.answer ?? q.correct_answer ?? ''}`), element('p',q.explanation || '')); root.append(card); }
      notice.textContent = ''; page('results');
    } catch (e) { notice.textContent = e.message || 'Could not save your attempt.'; }
  },
});
try {
  const response = await fetch(`${api}/api/study/samples`); if (!response.ok) throw new Error('Could not load sample notes.');
  const notes = await response.json(); select.replaceChildren(element('option', 'Select a note')); select.firstChild.value = '';
  for (const note of notes) { const option = element('option', `${note.subject} — ${note.title}`); option.value = note.id; select.append(option); }
} catch (e) { notice.textContent = 'Start the backend to load sample notes.'; select.replaceChildren(element('option', 'Notes unavailable')); select.firstChild.value = ''; }
