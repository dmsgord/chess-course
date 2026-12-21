import { describe, expect, it } from "vitest";
import { mergeProgress } from "../src/progress/sync";
import { emptyProgress, type Progress } from "../src/progress/store";

const card = (itemId: string, step: number, updatedAt: string) => ({ itemId, lessonId: "L02", step, due: "2026-12-22", updatedAt });

describe("mergeProgress", () => {
  it("пройденный урок не откатывается назад, даже если вторая копия новее", () => {
    const a: Progress = { ...emptyProgress(), lessons: { L02: { status: "passed", bestScore: "8 из 9", updatedAt: "2026-12-20" } } };
    const b: Progress = { ...emptyProgress(), lessons: { L02: { status: "repeat", bestScore: "5 из 9", updatedAt: "2026-12-21" } } };
    expect(mergeProgress(a, b).lessons.L02.status).toBe("passed");
    expect(mergeProgress(b, a).lessons.L02.status).toBe("passed");
  });

  it("у карточки повторения побеждает более позднее изменение, карточки обеих копий сохраняются", () => {
    const a: Progress = { ...emptyProgress(), cards: [card("L02:1", 1, "2026-12-20T10:00"), card("L02:2", 0, "2026-12-20T10:00")] };
    const b: Progress = { ...emptyProgress(), cards: [card("L02:1", 2, "2026-12-21T09:00"), card("L17:1", 0, "2026-12-21T09:00")] };
    const m = mergeProgress(a, b);
    expect(m.cards.map((c) => c.itemId)).toEqual(["L02:1", "L02:2", "L17:1"]);
    expect(m.cards.find((c) => c.itemId === "L02:1")!.step).toBe(2);
  });

  it("учебные дни объединяются без повторов, навыки не удваиваются, сессия остаётся локальной", () => {
    const a: Progress = { ...emptyProgress(), studyDays: ["2026-12-20", "2026-12-21"], skills: { hanging: { tried: 9, firstTry: 7 } } };
    const b: Progress = { ...emptyProgress(), studyDays: ["2026-12-21", "2026-12-22"], skills: { hanging: { tried: 4, firstTry: 4 }, fork: { tried: 2, firstTry: 1 } } };
    const m = mergeProgress(a, b);
    expect(m.studyDays).toEqual(["2026-12-20", "2026-12-21", "2026-12-22"]);
    expect(m.skills.hanging).toEqual({ tried: 9, firstTry: 7 });
    expect(m.skills.fork).toEqual({ tried: 2, firstTry: 1 });
    expect(m.session).toBeUndefined();
  });
});
