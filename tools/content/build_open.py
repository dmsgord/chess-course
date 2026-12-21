# -*- coding: utf-8 -*-
"""Уроки 21–25: свои дебютные ошибки (ход ≤ 12, падение шанса ≥ 15%). Для каждой: категория хода,
позиция после ошибки, единственный наказывающий ответ соперника (отрыв ≥ 1.5 от второго). Пишет data/work/open_pun.json."""
import atexit, json
import chess, chess.engine

eng = chess.engine.SimpleEngine.popen_uci("/opt/homebrew/bin/stockfish"); eng.configure({"Threads": 8, "Hash": 256})
atexit.register(eng.quit)
L = chess.engine.Limit(depth=18, time=3)
out = []
for line in open("data/moves.jsonl", encoding="utf-8"):
    g = json.loads(line)
    for m in g["moves"]:
        if not m["me"] or m["ply"] > 24 or m["wp_drop"] < 15:
            continue
        b = chess.Board(m["fen"]); mv = b.parse_san(m["played"]); p = b.piece_type_at(mv.from_square); n = b.fullmove_number
        if p == chess.QUEEN and n <= 8: c = "early_queen"
        elif p == chess.PAWN: c = "pawn"
        elif p == chess.KING and not b.is_castling(mv): c = "king"
        elif b.is_capture(mv): c = "capture"
        elif p in (2, 3) and chess.square_rank(mv.from_square) in (0, 7): c = "develop"
        else: c = "repeat"
        b.push(mv)
        inf = eng.analyse(b, L, multipv=3)
        sc = [i["score"].pov(b.turn).score(mate_score=10000) for i in inf]
        if len(sc) < 2 or sc[0] < 150 or sc[0] - sc[1] < 150:
            continue
        out.append({"game": g["game"], "cat": c, "fen_before": m["fen"], "mine": mv.uci(), "mine_san": m["played"], "fen": b.fen(),
                    "punish": inf[0]["pv"][0].uci(), "punish_san": b.san(inf[0]["pv"][0]), "cp": sc[0], "gap": sc[0] - sc[1],
                    "pv": b.variation_san(inf[0]["pv"][:6]), "best_instead": m["best"], "move_no": n})
        print(len(out), c, m["played"], "→", out[-1]["pv"], sc[0], "gap", sc[0] - sc[1], flush=True)
json.dump(out, open("data/work/open_pun.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("всего", len(out))
