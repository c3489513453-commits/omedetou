const DAY_MS = 86_400_000;

function parseDate(value) {
  const [year, month, day] = value.split("-").map(Number);
  return new Date(Date.UTC(year, month - 1, day, 12));
}

function iso(date) {
  return date.toISOString().slice(0, 10);
}

function addDays(value, amount) {
  return iso(new Date(parseDate(value).getTime() + amount * DAY_MS));
}

function mondayFor(value) {
  const date = parseDate(value);
  const offset = (date.getUTCDay() + 6) % 7;
  return addDays(value, -offset);
}

function monthLastDate(yearMonth) {
  const [year, month] = yearMonth.split("-").map(Number);
  return iso(new Date(Date.UTC(year, month, 0, 12)));
}

export function weekForDate(yearMonth, date, today) {
  const anchorDate = mondayFor(date);
  const todayWeek = mondayFor(today);
  const currentMonth = today.slice(0, 7) === yearMonth;
  const firstMonthWeek = mondayFor(`${yearMonth}-01`);
  const lastMonthWeek = mondayFor(monthLastDate(yearMonth));
  const lastAllowedWeek = currentMonth && todayWeek < lastMonthWeek ? todayWeek : lastMonthWeek;
  const days = Array.from({ length: 7 }, (_, index) => {
    const itemDate = addDays(anchorDate, index);
    const inMonth = itemDate.slice(0, 7) === yearMonth;
    return Object.freeze({ date: itemDate, day: Number(itemDate.slice(8)), inMonth, isToday: itemDate === today, disabled: !inMonth });
  });
  return Object.freeze({ yearMonth, today, anchorDate, days: Object.freeze(days), canMovePrevious: anchorDate > firstMonthWeek, canMoveNext: anchorDate < lastAllowedWeek });
}

export function buildPuzzleWeekState({ yearMonth, today, anchorDate } = {}) {
  const target = anchorDate ?? (today.slice(0, 7) === yearMonth ? today : monthLastDate(yearMonth));
  return weekForDate(yearMonth, target, today);
}

export function shiftPuzzleWeek(state, direction) {
  if ((direction < 0 && !state.canMovePrevious) || (direction > 0 && !state.canMoveNext)) return state;
  return weekForDate(state.yearMonth, addDays(state.anchorDate, direction < 0 ? -7 : 7), state.today);
}

export function resolveAdjacentPuzzleMonth(months, currentMonth, direction) {
  const ordered = [...(months ?? [])].map(item => item.year_month).filter(Boolean).sort();
  const index = ordered.indexOf(currentMonth);
  if (index < 0) return null;
  return ordered[index + (direction < 0 ? -1 : 1)] ?? null;
}
