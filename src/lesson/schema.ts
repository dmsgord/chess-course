import { Chess } from "chess.js";

export type Uci = string; // "d5c7", превращение "e7e8q"

export interface Illustration {
  fen: string;
  arrows: ([string, string] | [string, string, string])[]; // третий элемент — цвет: green | red | blue
  caption: string;
}

/** Вопрос «почему это работает?» после верного хода (self-explanation), не в зачёт. */
export interface WhyQuestion {
  options: string[];
  correct: number;
}

/** «Попробуй сам» до объяснения (productive failure), не в зачёт. */
export interface TryFirst {
  fen: string;
  accepted: Uci[];
  prompt: string;
  reveal: string;
  /** Ход из партии ученика — синяя стрелка до ответа. */
  shownMove?: Uci;
  /** Разметка после ответа: стрелки и кружки (откуда = куда). */
  revealArrows?: Illustration["arrows"];
}

export interface PracticeItem {
  id: string;
  /** Ход, который ученик сыграл в партии (синяя стрелка) — задача «проверь его и найди лучше». */
  shownMove?: Uci;
  why?: WhyQuestion;
  fen: string;
  theme: string;
  purpose: string; // что именно тренирует эта позиция
  source: "lichess" | "own" | "classic";
  sourceRef: string;
  line: Uci[]; // ходы игрока и ответы соперника по очереди, первым ходит игрок
  accepted: Uci[][]; // для каждого хода игрока — все принятые ходы
  hint: string;
  explanation: string;
  prompt?: string; // своя постановка задачи вместо «ход белых»
  /** Разметка к объяснению после решения: стрелки (зелёная — кто бьёт, синяя — защитник) и кружки (откуда = куда, красный — цель без защиты). */
  explainArrows?: Illustration["arrows"];
}

export interface Drill {
  fen: string;
  goal: "mate" | "win" | "draw" | "keep" | "gain" | "convert"; // gain — поймать подарок: оценка +2.5 от старта, не потеряв 1.5 // keep — продержаться maxMoves, не потеряв больше 1.5 пешки от стартовой оценки
  maxMoves: number;
  engineSkill: number;
  brief: string;
}

export interface Lesson {
  id: string;
  number: number;
  block: string;
  kind?: "lesson" | "test";
  title: string;
  why: string;
  /** Чему научишься: результат урока одной фразой (Ганье: сообщить цель). */
  goal?: string;
  /** Опора на прежнее (Ганье-3, Меррилл-активация): что ученик уже знает и как это связано с уроком. */
  recall?: string;
  /** Второе объяснение другими словами: образ, сравнение, другой угол. */
  altIdea?: string;
  tryFirst?: TryFirst;
  idea: string;
  rule?: string;
  illustrations: Illustration[];
  practice: PracticeItem[];
  drills: Drill[];
}

export interface Style {
  cliches: string[];
}

function fenError(fen: string): string | null {
  try {
    new Chess(fen);
    return null;
  } catch (e) {
    return (e as Error).message;
  }
}

export function uciToMove(uci: Uci) {
  return { from: uci.slice(0, 2), to: uci.slice(2, 4), promotion: uci[4] };
}

/** Проверяет урок и бросает Error со списком всех нарушений. */
export function validateLesson(raw: unknown, style: Style): Lesson {
  const l = raw as Lesson;
  const errs: string[] = [];
  const texts: [string, string][] = [];
  if (!l || typeof l !== "object") throw new Error("урок: не объект");
  for (const k of ["id", "title", "why", "block"] as const) if (!l[k]) errs.push(`нет поля ${k}`);
  texts.push(["why", l.why ?? ""], ["idea", l.idea ?? ""], ["rule", l.rule ?? ""]);
  if (l.kind !== "test" && !l.idea) errs.push("нет идеи урока");

  for (const il of l.illustrations ?? []) {
    const fe = fenError(il.fen);
    if (fe) errs.push(`иллюстрация: плохой FEN ${il.fen}: ${fe}`);
  }

  const purposes = new Set<string>();
  for (const it of l.practice ?? []) {
    const tag = `позиция ${it.id}`;
    if (!it.purpose?.trim()) errs.push(`${tag}: нет purpose`);
    else if (purposes.has(it.purpose.trim().toLowerCase())) errs.push(`${tag}: purpose повторяет другую позицию`);
    else purposes.add(it.purpose.trim().toLowerCase());
    texts.push([`${tag} hint`, it.hint ?? ""], [`${tag} explanation`, it.explanation ?? ""]);
    const fe = fenError(it.fen);
    if (fe) {
      errs.push(`${tag}: плохой FEN: ${fe}`);
      continue;
    }
    if (!it.line?.length) errs.push(`${tag}: пустое решение`);
    if (it.accepted?.length !== Math.ceil((it.line?.length ?? 0) / 2))
      errs.push(`${tag}: accepted должен быть на каждый ход игрока`);
    const g = new Chess(it.fen);
    for (const [i, mv] of (it.line ?? []).entries()) {
      if (i % 2 === 0) {
        for (const alt of it.accepted?.[i / 2] ?? []) {
          const t = new Chess(g.fen());
          try {
            t.move(uciToMove(alt));
          } catch {
            errs.push(`${tag}: принятый ход ${alt} нелегален`);
          }
        }
      }
      try {
        g.move(uciToMove(mv));
      } catch {
        errs.push(`${tag}: ход ${mv} нелегален`);
        break;
      }
    }
  }

  for (const d of l.drills ?? []) {
    const fe = fenError(d.fen);
    if (fe) errs.push(`закрепление: плохой FEN: ${fe}`);
    if (!(d.engineSkill >= 0 && d.engineSkill <= 20)) errs.push("закрепление: engineSkill вне 0–20");
  }

  for (const [where, t] of texts) {
    const low = t.toLowerCase();
    for (const c of style.cliches) if (low.includes(c.toLowerCase())) errs.push(`${where}: клише «${c}»`);
  }
  if (errs.length) throw new Error(`Урок ${l.id}:\n- ` + errs.join("\n- "));
  return l;
}
