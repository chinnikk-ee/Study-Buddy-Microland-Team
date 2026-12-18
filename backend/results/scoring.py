"""Marks for StudyBuddy. There is no database and no AI in this file.

Rules: 1 mark per question, no negative marking, a skipped question gets 0.
Progress can import topic_scores() too, so both screens agree.
"""


def grade(questions, answers):
    """Compare the student's answers with the correct ones.

    The loop runs over the questions, not the answers, so a skipped
    question still counts in the total.
    """
    picked = {str(a["question_id"]): a.get("selected") for a in answers}
    topic_names = {}  # so "TCP vs UDP" and "tcp vs udp" become one topic
    rows = []

    for q in questions:
        selected = picked.get(str(q["id"]))
        if selected is None or selected == "":
            status = "skipped"
        elif str(selected).strip() == str(q["answer"]).strip():
            status = "correct"
        else:
            status = "wrong"

        topic = (q.get("topic") or "").strip() or "General"
        topic = topic_names.setdefault(topic.lower(), topic)

        rows.append({
            "id": str(q["id"]),
            "topic": topic,
            "question": q["question"],
            "options": q["options"],
            "answer": q["answer"],
            "explanation": q.get("explanation", ""),
            "selected": selected,
            "status": status,
            "marks": 1 if status == "correct" else 0,
        })
    return rows


def totals(rows):
    """Overall marks. Accuracy = correct / attempted, so skipped ones are left out."""
    score = sum(row["marks"] for row in rows)
    attempted = sum(row["status"] != "skipped" for row in rows)
    return {
        "score": score,
        "total": len(rows),
        "attempted": attempted,
        "accuracy": round(100 * score / attempted, 1) if attempted else 0,
    }


def topic_scores(rows):
    """Marks per topic, from the same rows as totals(), so they always add up."""
    topics = {}
    for row in rows:
        topic = topics.setdefault(
            row["topic"], {"topic": row["topic"], "score": 0, "total": 0}
        )
        topic["score"] += row["marks"]
        topic["total"] += 1
    return list(topics.values())
