import "@lichess-org/chessground/assets/chessground.base.css";
import "@lichess-org/chessground/assets/chessground.cburnett.css";
import "./ui/style.css";
import style from "../content/style.json";
import { validateLesson, type Lesson } from "./lesson/schema";
import { loadProgress, onProgressSaved, saveProgress, type Progress } from "./progress/store";
import { syncNow, syncToken } from "./progress/sync";
import { dueCards, localDate } from "./progress/srs";
import { renderHome, type LessonIndexEntry } from "./ui/home";
import { openLesson } from "./ui/lessonView";
import { registerSW } from "virtual:pwa-register";

// Новая версия на сайте: сервис-воркер скачивает её в фоне, и страница сама перезагружается.
// Без этого установленное на телефон приложение показывало старую версию до ручного перезапуска.
registerSW({ immediate: true });

const root = document.getElementById("app")!;
const base = import.meta.env.BASE_URL;

async function boot() {
  const index: LessonIndexEntry[] = await (await fetch(`${base}lessons/index.json`)).json();
  const lessons = new Map<string, Lesson>();
  for (const e of index.filter((x) => x.available)) {
    const raw = await (await fetch(`${base}lessons/${e.file}`)).json();
    lessons.set(e.id, validateLesson(raw, style));
  }
  const progress = await loadProgress();
  // Карточки повторения на задачи, которых в курсе больше нет (задачу убрали или заменили), выкидываем:
  // иначе счётчик «Повторить ошибки» обещает задачи, а повторение открывается пустым.
  const pruneCards = (p: Progress) => {
    p.cards = p.cards.filter((c) => {
      const l = lessons.get(c.lessonId);
      return !l || l.practice.some((x) => x.id === c.itemId);
    });
  };
  pruneCards(progress);
  const blockTitle = (id: string) => index.find((e) => e.id === id)?.blockTitle ?? "";

  const home = () => {
    window.scrollTo(0, 0);
    renderHome({
      root,
      index,
      progress,
      lessons,
      openLesson: (id) =>
        openLesson({ root, lesson: lessons.get(id)!, progress, total: index.filter((e) => !e.extra).length, blockTitle: blockTitle(id), onExit: home }),
      openReview: () => {
        const due = dueCards(progress.cards, localDate());
        const items = due
          .map((c) => lessons.get(c.lessonId)?.practice.find((p) => p.id === c.itemId))
          .filter((x) => !!x);
        const review: Lesson = {
          id: "review",
          number: 0,
          block: "R",
          kind: "test",
          title: "Повторение",
          why: "",
          idea: "",
          illustrations: [],
          practice: items,
          drills: [],
        };
        openLesson({ root, lesson: review, progress, total: index.filter((e) => !e.extra).length, blockTitle: "", onExit: home, isReview: true });
      },
    });
  };
  home();

  // Синхронизация: при запуске, через 3 с после каждого сохранения и при появлении сети.
  let timer: number | undefined;
  let syncing = false;
  const apply = (m: Progress) => {
    const session = progress.session;
    Object.assign(progress, m);
    progress.session = session;
    pruneCards(progress);
  };
  const sync = async (rerender: boolean) => {
    if (!syncToken() || !navigator.onLine || syncing) return;
    syncing = true;
    try {
      apply(await syncNow(progress));
      await saveProgress(progress, { silent: true });
      if (rerender && document.querySelector(".home")) home();
    } catch (e) {
      localStorage.setItem("sync-error", (e as Error).message);
    } finally {
      syncing = false;
    }
  };
  onProgressSaved(() => {
    clearTimeout(timer);
    timer = window.setTimeout(() => sync(false), 3000);
  });
  window.addEventListener("online", () => sync(true));
  window.addEventListener("sync-request", () => sync(true));
  sync(true);
}

boot().catch((e) => {
  root.innerHTML = `<pre class="fatal">${String(e.message ?? e)}</pre>`;
});
