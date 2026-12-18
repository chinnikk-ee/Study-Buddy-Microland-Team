import { useState } from "react";
import { askMistake, askQuery } from "./api";

const MAX_QUERY = 300; // the server enforces this, here it is only for the counter
const STATUS = { correct: "Correct", wrong: "Wrong", skipped: "Not answered" };

export default function QuestionCard({
  attemptId, question: q, number, noteAvailable, testBadReply, onUpdate,
}) {
  const [panel, setPanel] = useState(null); // null, "explanation" or "mistake"
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [query, setQuery] = useState("");

  async function callAi(request, onSuccess) {
    setLoading(true); // also disables the buttons, so a double click can't ask twice
    setError("");
    try {
      onSuccess(await request());
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  function loadMistake() {
    callAi(
      () => askMistake(attemptId, q.id, testBadReply),
      (reply) => onUpdate(q.id, { mistake: reply }),
    );
  }

  function submitQuery(event) {
    event.preventDefault();
    callAi(
      () => askQuery(attemptId, q.id, query, testBadReply),
      (reply) => {
        const others = q.queries.filter((item) => item.query !== reply.query);
        onUpdate(q.id, { queries: [...others, reply] });
        setQuery("");
      },
    );
  }

  function togglePanel(name) {
    setError("");
    if (panel === name) {
      setPanel(null);
      return;
    }
    setPanel(name);
    // Only a wrong answer with no saved reply needs the AI.
    const needsAi = q.status === "wrong" && noteAvailable && (!q.mistake || testBadReply);
    if (name === "mistake" && needsAi) loadMistake();
  }

  return (
    <article className="rs-question" aria-labelledby={`q-${q.id}`}>
      <span className="rs-number">{number}</span>

      <div className="rs-body">
        <h2 id={`q-${q.id}`} className="rs-text">{q.question}</h2>

        <ul className="rs-options">
          {q.options.map((option) => {
            const isAnswer = option === q.answer;
            const isPicked = option === q.selected;
            const look = isAnswer ? "rs-correct" : isPicked ? "rs-wrong" : "";
            return (
              <li key={option} className={look}>
                <span className="rs-option-mark" aria-hidden="true">
                  {isAnswer ? "✓" : isPicked ? "✗" : ""}
                </span>
                {option}
              </li>
            );
          })}
        </ul>

        <p className="rs-answers">
          <span>Correct answer: <strong className="rs-correct">{q.answer}</strong></span>
          <span>
            Your answer:{" "}
            <strong className={`rs-${q.status}`}>{q.selected ?? "Not answered"}</strong>
          </span>
        </p>

        <div className="rs-actions">
          <button
            type="button"
            className="rs-button"
            aria-expanded={panel === "explanation"}
            disabled={loading}
            onClick={() => togglePanel("explanation")}
          >
            Explanation
          </button>
          <button
            type="button"
            className="rs-button"
            aria-expanded={panel === "mistake"}
            disabled={loading}
            onClick={() => togglePanel("mistake")}
          >
            Check your mistake
          </button>
        </div>

        {panel === "explanation" && (
          <div className="rs-panel">
            <h3>Why “{q.answer}” is correct</h3>
            <p>{q.explanation || "This question was saved without an explanation."}</p>

            {q.queries.map((item) => (
              <div key={item.query} className="rs-reply">
                <p className="rs-asked">{item.query}</p>
                <p>{item.answer}</p>
                <NoteQuote text={item.note_quote} />
                <Source fromCache={item.from_cache} />
              </div>
            ))}

            <form className="rs-ask" onSubmit={submitQuery}>
              <label htmlFor={`ask-${q.id}`}>Ask about this question</label>
              <textarea
                id={`ask-${q.id}`}
                rows={2}
                value={query}
                disabled={!noteAvailable || loading}
                placeholder={`For example: why is “${q.options.find((o) => o !== q.answer)}” not the answer?`}
                onChange={(event) => setQuery(event.target.value)}
              />
              <div className="rs-ask-row">
                <button className="rs-button rs-primary" disabled={!noteAvailable || loading}>
                  {loading ? "Asking…" : "Ask"}
                </button>
                <span className={query.length > MAX_QUERY ? "rs-wrong" : ""}>
                  {query.length} / {MAX_QUERY}
                </span>
              </div>
            </form>
            {error && <p className="rs-error" role="alert">{error}</p>}
          </div>
        )}

        {panel === "mistake" && (
          <div className="rs-panel" aria-live="polite">
            <Mistake q={q} loading={loading} error={error} noteAvailable={noteAvailable} onRetry={loadMistake} />
          </div>
        )}
      </div>

      <span className={`rs-score rs-${q.status}`}>
        <strong>{q.marks} / 1</strong>
        {STATUS[q.status]}
      </span>
    </article>
  );
}

function Mistake({ q, loading, error, noteAvailable, onRetry }) {
  if (q.status === "correct") return <p>Your answer is correct.</p>;
  if (q.status === "skipped") {
    return <p>You didn't answer this question, so there is no mistake to compare. Open Explanation to see why “{q.answer}” is correct.</p>;
  }
  if (loading) return <p>Comparing your answer with the notes…</p>;
  if (error) {
    return (
      <>
        <p className="rs-error" role="alert">{error}</p>
        <button type="button" className="rs-button" onClick={onRetry}>Try again</button>
      </>
    );
  }
  if (!q.mistake) {
    return <p>{noteAvailable ? "No comparison yet." : "The note was deleted, so the AI can't compare these answers."}</p>;
  }
  return (
    <>
      <div className="rs-compare">
        <div>
          <h3>Why “{q.selected}” is wrong</h3>
          <p>{q.mistake.why_wrong}</p>
        </div>
        <div>
          <h3>Why “{q.answer}” is correct</h3>
          <p>{q.mistake.why_correct}</p>
        </div>
      </div>
      <NoteQuote text={q.mistake.note_quote} />
      <Source fromCache={q.mistake.from_cache} />
    </>
  );
}

function NoteQuote({ text }) {
  if (!text) return null;
  return (
    <figure className="rs-quote">
      <figcaption>From your notes</figcaption>
      <blockquote>{text}</blockquote>
    </figure>
  );
}

function Source({ fromCache }) {
  return <p className="rs-source">{fromCache ? "Saved AI reply" : "New AI reply"}</p>;
}
