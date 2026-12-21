import type { Lesson } from "./schema";
import type { MoveResult } from "./check";
import { lessonPassed } from "../progress/srs";

export type Stage = "intro" | "practice" | "drill" | "summary";

export interface SessionSnapshot {
  lessonId: string;
  stage: Stage;
  itemIndex: number;
  playerMoveIndex: number;
  wrongOnItem: number;
  firstTry: Record<string, boolean>;
  drillIndex: number;
  drillsDone: boolean[];
}

export type Feedback = "next" | "continueLine" | "hint" | "showMove";

export function startSession(l: Lesson): SessionSnapshot {
  return {
    lessonId: l.id,
    stage: l.kind === "test" ? "practice" : "intro",
    itemIndex: 0,
    playerMoveIndex: 0,
    wrongOnItem: 0,
    firstTry: {},
    drillIndex: 0,
    drillsDone: l.drills.map(() => false),
  };
}

/** Применяет результат хода. Возвращает новое состояние и что показать. */
export function answer(s0: SessionSnapshot, l: Lesson, result: MoveResult): { s: SessionSnapshot; feedback: Feedback } {
  const s = structuredClone(s0);
  const item = l.practice[s.itemIndex];
  if (result === "wrong") {
    s.wrongOnItem += 1;
    s.firstTry[item.id] = false;
    return { s, feedback: s.wrongOnItem >= 2 ? "showMove" : "hint" };
  }
  if (!(item.id in s.firstTry) && s.playerMoveIndex === Math.ceil(item.line.length / 2) - 1) {
    s.firstTry[item.id] = true;
  }
  const playerMoves = Math.ceil(item.line.length / 2);
  if (s.playerMoveIndex + 1 < playerMoves) {
    s.playerMoveIndex += 1;
    s.wrongOnItem = 0;
    return { s, feedback: "continueLine" };
  }
  return { s: nextItem(s, l), feedback: "next" };
}

/** После «Показать ход» позиция засчитана как неверная, идём дальше. */
export function skipItem(s0: SessionSnapshot, l: Lesson): SessionSnapshot {
  const s = structuredClone(s0);
  s.firstTry[l.practice[s.itemIndex].id] = false;
  return nextItem(s, l);
}

function nextItem(s: SessionSnapshot, l: Lesson): SessionSnapshot {
  s.itemIndex += 1;
  s.playerMoveIndex = 0;
  s.wrongOnItem = 0;
  if (s.itemIndex >= l.practice.length) s.stage = l.drills.length ? "drill" : "summary";
  return s;
}

export function finishDrill(s0: SessionSnapshot, l: Lesson, success: boolean): SessionSnapshot {
  const s = structuredClone(s0);
  s.drillsDone[s.drillIndex] = success || s.drillsDone[s.drillIndex];
  if (success) {
    s.drillIndex += 1;
    if (s.drillIndex >= l.drills.length) s.stage = "summary";
  }
  return s;
}

/** Пропуск закрепления: идём дальше, закрепление не засчитано. */
export function skipDrill(s0: SessionSnapshot, l: Lesson): SessionSnapshot {
  const s = structuredClone(s0);
  s.drillIndex += 1;
  if (s.drillIndex >= l.drills.length) s.stage = "summary";
  return s;
}

export function summary(s: SessionSnapshot, l: Lesson) {
  const total = l.practice.length;
  const firstTryCorrect = l.practice.filter((it) => s.firstTry[it.id] === true).length;
  const toReview = l.practice.filter((it) => s.firstTry[it.id] === false).map((it) => it.id);
  const drillsDone = s.drillsDone.every(Boolean);
  return {
    firstTryCorrect,
    total,
    toReview,
    drillsDone,
    passed: l.kind === "test" ? true : lessonPassed(firstTryCorrect, total, drillsDone),
  };
}
