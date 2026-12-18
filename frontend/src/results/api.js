// All server calls for the Results screen. Every failure becomes an Error
// whose message can be shown to the student as it is.
async function request(path, body) {
  let response;
  try {
    response = await fetch(`/api/attempts/${path}`, body && {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
  } catch {
    throw new Error("Can't reach the server. Check that the backend is running.");
  }

  const data = await response.json().catch(() => null);
  if (!response.ok || data === null) {
    const message = typeof data?.detail === "string"
      ? data.detail
      : "The server had a problem. Check that the backend is running, then try again.";
    throw Object.assign(new Error(message), { status: response.status });
  }
  return data;
}

export function getResults(attemptId) {
  return request(encodeURIComponent(attemptId));
}

export function askMistake(attemptId, questionId, testBadReply) {
  return request(`${attemptId}/questions/${questionId}/mistake`, {
    test_bad_reply: testBadReply,
  });
}

export function askQuery(attemptId, questionId, query, testBadReply) {
  return request(`${attemptId}/questions/${questionId}/ask`, {
    query,
    test_bad_reply: testBadReply,
  });
}
