import type { Lesson } from "../lesson/schema";
import type { Progress } from "../progress/store";
import { exportProgress, importProgress, saveProgress } from "../progress/store";
import { lastSync, setSyncToken, syncToken } from "../progress/sync";
import { canOpenNewLesson, dueCards, isReviewDay, localDate } from "../progress/srs";

export interface LessonIndexEntry {
  id: string;
  number: number;
  block: string;
  blockTitle: string;
  title: string;
  file: string;
  available: boolean;
  /** Уроки после основного курса (по свежим партиям) — не входят в «урок N из 46». */
  extra?: boolean;
}

export const THEMES: Record<string, string> = {
  hanging: "Висячие фигуры",
  gift: "Ловить подарки",
  fork: "Вилка",
  pin: "Связка",
  skewer: "Рентген и открытое нападение",
  discovered: "Открытый и двойной шах",
  deflection: "Отвлечение и завлечение",
  removal: "Уничтожение защиты",
  intermezzo: "Промежуточный ход",
  mate: "Матовые схемы",
  sacrifice: "Жертвы на f7/h7",
  calculation: "Счёт вариантов",
  conversion: "Довести до победы",
  king_pawns: "Пешки у своего короля",
  opening: "Дебют",
  strategy: "Стратегия",
  attack: "Атака на короля",
  endgame: "Эндшпиль",
};

export type Status = "new" | "passed" | "repeat" | "locked";

export function courseMap(index: LessonIndexEntry[], p: Progress, today: string) {
  const queue = dueCards(p.cards, today).length;
  const open = canOpenNewLesson(queue);
  const blocks: { block: string; title: string; percent: number; lessons: (LessonIndexEntry & { status: Status })[] }[] = [];
  for (const e of index) {
    let b = blocks.find((x) => x.block === e.block);
    if (!b) blocks.push((b = { block: e.block, title: e.blockTitle, percent: 0, lessons: [] }));
    const rec = p.lessons[e.id];
    let status: Status = rec?.status ?? "new";
    if (!e.available) status = "locked";
    else if (status === "new" && !open) status = "locked";
    b.lessons.push({ ...e, status });
  }
  for (const b of blocks) b.percent = Math.round((100 * b.lessons.filter((l) => l.status === "passed").length) / b.lessons.length);
  const nextAction: "lesson" | "review" | "reviewDay" =
    queue > 0 && isReviewDay(p.studyDays.filter((d) => d < today).length)
      ? "reviewDay"
      : !open
        ? "review"
        : "lesson";
  return { blocks, nextAction, queue };
}

const h = (tag: string, cls = "", html = "") => {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (html) e.innerHTML = html;
  return e;
};

