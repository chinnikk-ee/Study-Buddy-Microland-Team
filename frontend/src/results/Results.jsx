import { useEffect, useState } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";
import { getResults } from "./api";
import QuestionCard from "./QuestionCard";
import "./results.css";

// The address decides what is shown, so a refresh lands on the same page:
//   /results/a1             marks and topic cards
//   /results/a1?topic=all   every question
//   /results/a1?topic=DNS   the questions of one topic
//   /results                the newest attempt
export default function Results() {
  const { attemptId = "latest" } = useParams();
  const [searchParams] = useSearchParams();
  const topic = searchParams.get("topic");

  const [results, setResults] = useState(null);
  const [error, setError] = useState(null);
  const [testBadReply, setTestBadReply] = useState(false);

  useEffect(() => {
    let cancelled = false; // true if the student leaves before the reply arrives
    setResults(null);
    setError(null);
    getResults(attemptId)
      .then((data) => !cancelled && setResults(data))
      .catch((err) => !cancelled && setError(err));
    return () => { cancelled = true; };
  }, [attemptId]);

  // A QuestionCard calls this when a new AI reply arrives.
  function updateQuestion(id, changes) {
    setResults((old) => ({
      ...old,
      questions: old.questions.map((q) => (q.id === id ? { ...q, ...changes } : q)),
    }));
  }

  if (error) {
    return (
      <div className="rs-empty">
        <h1>Results</h1>
        <p role="alert">{error.message}</p>
        {error.status === 404 && <Link className="rs-button rs-primary" to="/quiz">Go to Quiz</Link>}
      </div>
    );
  }
  if (!results) return <p role="status">Loading your results…</p>;
  if (!topic) return <Overview results={results} />;

  const questions = topic === "all"
    ? results.questions
    : results.questions.filter((q) => q.topic === topic);
  const marks = questions.reduce((sum, q) => sum + q.marks, 0);

  return (
    <div className="rs">
      <Link className="rs-back" to={{ search: "" }}>Back to all topics</Link>
      <div className="rs-title">
        <h1>{topic === "all" ? "All questions" : topic}</h1>
        <span className="rs-title-marks">{marks} / {questions.length}</span>
      </div>

      {!results.note_available && (
        <p className="rs-notice">
          The note for this quiz was deleted. Your marks, explanations and saved replies are
          still here, but you can't ask the AI anything new.
        </p>
      )}

      {questions.map((q) => (
        <QuestionCard
          key={q.id}
          attemptId={results.id}
          question={q}
          number={results.questions.indexOf(q) + 1}
          noteAvailable={results.note_available}
          testBadReply={testBadReply}
          onUpdate={updateQuestion}
        />
      ))}
      {questions.length === 0 && <p>This attempt has no questions on this topic.</p>}

      {/* Only appears with "npm run dev". Shows the panel how broken AI output is handled. */}
      {import.meta.env.DEV && (
        <label className="rs-test">
          <input
            type="checkbox"
            checked={testBadReply}
            onChange={(event) => setTestBadReply(event.target.checked)}
          />
          Test mode: pretend the AI sends a broken reply
        </label>
      )}
    </div>
  );
}

function Overview({ results }) {
  const { score, total, attempted, accuracy, topics, questions } = results;
  const skipped = total - attempted;
  const taken = new Date(results.created_at).toLocaleString("en-IN", {
    dateStyle: "medium",
    timeStyle: "short",
  });

  return (
    <div className="rs">
      <h1>Results</h1>
      <p className="rs-sub">{results.note_title}, taken {taken}</p>

      <dl className="rs-total">
        <div>
          <dt>Total marks</dt>
          <dd>{score} / {total}</dd>
          <MarkStrip questions={questions} />
        </div>
        <div>
          <dt>Accuracy</dt>
          <dd>{accuracy}%</dd>
          <span>
            {score} right out of {attempted} answered{skipped > 0 && `, ${skipped} skipped`}
          </span>
        </div>
      </dl>

      <h2 className="rs-heading">Marks by topic</h2>
      <div className="rs-topics">
        <TopicCard name="All questions" search="all" score={score} total={total} questions={questions} />
        {topics.map((t) => (
          <TopicCard
            key={t.topic}
            name={t.topic}
            search={t.topic}
            score={t.score}
            total={t.total}
            questions={questions.filter((q) => q.topic === t.topic)}
          />
        ))}
      </div>

      <p className="rs-sum">
        Topic marks add up to your total: {topics.map((t) => t.score).join(" + ")} ={" "}
        {topics.reduce((sum, t) => sum + t.score, 0)} out of{" "}
        {topics.reduce((sum, t) => sum + t.total, 0)}
      </p>
    </div>
  );
}

function TopicCard({ name, search, score, total, questions }) {
  return (
    <Link className="rs-topic" to={{ search: `?topic=${encodeURIComponent(search)}` }}>
      <span className="rs-topic-name">{name}</span>
      <span className="rs-topic-marks">{score} / {total}</span>
      <MarkStrip questions={questions} />
      <span className="rs-topic-view">View questions</span>
    </Link>
  );
}

// One tick, cross or dash per question, in quiz order
const MARKS = { correct: "✓", wrong: "✗", skipped: "–" };

function MarkStrip({ questions }) {
  return (
    <span className="rs-strip" aria-hidden="true">
      {questions.map((q) => (
        <span key={q.id} className={`rs-mark rs-${q.status}`}>{MARKS[q.status]}</span>
      ))}
    </span>
  );
}
