import type { Progress, LessonRecord } from "./store";
import type { ReviewCard } from "./srs";

/**
 * Синхронизация прогресса между телефоном и компьютером через закрытый gist на GitHub ученика.
 * Токен (только право `gist`) и id gist-а хранятся в localStorage этого устройства.
 * Слияние: пройденные уроки и учебные дни объединяются, у карточки повторения побеждает
 * более позднее изменение. Незаконченная сессия урока остаётся локальной.
 */

const TOKEN_KEY = "sync-token";
const GIST_KEY = "sync-gist-id";
const FILE = "chess-progress.json";
const DESCRIPTION = "chess-course-progress (не удалять: прогресс шахматного курса)";
const API = "https://api.github.com/gists";

const RANK: Record<LessonRecord["status"], number> = { new: 0, repeat: 1, passed: 2 };

function mergeLesson(a: LessonRecord | undefined, b: LessonRecord | undefined): LessonRecord {
  if (!a) return b!;
  if (!b) return a;
  if (RANK[a.status] !== RANK[b.status]) return RANK[a.status] > RANK[b.status] ? a : b;
  return a.updatedAt >= b.updatedAt ? a : b;
}

/** Чистое слияние двух копий прогресса. Порядок аргументов не влияет на результат, кроме `session` (берётся из local). */
export function mergeProgress(local: Progress, remote: Progress): Progress {
  const lessons: Progress["lessons"] = {};
  for (const id of new Set([...Object.keys(local.lessons), ...Object.keys(remote.lessons)]))
    lessons[id] = mergeLesson(local.lessons[id], remote.lessons[id]);

  const cards = new Map<string, ReviewCard>();
  for (const c of [...local.cards, ...remote.cards]) {
    const old = cards.get(c.itemId);
    if (!old || c.updatedAt > old.updatedAt) cards.set(c.itemId, c);
  }

  // Счётчики навыков нельзя сложить (была бы двойная запись) — берём копию, где попыток больше.
  const skills: Progress["skills"] = {};
  for (const k of new Set([...Object.keys(local.skills), ...Object.keys(remote.skills)])) {
    const a = local.skills[k], b = remote.skills[k];
    skills[k] = !a ? b : !b ? a : a.tried >= b.tried ? a : b;
  }

  const reports = new Map<string, NonNullable<Progress["reports"]>[number]>();
  for (const r of [...(local.reports ?? []), ...(remote.reports ?? [])]) reports.set(`${r.itemId}|${r.date}`, r);

  const merged: Progress = {
    version: 1,
    lessons,
    cards: [...cards.values()].sort((x, y) => x.itemId.localeCompare(y.itemId)),
    studyDays: [...new Set([...local.studyDays, ...remote.studyDays])].sort(),
    skills,
  };
  if (reports.size) merged.reports = [...reports.values()].sort((x, y) => x.date.localeCompare(y.date));
  if (local.session) merged.session = local.session;
  return merged;
}

export const syncToken = () => localStorage.getItem(TOKEN_KEY);
export function setSyncToken(t: string | null) {
  if (t) localStorage.setItem(TOKEN_KEY, t.trim());
  else {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(GIST_KEY);
  }
}

async function gh(path: string, token: string, init: RequestInit = {}) {
  let r: Response;
  try {
    r = await fetch(API + path, {
      ...init,
      headers: { Authorization: `Bearer ${token}`, Accept: "application/vnd.github+json", ...(init.headers ?? {}) },
    });
  } catch {
    // Сеть не пустила запрос до api.github.com: нет интернета, VPN, блокировщик рекламы.
    throw new Error("Нет связи с GitHub (api.github.com). Проверь интернет; если включён VPN или блокировщик рекламы — попробуй без него или с ним.");
  }
  if (r.status === 401) throw new Error("Токен не подходит: проверь, что он действует и у него есть право gist.");
  if (!r.ok) throw new Error(`GitHub ответил ${r.status}`);
  return r.json();
}

const shareable = (p: Progress) => {
  const { session: _s, ...rest } = p;
  return JSON.stringify(rest);
};

/** Найти gist курса (или создать), слить с локальным прогрессом, записать результат обратно. */
export async function syncNow(local: Progress): Promise<Progress> {
  const token = syncToken();
  if (!token) return local;
  let id = localStorage.getItem(GIST_KEY);
  if (!id) {
    const list: { id: string; description: string }[] = await gh("?per_page=100", token);
    id = list.find((g) => g.description === DESCRIPTION)?.id ?? null;
  }
  let merged = local;
  if (id) {
    const g = await gh(`/${id}`, token);
    const content: string | undefined = g.files?.[FILE]?.content;
    if (content) merged = mergeProgress(local, JSON.parse(content) as Progress);
    await gh(`/${id}`, token, { method: "PATCH", body: JSON.stringify({ files: { [FILE]: { content: shareable(merged) } } }) });
  } else {
    const g = await gh("", token, {
      method: "POST",
      body: JSON.stringify({ description: DESCRIPTION, public: false, files: { [FILE]: { content: shareable(merged) } } }),
    });
    id = g.id as string;
  }
  localStorage.setItem(GIST_KEY, id!);
  localStorage.setItem("sync-last", new Date().toISOString());
  return merged;
}

export const lastSync = () => localStorage.getItem("sync-last");
