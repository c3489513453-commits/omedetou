import { httpError } from "./http-error.js";

const API_BASE = globalThis.OMEDETOU_API_BASE ?? "";

async function getJson(path, fetchImpl = globalThis.fetch) {
  const response = await fetchImpl(`${API_BASE}${path}`, { headers: { Accept: "application/json" } });
  if (!response.ok) throw await httpError(response, `拼图加载失败（${response.status}）`);
  return response.json();
}

export async function loadPuzzleRewards({ month = "current", fetchImpl = globalThis.fetch } = {}) {
  const [puzzle, months] = await Promise.all([
    getJson(`/api/learning/puzzles/${month}`, fetchImpl),
    getJson("/api/learning/puzzles/months", fetchImpl)
  ]);
  return normalizePuzzleRewards({ ...puzzle, months: months.items ?? [] });
}

export function normalizePuzzleRewards(payload = {}) {
  const yearMonth = payload.year_month ?? "";
  const calendar = (payload.calendar ?? []).map(item => Object.freeze({ ...item, date: item.date ?? `${yearMonth}-${String(item.day).padStart(2, "0")}`, meaning_completed: Number(item.meaning_completed ?? 0), connection_completed: Number(item.connection_completed ?? 0), piece_id: item.piece_id ?? null }));
  const pieces = (payload.pieces ?? []).map(item => Object.freeze({ ...item, acquired_date: item.acquired_date ?? null }));
  return Object.freeze({ ...payload, calendar: Object.freeze(calendar), pieces: Object.freeze(pieces), months: Object.freeze(payload.months ?? []) });
}
