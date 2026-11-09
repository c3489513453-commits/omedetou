import test from "node:test";
import assert from "node:assert/strict";

import { buildPuzzleWeekState, shiftPuzzleWeek, weekForDate } from "../lib/puzzle-week.js";

test("current month opens on today's Monday-to-Sunday week", () => {
  const state = buildPuzzleWeekState({ yearMonth: "2026-10", today: "2026-10-09" });
  assert.deepEqual(state.days.map(item => item.date), ["2026-10-05","2026-10-06","2026-10-07","2026-10-08","2026-10-09","2026-10-10","2026-10-11"]);
  assert.equal(state.days[4].isToday, true);
  assert.equal(state.canMoveNext, false);
});

test("past month opens on the week containing the final day", () => {
  const state = buildPuzzleWeekState({ yearMonth: "2026-09", today: "2026-10-09" });
  assert.deepEqual(state.days.map(item => item.date), ["2026-09-28","2026-09-29","2026-09-30","2026-10-01","2026-10-02","2026-10-03","2026-10-04"]);
  assert.equal(state.days[3].disabled, true);
});

test("week shifting stays inside the viewed month", () => {
  const finalWeek = buildPuzzleWeekState({ yearMonth: "2026-09", today: "2026-10-09" });
  const previous = shiftPuzzleWeek(finalWeek, -1);
  assert.equal(previous.days[0].date, "2026-09-21");
  assert.equal(shiftPuzzleWeek(finalWeek, 1).anchorDate, finalWeek.anchorDate);
});

test("a reward date resolves its containing week", () => {
  const state = weekForDate("2026-09", "2026-09-06", "2026-10-09");
  assert.equal(state.days[6].date, "2026-09-06");
  assert.equal(state.days[6].disabled, false);
});
