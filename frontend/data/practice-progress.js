import { httpError } from "./http-error.js";

const JSON_HEADERS = { Accept: "application/json", "Content-Type": "application/json" };

async function request(path, options = {}, fetchImpl = globalThis.fetch) {
  const response = await fetchImpl(path, { ...options, headers: { ...JSON_HEADERS, ...(options.headers ?? {}) } });
  if (!response.ok) throw await httpError(response, `练习进度保存失败（${response.status}）`);
  return response.json();
}

export function createPracticeProgressClient(fetchImpl = globalThis.fetch, readCookie = () => globalThis.document?.cookie ?? "") {
  const post = (path, payload) => {
    const csrf = readCookie().split(";").map(value => value.trim()).find(value => value.startsWith("omedetou_csrf="))?.slice("omedetou_csrf=".length);
    return request(path, { method: "POST", body: JSON.stringify(payload), headers: csrf ? { "X-CSRF-Token": decodeURIComponent(csrf) } : {} }, fetchImpl);
  };
  return Object.freeze({
    startComprehensive(bookTitle, restart = false, { newBatch } = {}) { return post('/api/learning/comprehensive/start', { book_title: bookTitle, restart, ...(newBatch === undefined ? {} : { new_batch: newBatch }) }); },
    answerComprehensive(payload) { return post('/api/learning/comprehensive/answer', { ...payload, group_meanings: true }); },
    start(practiceType, level, questionIds, learningScope = null) { return post("/api/learning/practice/sessions", { practice_type: practiceType, level, question_ids: questionIds, ...(learningScope ? { book_title: learningScope.bookTitle, levels: learningScope.levels } : {}) }); },
    completeQuestion(sessionId, questionId, isCorrect) { return post(`/api/learning/practice/sessions/${sessionId}/questions/${encodeURIComponent(questionId)}/complete`, { is_correct: isCorrect }); },
    recordWrong(sessionId, questionId) { return post(`/api/learning/practice/sessions/${sessionId}/questions/${encodeURIComponent(questionId)}/wrong`, {}); },
    completeSession(sessionId) { return post(`/api/learning/practice/sessions/${sessionId}/complete`, {}); }
  });
}
