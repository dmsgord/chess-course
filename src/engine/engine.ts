import type { Uci } from "../lesson/schema";

export interface InfoLine {
  depth: number;
  cp?: number;
  mate?: number;
  pv: Uci[];
}

export function parseInfo(line: string): InfoLine | null {
  if (!line.startsWith("info ") || !line.includes(" depth ") || !line.includes(" score ")) return null;
  const t = line.split(" ");
  const depth = Number(t[t.indexOf("depth") + 1]);
  const si = t.indexOf("score");
  const res: InfoLine = { depth, pv: [] };
  if (t[si + 1] === "cp") res.cp = Number(t[si + 2]);
  if (t[si + 1] === "mate") res.mate = Number(t[si + 2]);
  const pvi = t.indexOf("pv");
  if (pvi >= 0) res.pv = t.slice(pvi + 1);
  return res;
}

export interface Engine {
  bestMove(fen: string, o: { movetimeMs: number; skill: number }): Promise<Uci>;
  /** Оценка с точки зрения стороны, чей ход. */
  evaluate(fen: string, o: { depth: number }): Promise<{ cp?: number; mate?: number }>;
}

let shared: Engine | null = null;

export function getEngine(): Engine {
  if (shared) return shared;
  const w = new Worker(`${import.meta.env.BASE_URL}engine/stockfish-19-lite-single.js`);
  let queue: Promise<unknown> = Promise.resolve();
  let listener: ((l: string) => void) | null = null;
  w.onmessage = (e) => listener?.(String(e.data));
  const send = (c: string) => w.postMessage(c);
  send("uci");
  send("isready");

  function run<T>(fn: () => Promise<T>): Promise<T> {
    const p = queue.then(fn, fn);
    queue = p.catch(() => undefined);
    return p;
  }

  shared = {
    bestMove: (fen, o) =>
      run(
        () =>
          new Promise<Uci>((resolve) => {
            listener = (l) => {
              if (l.startsWith("bestmove")) resolve(l.split(" ")[1]);
            };
            send(`setoption name Skill Level value ${o.skill}`);
            send(`position fen ${fen}`);
            send(`go movetime ${o.movetimeMs}`);
          }),
      ),
    evaluate: (fen, o) =>
      run(
        () =>
          new Promise((resolve) => {
            let last: InfoLine | null = null;
            listener = (l) => {
              const i = parseInfo(l);
              if (i && !l.includes(" upperbound") && !l.includes(" lowerbound")) last = i;
              if (l.startsWith("bestmove")) resolve({ cp: last?.cp, mate: last?.mate });
            };
            send("setoption name Skill Level value 20");
            send(`position fen ${fen}`);
            send(`go depth ${o.depth}`);
          }),
      ),
  };
  return shared;
}
