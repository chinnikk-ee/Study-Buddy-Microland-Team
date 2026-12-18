import test from 'node:test';
import assert from 'node:assert/strict';
import { JSDOM } from 'jsdom';
import { mountStudyView } from '../src/study/study.js';

const samples = [{ id: 'sample:test', title: 'Sample title', subject: 'Networks' }];
const material = {
  note_id: 'sample:test', note_title: 'Sample title', summary: '<img src=x onerror=alert(1)>',
  key_concepts: Array.from({ length: 3 }, (_, i) => ({ term: `Concept ${i}`, explanation: 'Explanation' })),
  flashcards: Array.from({ length: 8 }, (_, i) => ({ question: `Question ${i}`, answer: `Answer ${i}`, source_excerpt: 'A supporting excerpt.' })),
};
const settle = () => new Promise(resolve => setImmediate(resolve));

function setup(t, fetcher, options = {}) {
  const dom = new JSDOM('<div id="root"></div>', { url: 'http://127.0.0.1:5173' });
  const globals = { document: dom.window.document, AbortController: dom.window.AbortController, AbortSignal: dom.window.AbortSignal, fetch: fetcher };
  const previous = Object.fromEntries(Object.keys(globals).map(name => [name, Object.getOwnPropertyDescriptor(globalThis, name)]));
  for (const [name, value] of Object.entries(globals)) Object.defineProperty(globalThis, name, { value, configurable: true, writable: true });
  const root = document.querySelector('#root');
  const view = mountStudyView(root, options);
  t.after(() => {
    view.destroy();
    dom.window.close();
    for (const [name, descriptor] of Object.entries(previous)) {
      if (descriptor) Object.defineProperty(globalThis, name, descriptor);
      else delete globalThis[name];
    }
  });
  return { dom, root, view, $: selector => root.querySelector(selector) };
}

test('rendered study screen loads samples, generates, flips and navigates safely', async t => {
  const { $, dom, root } = setup(t, async url => Response.json(url.endsWith('/samples') ? samples : material));
  await settle();
  assert.equal($('[data-action="generate"]').disabled, true);
  const select = $('#study-note');
  select.value = 'sample:test';
  select.dispatchEvent(new dom.window.Event('change'));
  $('[data-action="generate"]').click();
  await settle();
  assert.equal($('.study-results').hidden, false);
  assert.equal($('.summary-text').textContent, material.summary);
  assert.equal(root.querySelector('img'), null, 'AI output must be plain text');
  assert.equal($('.concept-list').children.length, 3);
  assert.match($('.flashcard').getAttribute('aria-label'), /Question 0/);
  $('.flashcard').click();
  assert.equal($('.flashcard').classList.contains('is-flipped'), true);
  assert.equal($('.card-front').getAttribute('aria-hidden'), 'true');
  assert.equal($('.source').hidden, false);
  assert.match($('.flashcard').getAttribute('aria-label'), /Answer 0/);
  $('[data-action="understood"]').click();
  assert.equal($('progress').value, 1);
  $('[data-action="next"]').click();
  assert.equal($('.question').textContent, 'Question 1');
  assert.equal($('.flashcard').classList.contains('is-flipped'), false);
  assert.equal($('.source').hidden, true);
  $('.flashcard').dispatchEvent(new dom.window.KeyboardEvent('keydown', { key: 'ArrowLeft', bubbles: true }));
  assert.equal($('.question').textContent, 'Question 0');
  assert.equal($('[data-action="previous"]').disabled, true);
});

test('rendered errors offer retry and external selection resets the result', async t => {
  let attempts = 0;
  const { $, view } = setup(t, async url => {
    if (url.endsWith('/samples')) return Response.json(samples);
    if (attempts++ === 0) return Response.json({ detail: { message: 'Provider is busy.' } }, { status: 429 });
    return Response.json(material);
  }, { noteId: 'sample:test' });
  await settle();
  $('[data-action="generate"]').click();
  await settle();
  assert.equal($('.error-panel').hidden, false);
  assert.equal($('.error-message').textContent, 'Provider is busy.');
  $('[data-action="retry"]').click();
  await settle();
  assert.equal($('.study-results').hidden, false);
  assert.equal($('.error-panel').hidden, true);
  view.setNote('saved:another', 'Another note');
  assert.equal($('#study-note').value, 'saved:another');
  assert.equal($('.study-results').hidden, true);
  assert.equal($('.empty-panel').hidden, false);
});

test('a saved note remains usable when the sample list is unavailable', async t => {
  const { $ } = setup(t, async () => { throw new TypeError('offline'); }, { noteId: 'saved-note' });
  await settle();
  assert.match($('.sample-status').textContent, /could not be loaded/);
  assert.equal($('#study-note').value, 'saved-note');
  assert.equal($('[data-action="generate"]').disabled, false);
});
