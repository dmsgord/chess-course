import { Chess, type Square } from "chess.js";
import type { Lesson, PracticeItem, Uci } from "../lesson/schema";
import { uciToMove } from "../lesson/schema";
import { checkMove } from "../lesson/check";
import { answer, finishDrill, skipDrill, skipItem, startSession, summary, type SessionSnapshot } from "../lesson/session";
import { createBoard, type BoardApi } from "./board";
import { getEngine } from "../engine/engine";
import { THEMES } from "./home";
import type { Progress } from "../progress/store";
import { saveProgress, markStudyDay } from "../progress/store";
import { localDate, scheduleAfterAnswer } from "../progress/srs";

const h = <K extends keyof HTMLElementTagNameMap>(tag: K, cls = "", html = ""): HTMLElementTagNameMap[K] => {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (html) e.innerHTML = html;
  return e;
};

const FIG: Record<string, string> = { K: "♔", Q: "♕", R: "♖", B: "♗", N: "♘" };
/** Qxh8 → ♕xh8: фигурки читаются быстрее английских букв. */
export function figurines(t: string): string {
  return t.replace(/\b([KQRBN])([a-h]?[1-8]?x?[a-h][1-8](?:=[QRBN])?[+#]?)/g, (_, p: string, rest: string) => `<span class="fig">${FIG[p]}\uFE0E</span>` + rest);
}

/** Простая разметка текста урока: абзацы через пустую строку, **жирный**, фигурки в ходах. */
export function richText(t: string): string {
  const esc = figurines(t.replace(/&/g, "&amp;").replace(/</g, "&lt;"));
  return esc
    .split(/\n\s*\n/)
    .map((p) => `<p>${p.replace(/\*\*(.+?)\*\*/g, "<b>$1</b>").replace(/\n/g, "<br>")}</p>`)
    .join("");
}

function sideToMove(fen: string) {
  return fen.split(" ")[1] === "w" ? "белых" : "чёрных";
}

function san(fen: string, uci: Uci): string {
  try {
    return figurines(new Chess(fen).move(uciToMove(uci)).san);
  } catch {
    return uci;
  }
}

interface Ctx {
  root: HTMLElement;
  lesson: Lesson;
  progress: Progress;
  total: number; // всего уроков в курсе
  blockTitle: string;
  onExit(): void;
  isReview?: boolean;
}

export function openLesson(ctx: Ctx) {
  const { lesson, progress } = ctx;
  let s: SessionSnapshot =
    !ctx.isReview && progress.session?.lessonId === lesson.id ? progress.session : startSession(lesson);
  let board: BoardApi | null = null;

  const persist = async () => {
    if (!ctx.isReview) progress.session = s;
    await saveProgress(progress);
  };

  function crumb() {
    if (ctx.isReview) return "Повторение";
    return `${ctx.blockTitle} · урок ${lesson.number} из ${ctx.total}`;
  }

  function frame(): { boardEl: HTMLElement; panel: HTMLElement } {
    ctx.root.replaceChildren();
    const top = h("div", "topbar");
    const back = h("button", "link", "← Курс");
    back.onclick = () => {
      board?.destroy();
      ctx.onExit();
    };
    top.append(back, h("span", "crumb", crumb()));
    const screen = h("div", "screen");
    const boardEl = h("div", "board-col");
    const panel = h("div", "panel");
    screen.append(boardEl, panel);
    ctx.root.append(top, screen);
    return { boardEl, panel };
  }

  function render() {
    board?.destroy();
    board = null;
    if (s.stage === "intro" && lesson.tryFirst && !triedFirst) return renderTryFirst();
    if (s.stage === "intro") return renderIntro();
    if (s.stage === "practice") return renderPractice();
    if (s.stage === "drill") return renderDrill();
    return renderSummary();
  }

  // ---------- Попробуй сам (до объяснения) ----------
  let triedFirst = false;
  function renderTryFirst() {
    const t = lesson.tryFirst!;
    const { boardEl, panel } = frame();
    panel.append(h("h1", "title", lesson.title));
    panel.append(h("div", "item-prompt", "<b>Попробуй сам, до объяснения.</b> Не в зачёт: не выйдет, ничего страшного, сразу после разберём."));
    panel.append(h("div", "item-goal", t.prompt));
    const fb = h("div", "feedback");
    const actions = h("div", "actions");
    const toIntro = h("button", "primary", "К объяснению");
    toIntro.onclick = () => {
      triedFirst = true;
      render();
    };
    const reveal = (ok: boolean, played?: Uci) => {
      board!.setPosition(t.fen, undefined, false);
      board!.showArrows([[t.accepted[0].slice(0, 2), t.accepted[0].slice(2, 4), "green"], ...(t.revealArrows ?? [])]);
      fb.className = `feedback ${ok ? "good" : "hint"}`;
      fb.innerHTML =
        (ok ? "<b>Нашёл.</b> " : played ? `Ты сыграл ${san(t.fen, played)}. Здесь работает ${san(t.fen, t.accepted[0])}, зелёная стрелка. ` : `Здесь работает ${san(t.fen, t.accepted[0])}, зелёная стрелка. `) +
        richText(t.reveal);
      actions.replaceChildren(toIntro);
    };
    const dunno = h("button", "ghost", "Не вижу, покажи");
    dunno.onclick = () => reveal(false);
    actions.append(dunno);
    panel.append(fb, actions);
    board = createBoard(boardEl, { fen: t.fen, orientation: orient(t.fen), onMove: (mv) => reveal(t.accepted.includes(mv), mv) });
    board.setPosition(t.fen);
    if (t.shownMove) board.showArrows([[t.shownMove.slice(0, 2), t.shownMove.slice(2, 4), "blue"]]);
  }

  // ---------- Идея ----------
  function renderIntro() {
    const { boardEl, panel } = frame();
    const ills = lesson.illustrations;
    let k = 0;
    const cap = h("div", "caption");
    const showIll = () => {
      const il = ills[k];
      if (!board) board = createBoard(boardEl, { fen: il.fen, orientation: orient(il.fen), onMove: () => {} });
      board.setPosition(il.fen, undefined, false);
      board.showArrows(il.arrows);
      cap.innerHTML = richText(il.caption) + (ills.length > 1 ? `<div class="ill-nav">${k + 1} / ${ills.length}</div>` : "");
    };
    if (ills.length) {
      showIll();
      boardEl.append(cap);
      if (ills.length > 1) {
        const nav = h("div", "row");
        const prev = h("button", "ghost", "←");
        const next = h("button", "ghost", "→");
        prev.onclick = () => ((k = (k + ills.length - 1) % ills.length), showIll());
        next.onclick = () => ((k = (k + 1) % ills.length), showIll());
        nav.append(prev, next);
        boardEl.append(nav);
      }
    }
    panel.append(h("h1", "title", lesson.title));
    if (lesson.goal) panel.append(h("div", "goal", `<span class="label">Цель урока</span>${lesson.goal}`));
    // Вступление — только цель, объяснение, правило: без перегруза (теория когнитивной нагрузки).
    panel.append(h("div", "idea", richText(lesson.idea)));
    if (lesson.altIdea) {
      const alt = h("div", "alt-idea", `<span class="label">Другими словами</span>` + richText(lesson.altIdea));
      alt.hidden = true;
      const btn = h("button", "link", "Объясни иначе");
      btn.onclick = () => {
        alt.hidden = !alt.hidden;
        btn.textContent = alt.hidden ? "Объясни иначе" : "Скрыть";
      };
      panel.append(btn, alt);
    }
    if (lesson.rule) panel.append(h("div", "rule", `<span class="label">Правило урока</span>${richText(lesson.rule)}`));
    const go = h("button", "primary", `К задачам · ${lesson.practice.length}`);
    go.onclick = async () => {
      s = { ...s, stage: "practice" };
      await persist();
      render();
    };
    const act = h("div", "actions");
    act.append(go);
    panel.append(act);
  }

  function orient(fen: string): "white" | "black" {
    return fen.split(" ")[1] === "w" ? "white" : "black";
  }

  // ---------- Практика ----------
  function renderPractice() {
    const { boardEl, panel } = frame();
    const item: PracticeItem = lesson.practice[s.itemIndex];
    // позиция с учётом уже сделанных ходов линии
    const g = new Chess(item.fen);
    for (let i = 0; i < s.playerMoveIndex * 2; i++) g.move(uciToMove(item.line[i]));
    let fen = g.fen();
    const n = lesson.practice.length;
    const demo = lesson.kind !== "test" && !ctx.isReview && s.itemIndex === 0 && !lesson.tryFirst;

    panel.append(h("div", "task", `Позиция ${s.itemIndex + 1} из ${n} · ход ${sideToMove(item.fen)}`));
    if (lesson.kind === "test" && !ctx.isReview && s.itemIndex === 0 && lesson.why) panel.append(h("div", "item-prompt", lesson.why));
    // Задача всегда написана явно: без неё непонятно, что делать на доске.
    panel.append(
      h(
        "div",
        "item-goal",
        item.prompt ??
          `<b>Найди лучший ход за ${sideToMove(item.fen)}.</b> ` +
            (item.line.length > 1 ? "Это несколько ходов подряд: соперник ответит сам, потом снова твой ход." : ""),
      ),
    );
    if (s.itemIndex === 0)
      panel.append(h("div", "item-howto", "Ходи мышкой или пальцем: перетащи фигуру или нажми на неё, потом на поле. Не видишь ход? Нажми «Подсказка», потом «Показать ход»."));
    const dots = h("div", "dots");
    lesson.practice.forEach((it, i) => {
      const st = s.firstTry[it.id];
      dots.append(h("span", i === s.itemIndex ? "cur" : st === true ? "ok" : st === false ? "bad" : ""));
    });
    panel.append(dots);
    if (lesson.kind !== "test" && !ctx.isReview) {
      const det = h("details", "idea-fold");
      det.append(h("summary", "", "Идея урока"), h("div", "idea", richText(lesson.idea)));
      if (lesson.rule) det.append(h("div", "rule", richText(lesson.rule)));
      panel.append(det);
    }
    const fb = h("div", "feedback");
    panel.append(fb);
    const actions = h("div", "actions");
    const hintBtn = h("button", "ghost", "Подсказка");
    const showBtn = h("button", "ghost", "Показать ход");
    actions.append(hintBtn, showBtn);
    panel.append(actions);

    hintBtn.onclick = () => {
      fb.className = "feedback hint";
      fb.innerHTML = richText(item.hint);
    };
    showBtn.onclick = () => revealAndNext();
    const report = h("button", "report", "⚑");
    report.title = "Сообщить об ошибке в задаче";
    report.setAttribute("aria-label", "Сообщить об ошибке в задаче");
    report.onclick = async () => {
      const text = prompt("Что не так в этой задаче? (ход, подсказка, объяснение)");
      if (!text) return;
      (progress.reports ??= []).push({ itemId: item.id, text, date: new Date().toISOString() });
      await saveProgress(progress);
      report.textContent = "✓";
      report.title = "Записал, спасибо";
      report.disabled = true;
    };
    panel.append(report);

    function revealAndNext() {
      const best = item.line[s.playerMoveIndex * 2];
      board!.setPosition(fen, undefined, false);
      board!.showArrows([[best.slice(0, 2), best.slice(2, 4)]]);
      fb.className = "feedback bad";
      fb.innerHTML = `<b>Ход: ${san(fen, best)}.</b>` + richText(item.explanation);
      if (item.explainArrows) board!.showArrows([[best.slice(0, 2), best.slice(2, 4)], ...item.explainArrows]);
      recordAnswer(false);
      s = skipItem(s, lesson);
      persist();
      actions.replaceChildren(nextBtn());
    }

    function nextBtn() {
      const b = h("button", "primary", s.stage === "practice" ? "Дальше" : "К итогу");
      if (s.stage === "drill") b.textContent = "К закреплению";
      b.onclick = () => render();
      setTimeout(() => {
        // Без резкого прыжка: фокус без прокрутки, затем плавно показываем объяснение, если оно ниже экрана.
        b.focus({ preventScroll: true });
        const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
        fb.scrollIntoView({ behavior: calm ? "auto" : "smooth", block: "nearest" });
      }, 350);
      return b;
    }

    board = createBoard(boardEl, {
      fen,
      orientation: orient(item.fen),
      onMove: async (mv) => {
        const res = checkMove(item, s.playerMoveIndex, mv);
        const best = item.line[s.playerMoveIndex * 2];
        if (res === "wrong") {
          const r = answer(s, lesson, res);
          s = r.s;
          await persist();
          if (r.feedback === "hint") {
            // Обратная связь по делу: показываем, чем соперник отвечает на неверный ход (движок), потом подсказка.
            const after = new Chess(fen);
            after.move(uciToMove(mv));
            board!.setPosition(after.fen(), [mv.slice(0, 2), mv.slice(2, 4)], false);
            fb.className = "feedback hint";
            fb.innerHTML = `<b>Не то.</b> Смотрю, что ответит соперник…`;
            const prev = [...actions.children];
            const retry = h("button", "primary", "Попробовать снова");
            let retried = false;
            retry.onclick = () => {
              retried = true;
              board!.setPosition(fen);
              actions.replaceChildren(...prev);
              fb.innerHTML = `<b>Подсказка.</b>` + richText(item.hint);
            };
            actions.replaceChildren(retry);
            if (after.isGameOver()) {
              fb.innerHTML = `<b>Не то.</b> Попробуй ещё раз, с подсказкой.`;
            } else {
              try {
                const rep = await getEngine().bestMove(after.fen(), { movetimeMs: 700, skill: 20 });
                if (!retried) {
                  board!.showArrows([[rep.slice(0, 2), rep.slice(2, 4), "red"]]);
                  fb.innerHTML = `<b>Не то.</b> На ${san(fen, mv)} у соперника есть ответ ${san(after.fen(), rep)} (красная стрелка). Нажми «Попробовать снова», дам подсказку.`;
                }
              } catch {
                if (!retried) fb.innerHTML = `<b>Не то.</b> Нажми «Попробовать снова», дам подсказку.`;
              }
            }
          } else {
            board!.setPosition(fen);
            board!.setPosition(fen, undefined, false);
            board!.showArrows([[best.slice(0, 2), best.slice(2, 4)]]);
            fb.className = "feedback bad";
            fb.innerHTML = `Ты сыграл ${san(fen, mv)}. <b>Правильно: ${san(fen, best)}.</b>` + richText(item.explanation);
            recordAnswer(false);
            s = skipItem(s, lesson);
            await persist();
            actions.replaceChildren(nextBtn());
          }
          return;
        }
        const wasLast = s.playerMoveIndex === Math.ceil(item.line.length / 2) - 1;
        const r = answer(s, lesson, res);
        // для продолжения линии всегда играем главный ход
        const played = res === "best" ? mv : best;
        const g2 = new Chess(fen);
        g2.move(uciToMove(played));
        if (res === "accepted") {
          fb.className = "feedback good";
          fb.innerHTML = `<b>Тоже годится.</b> ${wasLast ? "" : `Продолжим с главного хода ${san(fen, best)}.`}`;
        }
        if (!wasLast) {
          const reply = item.line[s.playerMoveIndex * 2 + 1];
          s = r.s;
          await persist();
          board!.setPosition(g2.fen(), [played.slice(0, 2), played.slice(2, 4)], false);
          setTimeout(() => {
            const before = g2.fen();
            g2.move(uciToMove(reply));
            fen = g2.fen();
            board!.setPosition(fen, [reply.slice(0, 2), reply.slice(2, 4)]);
            if (res === "best") {
              fb.className = "feedback good";
              fb.innerHTML = `<b>Верно.</b> Соперник ответил ${san(before, reply)}. Твой ход.`;
            }
            if (demo) showDemoStep();
          }, 450);
          return;
        }
        board!.setPosition(g2.fen(), [played.slice(0, 2), played.slice(2, 4)], false);
        const clean = s.firstTry[item.id] !== false;
        recordAnswer(clean);
        s = r.s;
        await persist();
        fb.className = "feedback good";
        fb.innerHTML = `<b>${res === "best" ? "Верно" : "Тоже годится"}.</b>`;
        if (item.explainArrows) board!.showArrows(item.explainArrows);
        actions.replaceChildren(nextBtn());
        // Разбор сразу после хода (вопрос с вариантами убран по просьбе ученика: лишний клик, разбор не находили).
        fb.innerHTML += richText(item.explanation);
      },
    });
    board.setPosition(fen);
    if (demo) showDemoStep();
    else if (item.shownMove && s.playerMoveIndex === 0) board.showArrows([[item.shownMove.slice(0, 2), item.shownMove.slice(2, 4), "blue"]]);

    /** Разобранный пример (Меррилл: показать → дать сделать): стрелка на нужный ход и объяснение заранее. */
    function showDemoStep() {
      const mvNow = item.line[s.playerMoveIndex * 2];
      board!.showArrows([[mvNow.slice(0, 2), mvNow.slice(2, 4), "green"]]);
      fb.className = "feedback demo";
      fb.innerHTML =
        (s.playerMoveIndex === 0 ? `<b>Разбираем вместе.</b> Первую задачу решаем по стрелке, дальше сам.` : `<b>Дальше по стрелке.</b>`) +
        richText(item.explanation) +
        `<p>Сыграй ход ${san(fen, mvNow)} по зелёной стрелке.</p>`;
    }

    function recordAnswer(correct: boolean) {
      if (demo) return; // разобранный пример не идёт в навыки и повторения
      const sk = (progress.skills[item.theme] ??= { tried: 0, firstTry: 0 });
      sk.tried += 1;
      if (correct) sk.firstTry += 1;
      const today = localDate();
      const i = progress.cards.findIndex((c) => c.itemId === item.id);
      const existing = i >= 0 ? progress.cards[i] : null;
      if (!correct || ctx.isReview || existing) {
        const next = scheduleAfterAnswer(existing, item.id, lessonIdOf(item), correct, today);
        if (i >= 0) progress.cards.splice(i, 1);
        if (next) progress.cards.push(next);
      }
    }
  }

  function lessonIdOf(item: PracticeItem) {
    return ctx.isReview ? item.id.split(":")[0] : lesson.id;
  }

  // ---------- Закрепление ----------
  function renderDrill() {
    const { boardEl, panel } = frame();
    const d = lesson.drills[s.drillIndex];
    const me = d.fen.split(" ")[1] as "w" | "b";
    const g = new Chess(d.fen);
    let myMoves = 0;
    let busy = false;
    let startEval: number | null = null;
    /** Ходы ученика: позиция до хода, ход, ответ движка — для разбора после неудачи. */
    const hist: { fen: string; mv: string; reply?: string }[] = [];
    if (d.goal === "keep" || d.goal === "gain")
      getEngine()
        .evaluate(d.fen, { depth: 12 })
        .then((ev) => {
          if (startEval === null) startEval = ev.mate !== undefined ? (ev.mate > 0 ? 10000 : -10000) : (ev.cp ?? 0);
        });

    panel.append(h("div", "task", `Закрепление${lesson.drills.length > 1 ? ` ${s.drillIndex + 1} из ${lesson.drills.length}` : ""} · играешь ${me === "w" ? "белыми" : "чёрными"} против движка`));
    panel.append(h("div", "idea drill-brief", richText(d.brief).replace(/(Зачем:|Что делать:|Засчитано:)/g, "<b>$1</b>")));
    const status = h("div", "feedback");
    status.textContent = `Твой ход. Ходов сделано: 0 из ${d.maxMoves}.`;
    panel.append(status);
    const actions = h("div", "actions");
    const restart = h("button", "ghost", "Начать заново");
    restart.onclick = () => render();
    const skip = h("button", "ghost", "Пропустить");
    skip.title = "Пропустить закрепление, урок можно пройти и без него";
    skip.onclick = async () => {
      s = skipDrill(s, lesson);
      await persist();
      render();
    };
    // Подсказка во время игры, по ступеням: сначала что висит, потом ход.
    const hintBtn = h("button", "ghost", "Подсказка");
    let hintStep = 0;
    let hintFen = "";
    hintBtn.onclick = async () => {
      if (busy || g.turn() !== me) return;
      if (hintFen !== g.fen()) { hintFen = g.fen(); hintStep = 0; }
      const VAL: Record<string, number> = { p: 1, n: 3, b: 3, r: 5, q: 9, k: 100 };
      const opp = me === "w" ? "b" : "w";
      if (hintStep === 0) {
        const danger: Square[] = [];
        for (const row of g.board()) for (const x of row) {
          if (!x || x.color !== me || x.type === "k") continue;
          const att = g.attackers(x.square, opp);
          if (!att.length) continue;
          const cheapest = Math.min(...att.map((q) => VAL[g.get(q)!.type]));
          if (!g.attackers(x.square, me).length || cheapest < VAL[x.type]) danger.push(x.square);
        }
        board!.showArrows(danger.map((q) => [q, q, "red"] as [string, string, string]));
        status.className = "feedback hint";
        status.textContent = danger.length
          ? `Под угрозой: ${danger.join(", ")} (красные кружки). Нажми ещё раз, покажу ход.`
          : "Сейчас ничего не висит. Проверь, что твой ход ничего не оставит без защиты. Нажми ещё раз, покажу ход.";
        hintStep = 1;
      } else {
        const best = await getEngine().bestMove(g.fen(), { movetimeMs: 800, skill: 20 });
        board!.showArrows([[best.slice(0, 2), best.slice(2, 4), "green"]]);
        status.className = "feedback hint";
        status.textContent = `Ход движка: ${new Chess(g.fen()).move(uciToMove(best)).san} (зелёная стрелка).`;
      }
    };
    actions.append(hintBtn, restart, skip);
    panel.append(actions);

    const done = async (ok: boolean, text: string) => {
      status.className = `feedback ${ok ? "good" : "bad"}`;
      status.innerHTML = text;
      board!.setPosition(g.fen(), undefined, false);
      s = finishDrill(s, lesson, ok);
      await persist();
      if (!ok && hist.length) {
        const pm = h("div", "feedback hint", "Разбираю, где ушло…");
        status.after(pm);
        explainLoss(pm).catch(() => pm.remove());
      }
      if (ok) {
        const b = h("button", "primary", s.stage === "summary" ? "К итогу" : "Следующее закрепление");
        b.onclick = () => render();
        actions.replaceChildren(b);
      }
    };

    board = createBoard(boardEl, {
      fen: d.fen,
      orientation: me === "w" ? "white" : "black",
      onMove: async (mv) => {
        if (busy) return;
        busy = true;
        hist.push({ fen: g.fen(), mv });
        g.move(uciToMove(mv));
        myMoves += 1;
        board!.setPosition(g.fen(), [mv.slice(0, 2), mv.slice(2, 4)], false);
        if (await judge()) return;
        status.className = "feedback";
        status.textContent = "Движок думает…";
        const reply = await getEngine().bestMove(g.fen(), { movetimeMs: 700, skill: d.engineSkill });
        hist[hist.length - 1].reply = reply;
        g.move(uciToMove(reply));
        board!.setPosition(g.fen(), [reply.slice(0, 2), reply.slice(2, 4)]);
        if (await judge()) return;
        status.textContent = `Твой ход. Ходов сделано: ${myMoves} из ${d.maxMoves}.`;
        busy = false;
      },
    });
    board.setPosition(d.fen);

    /** Разбор неудачи: какой ход ученика сильнее всего уронил оценку, что было лучше, чем наказал движок. */
    async function explainLoss(box: HTMLElement) {
      const eng = getEngine();
      const val = (ev: { cp?: number; mate?: number }) => (ev.mate !== undefined ? (ev.mate > 0 ? 10000 : -10000) : (ev.cp ?? 0));
      const NAMES: Record<string, string> = { p: "пешку", n: "коня", b: "слона", r: "ладью", q: "ферзя" };
      let worst = { i: -1, drop: -Infinity };
      for (let i = Math.max(0, hist.length - 4); i < hist.length; i++) {
        const before = val(await eng.evaluate(hist[i].fen, { depth: 12 }));
        const g1 = new Chess(hist[i].fen);
        g1.move(uciToMove(hist[i].mv));
        const after = g1.isCheckmate() ? 10000 : -val(await eng.evaluate(g1.fen(), { depth: 12 }));
        if (before - after > worst.drop) worst = { i, drop: before - after };
      }
      const e = hist[worst.i];
      const better = await eng.bestMove(e.fen, { movetimeMs: 1000, skill: 20 });
      const g1 = new Chess(e.fen);
      const mySan = g1.move(uciToMove(e.mv)).san;
      let punish = "";
      const arrows: [string, string, string][] = [
        [e.mv.slice(0, 2), e.mv.slice(2, 4), "red"],
        [better.slice(0, 2), better.slice(2, 4), "green"],
      ];
      if (e.reply) {
        const r = g1.move(uciToMove(e.reply));
        punish = r.captured ? ` Движок ответил ${r.san} и забрал ${NAMES[r.captured]} (синяя стрелка).` : ` Движок ответил ${r.san} (синяя стрелка).`;
        // Почему висело: ушёл защитник или фигура встала под бой.
        const from = e.mv.slice(0, 2) as Square, to = e.mv.slice(2, 4) as Square, hit = e.reply.slice(2, 4) as Square;
        const PIECE: Record<string, string> = { p: "пешка", n: "конь", b: "слон", r: "ладья", q: "ферзь", k: "король" };
        const moved = new Chess(e.fen).get(from);
        if (r.captured && hit === to) punish += ` Ты поставил ${NAMES[moved!.type] ?? "фигуру"} на ${to}, а это поле бьёт соперник.`;
        else if (r.captured && new Chess(e.fen).attackers(hit, me).includes(from))
          punish += ` Твой ${PIECE[moved!.type]} с ${from} защищал ${hit} и ушёл.`;
        arrows.push([e.reply.slice(0, 2), e.reply.slice(2, 4), "blue"]);
      }
      const betterSan = new Chess(e.fen).move(uciToMove(better)).san;
      const moveNo = worst.i + 1;
      board!.setPosition(e.fen, undefined, false);
      board!.showArrows(arrows);
      box.innerHTML =
        `<b>Где ушло: твой ${moveNo}-й ход ${mySan}</b> (красная стрелка).${punish}` +
        (betterSan !== mySan ? ` Лучше было ${betterSan} (зелёная стрелка).` : "") +
        ` На доске позиция перед этим ходом. Посмотри, что после ${mySan} осталось без защиты или что ты не заметил в ходе соперника.`;
      // Переигровка с места ошибки, а не с начала (как takeback в Play vs Coach / Game Review).
      const again = h("button", "primary", "Переиграть с этого хода");
      again.onclick = () => {
        g.load(e.fen);
        myMoves = worst.i;
        hist.length = worst.i;
        busy = false;
        box.remove();
        status.className = "feedback";
        status.textContent = `Твой ход. Ходов сделано: ${myMoves} из ${d.maxMoves}.`;
        board!.setPosition(e.fen);
        actions.replaceChildren(hintBtn, restart, skip);
      };
      actions.replaceChildren(again, restart, skip);
    }

    async function judge(): Promise<boolean> {
      if (g.isCheckmate()) {
        const iWon = g.turn() !== me;
        if (iWon) await done(true, "<b>Мат.</b> Закрепление выполнено.");
        else await done(false, "<b>Тебе мат.</b> Попробуй ещё раз.");
        return true;
      }
      if (g.isDraw() || g.isStalemate()) {
        if (d.goal === "draw") await done(true, "<b>Ничья.</b> Удержал, закрепление выполнено.");
        else await done(false, `<b>Ничья${g.isStalemate() ? " (пат)" : ""}.</b> Здесь нужна победа. Попробуй ещё раз.`);
        return true;
      }
      if (g.turn() !== me) return false; // оцениваем после хода соперника
      if (d.goal === "draw" && myMoves >= d.maxMoves) {
        await done(true, `<b>Продержался ${d.maxMoves} ходов.</b> Закрепление выполнено.`);
        return true;
      }
      const ev = await getEngine().evaluate(g.fen(), { depth: 12 });
      const pov = ev.mate !== undefined ? (ev.mate > 0 ? 10000 : -10000) : (ev.cp ?? 0);
      if (d.goal === "gain") {
        // Ловим подарки: слабый движок ошибается; засчитано, когда ты забрал материал (оценка +2.5 от старта).
        if (startEval === null) startEval = pov;
        if (pov >= startEval + 250) {
          await done(true, "<b>Подарок пойман.</b> Ты забрал то, что движок оставил под боем. Закрепление выполнено.");
          return true;
        }
        if (pov < startEval - 150) {
          await done(false, "<b>Подарок сделал ты.</b> Оценка упала больше чем на полторы пешки.");
          return true;
        }
        if (myMoves >= d.maxMoves) {
          await done(false, `<b>${d.maxMoves} ходов, а подарок не пойман.</b> Скорее всего, он был. Проверяй поля своих коней после каждого хода движка. Начни заново.`);
          return true;
        }
        return false;
      }
      if (d.goal === "convert") {
        // Реализация перевеса: засчитано, когда перевес вырос до +9 или фигур мало и перевес ≥ +4.
        const pieces = g.board().flat().filter((x) => x && x.type !== "p" && x.type !== "k").length;
        if (pov >= 900 || (pieces <= 4 && pov >= 400)) {
          await done(true, "<b>Перевес реализован.</b> Фигуры разменяны или материала стало ещё больше, дальше дело техники. Закрепление выполнено.");
          return true;
        }
        if (pov < 150) {
          await done(false, "<b>Перевес упущен.</b> Оценка меньше +1.5.");
          return true;
        }
        if (myMoves >= d.maxMoves) {
          await done(false, `<b>${d.maxMoves} ходов, а перевес не вырос.</b> Меняй фигуры и не давай контригры. Начни заново.`);
          return true;
        }
        return false;
      }
      if (d.goal === "keep") {
        if (startEval === null) startEval = pov;
        if (pov < startEval - 150) {
          await done(false, "<b>Материал ушёл.</b> Оценка упала больше чем на полторы пешки.");
          return true;
        }
        if (myMoves >= d.maxMoves) {
          await done(true, `<b>${d.maxMoves} ходов без потерь.</b> Закрепление выполнено.`);
          return true;
        }
        return false;
      }
      if (d.goal !== "draw" && ev.mate !== undefined && ev.mate > 0 && ev.mate <= 3) {
        await done(true, `<b>Мат в ${ev.mate} неизбежен.</b> Дальше дело техники, закрепление выполнено.`);
        return true;
      }
      if (d.goal !== "draw" && pov < 150) {
        await done(false, "<b>Перевес упущен.</b> Оценка движка уже меньше +1.5. Начни заново и вспомни правило урока.");
        return true;
      }
      if (d.goal === "draw" && pov < -300) {
        await done(false, "<b>Позиция проиграна.</b> Начни заново.");
        return true;
      }
      if (d.goal !== "draw" && myMoves >= d.maxMoves) {
        await done(false, `<b>${d.maxMoves} ходов прошло, а мата нет.</b> Попробуй быстрее.`);
        return true;
      }
      return false;
    }
  }

  // ---------- Итог ----------
  function renderSummary() {
    const { boardEl, panel } = frame();
    boardEl.remove();
    const sm = summary(s, lesson);
    if (!ctx.isReview) {
      const rec = (progress.lessons[lesson.id] ??= { status: "new", bestScore: "", updatedAt: "" });
      if (lesson.kind === "test" || sm.passed) rec.status = "passed";
      else if (rec.status !== "passed") rec.status = "repeat";
      rec.bestScore = `${sm.firstTryCorrect} из ${sm.total}`;
      rec.updatedAt = new Date().toISOString();
      progress.session = undefined;
    }
    markStudyDay(progress, localDate());
    saveProgress(progress);

    panel.append(h("h1", "title", ctx.isReview ? "Повторение закончено" : lesson.title));
    panel.append(h("div", "score", `${sm.firstTryCorrect} <small>из ${sm.total} с первой попытки</small>`));
    let verdict: string;
    if (ctx.isReview) verdict = "Ошибки вернутся завтра, верные позже.";
    else if (lesson.kind === "test") verdict = "Это не оценка, а карта: что уже работает и где копать. Она же сохранена на главной.";
    else if (sm.passed) verdict = "Урок пройден.";
    else if (!sm.drillsDone) verdict = "С первого раза закрепление не получилось, так бывает. Урок помечен «повторить»: вернись к нему завтра, на свежую голову обычно щёлкает.";
    else verdict = "Для зачёта нужно 80% с первой попытки. С первого прохода не вышло, так бывает. Урок помечен «повторить», вернись к нему завтра. Во второй раз обычно щёлкает.";
    panel.append(h("p", "verdict", verdict));
    // Backward Design / Ганье-8: достигнута ли заявленная цель.
    if (lesson.goal && !ctx.isReview && lesson.kind !== "test")
      panel.append(h("div", `goal ${sm.passed ? "goal-ok" : "goal-no"}`, `<span class="label">Цель урока: ${sm.passed ? "достигнута" : "пока нет"}</span>${lesson.goal}`));
    // Входной тест — диагностика: по каждой теме результат и куда смотреть.
    if (lesson.kind === "test" && !ctx.isReview) {
      const rows = new Map<string, { ok: number; n: number; lesson: string }>();
      for (const it of lesson.practice) {
        const r = rows.get(it.theme) ?? { ok: 0, n: 0, lesson: /уроке (\d+)/.exec(it.explanation)?.[1] ?? "" };
        r.n += 1;
        if (s.firstTry[it.id] !== false) r.ok += 1;
        rows.set(it.theme, r);
      }
      const tbl = h("div", "test-map");
      for (const [t, r] of [...rows].sort((a, b) => a[1].ok / a[1].n - b[1].ok / b[1].n))
        tbl.append(h("div", `test-row ${r.ok === r.n ? "ok" : r.ok === 0 ? "no" : "mid"}`, `<span>${THEMES[t] ?? t}</span><span>${r.ok} из ${r.n}</span><span>${r.lesson ? `урок ${r.lesson}` : ""}</span>`));
      panel.append(h("p", "", "Сверху темы, где сейчас слабее всего. Уроки идут по порядку, но на эти обрати особое внимание."), tbl);
    }
    if (sm.toReview.length && !ctx.isReview)
      panel.append(h("p", "", `В повторение ушло позиций: ${sm.toReview.length}. Они вернутся завтра.`));
    const b = h("button", "primary", "На главную");
    b.onclick = () => ctx.onExit();
    const act = h("div", "actions");
    act.append(b);
    panel.append(act);
  }

  persist();
  render();
}
