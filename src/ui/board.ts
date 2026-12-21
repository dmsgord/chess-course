import { Chessground } from "@lichess-org/chessground";
import type { Api } from "@lichess-org/chessground/api";
import type { Key } from "@lichess-org/chessground/types";
import { Chess, SQUARES } from "chess.js";
import type { Uci } from "../lesson/schema";

export function legalDests(fen: string): Map<Key, Key[]> {
  const g = new Chess(fen);
  const dests = new Map<Key, Key[]>();
  for (const s of SQUARES) {
    const ms = g.moves({ square: s, verbose: true });
    if (ms.length) dests.set(s as Key, ms.map((m) => m.to as Key));
  }
  return dests;
}

export function needsPromotion(fen: string, from: string, to: string): boolean {
  const g = new Chess(fen);
  return g.moves({ square: from as never, verbose: true }).some((m) => m.to === to && !!m.promotion);
}

export interface BoardApi {
  setPosition(fen: string, lastMove?: [string, string], interactive?: boolean): void;
  showArrows(a: ([string, string] | [string, string, string])[], color?: "green" | "red" | "blue"): void;
  flash(square: string, kind: "good" | "bad"): void;
  destroy(): void;
}

const PIECES: [string, string][] = [
  ["q", "Ферзь"],
  ["r", "Ладья"],
  ["b", "Слон"],
  ["n", "Конь"],
];

export function createBoard(
  el: HTMLElement,
  o: { fen: string; orientation: "white" | "black"; onMove(m: Uci): void },
): BoardApi {
  const wrap = document.createElement("div");
  wrap.className = "board-wrap";
  const host = document.createElement("div");
  host.className = "board cg-wrap";
  wrap.appendChild(host);
  el.prepend(wrap);
  let fen = o.fen;

  const turnColor = (f: string) => (f.split(" ")[1] === "w" ? "white" : "black");

  const cg: Api = Chessground(host, {
    fen,
    orientation: o.orientation,
    coordinates: true,
    animation: { enabled: true, duration: 200 },
    highlight: { lastMove: true, check: true },
    movable: { free: false, color: turnColor(fen), dests: legalDests(fen), showDests: true },
    draggable: { showGhost: true },
    premovable: { enabled: false },
    drawable: { enabled: false, visible: true },
    events: {
      move: (from, to) => {
        if (needsPromotion(fen, from, to)) askPromotion(from, to);
        else o.onMove(from + to);
      },
    },
  });

  function askPromotion(from: string, to: string) {
    const box = document.createElement("div");
    box.className = "promo";
    const color = turnColor(fen);
    const role: Record<string, string> = { q: "queen", r: "rook", b: "bishop", n: "knight" };
    for (const [p, name] of PIECES) {
      const b = document.createElement("button");
      b.title = name;
      b.setAttribute("aria-label", name);
      const pc = document.createElement("piece");
      pc.className = `${role[p]} ${color}`;
      b.appendChild(pc);
      b.onclick = () => {
        box.remove();
        o.onMove(from + to + p);
      };
      box.appendChild(b);
    }
    const cancel = document.createElement("button");
    cancel.className = "promo-cancel";
    cancel.textContent = "Отмена";
    cancel.onclick = () => {
      box.remove();
      cg.set({ fen });
    };
    box.appendChild(cancel);
    host.appendChild(box);
  }

  return {
    setPosition(f, lastMove, interactive = true) {
      fen = f;
      cg.set({
        fen: f,
        turnColor: turnColor(f),
        lastMove: lastMove as Key[] | undefined,
        check: new Chess(f).inCheck(),
        movable: { color: interactive ? turnColor(f) : undefined, dests: interactive ? legalDests(f) : new Map() },
      });
      cg.setAutoShapes([]);
    },
    showArrows(a, color = "green") {
      cg.setAutoShapes(a.map(([orig, dest, b]) => (orig === dest ? { orig: orig as Key, brush: b ?? color } : { orig: orig as Key, dest: dest as Key, brush: b ?? color })));
    },
    flash(square, kind) {
      cg.setAutoShapes([{ orig: square as Key, brush: kind === "good" ? "green" : "red" }]);
    },
    destroy() {
      cg.destroy();
      wrap.remove();
    },
  };
}
