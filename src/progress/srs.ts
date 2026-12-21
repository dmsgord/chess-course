export const INTERVALS_DAYS = [1, 3, 7, 21];

export interface ReviewCard {
  itemId: string;
  lessonId: string;
  step: number;
  due: string; // YYYY-MM-DD, локальная дата
  updatedAt: string;
}

export function localDate(d = new Date()): string {
  const p = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`;
}

export function addDays(date: string, days: number): string {
  const [y, m, d] = date.split("-").map(Number);
  return localDate(new Date(y, m - 1, d + days));
}

/** Ошибка → шаг 0, завтра. Верно → следующий интервал. Верно после последнего — карточка выучена (null). */
export function scheduleAfterAnswer(
  card: ReviewCard | null,
  itemId: string,
  lessonId: string,
  correct: boolean,
  today: string,
): ReviewCard | null {
  const now = new Date().toISOString();
  if (!correct) return { itemId, lessonId, step: 0, due: addDays(today, INTERVALS_DAYS[0]), updatedAt: now };
  if (!card) return null; // верно с первой попытки в уроке — в повторение не идёт
  const next = card.step + 1;
  if (next >= INTERVALS_DAYS.length) return null;
  return { ...card, step: next, due: addDays(today, INTERVALS_DAYS[next]), updatedAt: now };
}

export function dueCards(cards: ReviewCard[], today: string): ReviewCard[] {
  return cards.filter((c) => c.due <= today);
}

/** Каждый 6-й учебный день — день повторения. studyDaysCompleted — сколько учебных дней уже было. */
export function isReviewDay(studyDaysCompleted: number): boolean {
  return (studyDaysCompleted + 1) % 6 === 0;
}

export function canOpenNewLesson(queueSize: number): boolean {
  return queueSize <= 20;
}

export function lessonPassed(firstTryCorrect: number, total: number, drillsDone: boolean): boolean {
  return total > 0 && firstTryCorrect / total >= 0.8 && drillsDone;
}
