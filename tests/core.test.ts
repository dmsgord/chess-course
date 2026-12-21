import { describe, expect, it } from "vitest";
import style from "../content/style.json";
import { validateLesson, type Lesson } from "../src/lesson/schema";
import { checkMove } from "../src/lesson/check";
import { answer, skipItem, startSession, summary } from "../src/lesson/session";
import { addDays, canOpenNewLesson, dueCards, isReviewDay, lessonPassed, scheduleAfterAnswer } from "../src/progress/srs";
import { exportProgress, importProgress, emptyProgress } from "../src/progress/store";

const FORK = "r3k3/pp3ppp/8/3N4/8/8/PPP2PPP/4K3 w - - 0 1";
const item = (id: string, purpose: string, extra: object = {}) => ({
  id, fen: FORK, theme: "fork", purpose, source: "classic" as const, sourceRef: "",
  line: ["d5c7"], accepted: [["d5c7"]], hint: "Конь.", explanation: "Вилка.", ...extra,
});
const lesson = (n = 10): Lesson => ({
  id: "T", number: 1, block: "B", title: "Т", why: "Зачем", idea: "Идея",
  illustrations: [], drills: [],
  practice: Array.from({ length: n }, (_, i) => item(`T:${i}`, `цель ${i}`)),
});

describe("validateLesson", () => {
  it("принимает нормальный урок", () => expect(() => validateLesson(lesson(), style)).not.toThrow());
  it("ловит все нарушения сразу", () => {
    const l = lesson(2);
    l.practice[0].purpose = "";
    l.practice[1].line = ["d5d8"];
    l.idea = "На самом деле всё просто";
    const msg = (() => { try { validateLesson(l, style); return ""; } catch (e) { return (e as Error).message; } })();
    expect(msg).toContain("нет purpose");
    expect(msg).toContain("нелегален");
    expect(msg).toContain("клише");
  });
  it("ловит повтор purpose", () => {
    const l = lesson(2);
    l.practice[1].purpose = "цель 0";
    expect(() => validateLesson(l, style)).toThrow(/повторяет/);
  });
});

describe("checkMove", () => {
  it("лучший, принятый, неверный", () => {
    const it2 = item("x", "p", { accepted: [["d5c7", "d5f6"]] });
    expect(checkMove(it2, 0, "d5c7")).toBe("best");
    expect(checkMove(it2, 0, "d5f6")).toBe("accepted");
    expect(checkMove(it2, 0, "d5b6")).toBe("wrong");
  });
  it("превращение в коня не равно ферзю", () => {
    const p = item("p", "p", { line: ["e7e8n"], accepted: [["e7e8n"]] });
    expect(checkMove(p, 0, "e7e8n")).toBe("best");
    expect(checkMove(p, 0, "e7e8q")).toBe("wrong");
  });
});

describe("session", () => {
  it("подсказка, потом показ хода; позиция уходит в повторение", () => {
    const l = lesson(2);
    let s = startSession(l);
    s.stage = "practice";
    let r = answer(s, l, "wrong");
    expect(r.feedback).toBe("hint");
    r = answer(r.s, l, "wrong");
    expect(r.feedback).toBe("showMove");
    s = skipItem(r.s, l);
    expect(s.itemIndex).toBe(1);
    expect(summary(s, l).toReview).toEqual(["T:0"]);
  });
  it("8 из 10 — пройден", () => {
    const l = lesson(10);
    let s = startSession(l);
    for (let i = 0; i < 10; i++) {
      if (i < 2) s = skipItem(answer(answer(s, l, "wrong").s, l, "wrong").s, l);
      else s = answer(s, l, "best").s;
    }
    const sm = summary(s, l);
    expect(sm.firstTryCorrect).toBe(8);
    expect(sm.passed).toBe(true);
  });
  it("снимок продолжает с той же позиции", () => {
    const l = lesson(5);
    let s = startSession(l);
    for (let i = 0; i < 3; i++) s = answer(s, l, "best").s;
    const restored = JSON.parse(JSON.stringify(s));
    expect(restored.itemIndex).toBe(3);
  });
});

describe("srs", () => {
  const today = "2026-12-21";
  it("интервалы 1, 3, 7, 21 и выучено", () => {
    let c = scheduleAfterAnswer(null, "a", "L", false, today)!;
    expect(c.due).toBe(addDays(today, 1));
    const dues: string[] = [];
    for (let i = 0; i < 3; i++) {
      c = scheduleAfterAnswer(c, "a", "L", true, today)!;
      dues.push(c.due);
    }
    expect(dues).toEqual([addDays(today, 3), addDays(today, 7), addDays(today, 21)]);
    expect(scheduleAfterAnswer(c, "a", "L", true, today)).toBeNull();
  });
  it("после перерыва все просроченные в очереди", () => {
    const cards = ["2026-11-01", "2026-12-01", "2026-12-30"].map((due, i) => ({ itemId: `${i}`, lessonId: "L", step: 0, due, updatedAt: "" }));
    expect(dueCards(cards, today).length).toBe(2);
  });
  it("6-й учебный день, порог очереди, зачёт", () => {
    expect(isReviewDay(5)).toBe(true);
    expect(isReviewDay(4)).toBe(false);
    expect(isReviewDay(11)).toBe(true);
    expect(canOpenNewLesson(20)).toBe(true);
    expect(canOpenNewLesson(21)).toBe(false);
    expect(lessonPassed(8, 10, true)).toBe(true);
    expect(lessonPassed(7, 10, true)).toBe(false);
    expect(lessonPassed(10, 10, false)).toBe(false);
  });
  it("addDays через конец месяца", () => expect(addDays("2026-12-30", 3)).toBe("2027-01-02"));
});

describe("экспорт", () => {
  it("туда и обратно без потерь", () => {
    const p = emptyProgress();
    p.cards.push({ itemId: "a", lessonId: "L", step: 1, due: "2026-12-25", updatedAt: "x" });
    p.lessons.L = { status: "passed", bestScore: "9 из 10", updatedAt: "y" };
    expect(importProgress(exportProgress(p))).toEqual(p);
    expect(() => importProgress(JSON.stringify({ ...p, version: 2 }))).toThrow();
  });
});