export function renderHome(o: {
  root: HTMLElement;
  index: LessonIndexEntry[];
  progress: Progress;
  lessons: Map<string, Lesson>;
  openLesson(id: string): void;
  openReview(): void;
}) {
  const today = localDate();
  const { blocks, nextAction, queue } = courseMap(o.index, o.progress, today);
  o.root.replaceChildren();
  const wrap = h("div", "home");
  wrap.append(h("h1", "home-title", "Шахматы: курс"));
  wrap.append(h("p", "home-sub", "От 1500 до разряда. Урок в день, повторение — по ошибкам."));

  // Первый запуск: как устроен курс и что делать (цель — до первого действия).
  if (!localStorage.getItem("onboarded")) {
    const card = h("section", "onboard");
    card.append(
      h("h2", "", "Как это работает"),
      h(
        "ol",
        "",
        "<li><b>Входной тест</b> — 24 позиции, минут 20. В каждой написано, что найти: мат или выигрыш фигуры. Ошибаться можно: тест покажет, какие темы уже работают.</li>" +
          "<li><b>Уроки</b> — по одному в день, 15–20 минут. Короткое объяснение с примером, потом задачи на доске (первую разбираем вместе), в конце — доигрываешь позицию из своей партии против движка.</li>" +
          "<li><b>Повторения</b> — позиции, где ты ошибся, вернутся через 1, 3, 7 и 21 день. Так навык остаётся.</li>",
      ),
      h("p", "", "Цель курса — играть на III разряд в очном турнире."),
    );
    const go = h("button", "primary", "Понятно, к тесту");
    go.onclick = () => {
      localStorage.setItem("onboarded", "1");
      o.openLesson(o.index.find((e) => e.available)!.id);
    };
    card.append(go);
    // Остальная главная показывается под карточкой: на втором устройстве сразу видна синхронизация.
    card.append(h("p", "onboard-sync", "Уже занимался на другом устройстве? Подключи синхронизацию внизу страницы — прогресс подтянется."));
    wrap.append(card);
  }

  // Следующее действие
  const next = o.index.find((e) => e.available && o.progress.lessons[e.id]?.status !== "passed");
  const hero = h("div", "hero");
  const resume = o.progress.session ? o.index.find((e) => e.id === o.progress.session!.lessonId) : undefined;
  if ((nextAction === "reviewDay" || nextAction === "review") && queue > 0) {
    hero.append(
      h("div", "hero-label", nextAction === "reviewDay" ? "Сегодня день повторения" : "Сначала повторение"),
      h("div", "hero-title", `${queue} позиций, где ты ошибался`),
    );
    if (nextAction === "review") hero.append(h("p", "", "Новые уроки откроются, когда в очереди останется 20 позиций или меньше."));
    const b = h("button", "primary", "Повторить");
    b.onclick = () => o.openReview();
    hero.append(b);
  } else if (resume || next) {
    const e = resume ?? next!;
    hero.append(h("div", "hero-label", resume ? "Продолжить" : "Следующий урок"), h("div", "hero-title", `${e.number}. ${e.title}`));
    const b = h("button", "primary", resume ? "Продолжить урок" : "Начать");
    b.onclick = () => o.openLesson(e.id);
    hero.append(b);
    if (queue > 0) {
      const r = h("button", "ghost", `Повторить ошибки · ${queue}`);
      r.onclick = () => o.openReview();
      hero.append(r);
    }
  } else {
    hero.append(h("div", "hero-title", "Все доступные уроки пройдены"), h("p", "", "Новые блоки появятся после проверки пилота."));
  }
  if (localStorage.getItem("onboarded")) wrap.append(hero); // до онбординга главная кнопка — на карточке

  // Навыки
  const skills = Object.entries(o.progress.skills).filter(([, v]) => v.tried > 0);
  if (skills.length) {
    const sk = h("div", "skills");
    sk.append(h("h2", "", "Навыки"));
    for (const [k, v] of skills.sort((a, b) => a[1].firstTry / a[1].tried - b[1].firstTry / b[1].tried)) {
      const pct = Math.round((100 * v.firstTry) / v.tried);
      sk.append(
        h(
          "div",
          "skill",
          `<span>${THEMES[k] ?? k}</span><span class="bar"><i style="width:${pct}%"></i></span><span class="pct">${pct}%</span>`,
        ),
      );
    }
    wrap.append(sk);
  }

  // Карта курса
  const map = h("div", "map");
  map.append(h("h2", "", "Программа"));
  for (const b of blocks) {
    const det = h("details", "block") as HTMLDetailsElement;
    det.open = b.lessons.some((l) => l.status !== "locked" && l.status !== "passed");
    det.append(h("summary", "", `<span>${b.title}</span><span class="pct">${b.percent}%</span>`));
    for (const l of b.lessons) {
      const row = h("button", `lesson-row ${l.status}`, `<span class="num">${l.number}</span><span class="lt">${l.title}</span><span class="st">${
        { new: "", passed: "✓", repeat: "повторить", locked: l.available ? "после повторения" : "скоро" }[l.status]
      }</span>`) as HTMLButtonElement;
      row.disabled = l.status === "locked";
      row.onclick = () => o.openLesson(l.id);
      det.append(row);
    }
    map.append(det);
  }
  wrap.append(map);

  // Памятка: правила бывалых игроков, у каждого — урок, где оно разбирается.
  const memo = h("details", "memo");
  memo.append(h("summary", "", "Правила большого пальца — памятка"));
  fetch(`${import.meta.env.BASE_URL}lessons/rules.json`)
    .then((r) => r.json())
    .then((groups: { title: string; rules: { text: string; lesson: number }[] }[]) => {
      for (const g of groups) {
        memo.append(h("h3", "", g.title));
        const ul = h("ul", "");
        for (const r of g.rules) ul.append(h("li", "", `${r.text} <span class="memo-l">урок ${r.lesson}</span>`));
        memo.append(ul);
      }
    })
    .catch(() => {});
  wrap.append(memo);

  // Резервная копия
  const io = h("div", "io");
  const ex = h("button", "link", "Сохранить прогресс в файл");
  ex.onclick = () => {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([exportProgress(o.progress)], { type: "application/json" }));
    a.download = `chess-progress-${today}.json`;
    a.click();
  };
  const im = h("button", "link", "Загрузить из файла");
  im.onclick = () => {
    const inp = document.createElement("input");
    inp.type = "file";
    inp.accept = "application/json";
    inp.onchange = async () => {
      const f = inp.files?.[0];
      if (!f) return;
      try {
        const p = importProgress(await f.text());
        await saveProgress(p);
        location.reload();
      } catch (e) {
        alert((e as Error).message);
      }
    };
    inp.click();
  };
  io.append(ex, im);
  wrap.append(io);

  // Синхронизация телефона и компьютера через закрытый gist
  const sy = h("details", "sync");
  const last = lastSync();
  const err = localStorage.getItem("sync-error");
  sy.append(h("summary", "", syncToken() ? `Синхронизация включена${last ? ` · ${new Date(last).toLocaleString("ru-RU", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" })}` : ""}` : "Синхронизация телефона и компьютера"));
  if (err) sy.append(h("p", "sync-err", err));
  if (syncToken()) {
    const now = h("button", "link", "Синхронизировать сейчас");
    now.onclick = () => {
      localStorage.removeItem("sync-error");
      window.dispatchEvent(new Event("sync-request"));
    };
    const off = h("button", "link", "Отключить на этом устройстве");
    off.onclick = () => {
      setSyncToken(null);
      location.reload();
    };
    sy.append(now, off);
  } else {
    sy.append(h("p", "", "Нужен токен GitHub с одним правом — <b>gist</b>: github.com → Settings → Developer settings → Personal access tokens → Tokens (classic) → Generate new token, отметь только «gist». Вставь его здесь на телефоне и на компьютере. Прогресс хранится в твоём закрытом gist."));
    const inp = h("input", "sync-token") as HTMLInputElement;
    inp.type = "password";
    inp.placeholder = "ghp_…";
    inp.autocomplete = "off";
    const on = h("button", "primary", "Подключить");
    on.onclick = () => {
      if (!inp.value.trim()) return;
      setSyncToken(inp.value);
      localStorage.removeItem("sync-error");
      window.dispatchEvent(new Event("sync-request"));
      location.reload();
    };
    sy.append(inp, on);
  }
  wrap.append(sy);
  wrap.append(h("p", "build", `Версия от ${new Date(__BUILD__).toLocaleString("ru-RU", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" })}`));
  o.root.append(wrap);
}
