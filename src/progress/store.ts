import { get, set } from "idb-keyval";
import type { ReviewCard } from "./srs";
import type { SessionSnapshot } from "../lesson/session";

export interface LessonRecord {
  status: "new" | "passed" | "repeat";
  bestScore: string; // "7 из 10"
  updatedAt: string;
}

export interface Progress {
  version: 1;
  lessons: Record<string, LessonRecord>;
  cards: ReviewCard[];
  studyDays: string[];
  session?: SessionSnapshot;
  skills: Record<string, { tried: number; firstTry: number }>;
  reports?: { itemId: string; text: string; date: string }[]; // «здесь ошибка» от ученика
}

const KEY = "progress-v1";

export function emptyProgress(): Progress {
  return { version: 1, lessons: {}, cards: [], studyDays: [], skills: {} };
}

export async function loadProgress(): Promise<Progress> {
  return ((await get(KEY)) as Progress | undefined) ?? emptyProgress();
}

let afterSave: ((p: Progress) => void) | null = null;
/** Вызывается после каждого сохранения (main.ts вешает сюда синхронизацию). */
export function onProgressSaved(f: ((p: Progress) => void) | null) {
  afterSave = f;
}

export async function saveProgress(p: Progress, opts: { silent?: boolean } = {}): Promise<void> {
  await set(KEY, p);
  if (!opts.silent) afterSave?.(p);
}

export function exportProgress(p: Progress): string {
  return JSON.stringify(p, null, 1);
}

export function importProgress(json: string): Progress {
  const p = JSON.parse(json) as Progress;
  if (p.version !== 1) throw new Error("Файл прогресса другой версии");
  return p;
}

export function markStudyDay(p: Progress, today: string): void {
  if (!p.studyDays.includes(today)) p.studyDays.push(today);
}
