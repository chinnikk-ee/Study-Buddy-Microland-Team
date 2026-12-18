import test from 'node:test';
import assert from 'node:assert/strict';
import { createStudySession, generateStudy, validateResponse } from '../src/study/session.js';

const material = (noteId = 'note-a') => ({
  note_id: noteId, note_title: 'Networks', summary: 'A summary.',
  key_concepts: Array.from({ length: 3 }, (_, i) => ({ term: `Concept ${i}`, explanation: 'Explanation.' })),
  flashcards: Array.from({ length: 8 }, (_, i) => ({ question: `Question ${i}`, answer: `Answer ${i}`, source_excerpt: 'Text from the note.' })),
});

test('generating, flipping, bounded navigation and understood tracking', async () => {
  const session = createStudySession(async id => material(id));
  session.select('note-a');
  await session.generate();
  assert.equal(session.state.status, 'ready');
  session.flip();
  assert.equal(session.state.flipped, true);
  session.toggleUnderstood();
  assert.deepEqual(session.state.understood, [0]);
  session.move(1);
  assert.equal(session.state.index, 1);
  assert.equal(session.state.flipped, false);
  session.move(100);
  assert.equal(session.state.index, 7);
  session.move(-100);
  session.toggleUnderstood();
  assert.deepEqual(session.state.understood, []);
  assert.equal(session.state.index, 0);
});

test('switching notes cancels a request and ignores a late response', async () => {
  let finish, signal;
  const session = createStudySession((id, requestSignal) => {
    signal = requestSignal;
    return new Promise(resolve => { finish = resolve; });
  });
  session.select('note-a');
  const pending = session.generate();
  session.select('note-b');
  assert.equal(signal.aborted, true);
  finish(material('note-a'));
  await pending;
  assert.equal(session.state.noteId, 'note-b');
  assert.equal(session.state.data, null);
  assert.equal(session.state.status, 'idle');
});

test('switching notes discards stale failures and resets the study set', async () => {
  let fail;
  const session = createStudySession(() => new Promise((resolve, reject) => { fail = reject; }));
  session.select('note-a');
  const pending = session.generate();
  session.select('note-b');
  fail(new Error('Old note failure'));
  await pending;
  assert.equal(session.state.error, '');
  assert.equal(session.state.status, 'idle');
});

test('no note and duplicate clicks do not start extra generation requests', async () => {
  let calls = 0, finish;
  const session = createStudySession(() => { calls++; return new Promise(resolve => { finish = resolve; }); });
  await session.generate();
  assert.equal(calls, 0);
  session.select('note-a');
  const pending = session.generate();
  await session.generate();
  assert.equal(calls, 1);
  finish(material());
  await pending;
});

test('a failed generation can be retried', async () => {
  let count = 0;
  const session = createStudySession(async () => {
    if (count++ === 0) throw new Error('Rate limited');
    return material();
  });
  session.select('note-a');
  await session.generate();
  assert.equal(session.state.status, 'error');
  assert.equal(session.state.error, 'Rate limited');
  await session.generate();
  assert.equal(session.state.status, 'ready');
  assert.equal(session.state.error, '');
});

test('destroy aborts generation and suppresses subsequent updates', async () => {
  let finish, signal, changes = 0;
  const session = createStudySession((id, requestSignal) => {
    signal = requestSignal;
    return new Promise(resolve => { finish = resolve; });
  }, () => changes++);
  session.select('note-a');
  const pending = session.generate();
  session.destroy();
  const before = changes;
  finish(material());
  await pending;
  assert.equal(signal.aborted, true);
  assert.equal(changes, before);
});

test('reject incomplete and mismatched responses before rendering', () => {
  assert.equal(validateResponse(material(), 'note-a').flashcards.length, 8);
  for (const value of [null, {}, { ...material(), flashcards: [] }, { ...material(), flashcards: [null] }, { ...material(), key_concepts: [] }, material('note-b')]) {
    assert.throws(() => validateResponse(value, 'note-a'), /incomplete/);
  }
});

test('API sends only note ID and surfaces safe backend errors', async () => {
  const signal = new AbortController().signal;
  const data = await generateStudy('note-a', signal, 'http://backend', async (url, options) => {
    assert.equal(url, 'http://backend/api/study/generate');
    assert.deepEqual(JSON.parse(options.body), { note_id: 'note-a' });
    return Response.json(material());
  });
  assert.equal(data.note_id, 'note-a');
  await assert.rejects(generateStudy('note-a', signal, '', async () => Response.json({ detail: { message: 'Configure the backend key.' } }, { status: 503 })), /Configure the backend key/);
  await assert.rejects(generateStudy('note-a', signal, '', async () => new Response('<html>Oops</html>')), /unreadable/);
  await assert.rejects(generateStudy('note-a', signal, '', async () => { throw new TypeError('Failed to fetch'); }), /Cannot reach/);
});
