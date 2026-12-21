# -*- coding: utf-8 -*-
"""Урок 18 «Ход пешкой — навсегда». Свои позиции: тихий ход пешкой (не взятие, не f/g/h у своего короля),
оценка до ≥ -1, после хода упала ≥ 1.5, а лучший ход не пешкой. Плюс ответ соперника, который наказывает.
Пишет data/work/l18.json. Лимит времени на каждый анализ."""
import atexit, json
import chess, chess.engine

eng = chess.engine.SimpleEngine.popen_uci("/opt/homebrew/bin/stockfish")
eng.configure({"Threads": 8, "Hash": 256})
atexit.register(eng.quit)
L = chess.engine.Limit(depth=16, time=4)
out = []
for line in open("data/moves.jsonl", encoding="utf-8"):
    g = json.loads(line)
    for m in g["moves"]:
        if not m["me"] or m["capture"] or not m["played"][0].islower() or "=" in m["played"]:
            continue
        if m["cp_before"] < -100 or m["cp_before"] > 400 or m["cp_before"] - m["cp_after"] < 150:
            continue
        b = chess.Board(m["fen"])
        mv = b.parse_san(m["played"])
        k = b.king(b.turn)
        near_king = abs(chess.square_file(mv.from_square) - chess.square_file(k)) <= 1 and chess.square_file(k) >= 5 and chess.square_rank(k) in (0, 7)
        if near_king or b.is_check():
            continue
        bm = b.parse_san(m["best"])
        if b.piece_type_at(bm.from_square) == chess.PAWN:
            continue
        infos = eng.analyse(b, L, multipv=8)
        sc = {i["pv"][0].uci(): i["score"].pov(b.turn).score(mate_score=10000) for i in infos if i.get("pv")}
        best = max(sc.values())
        safe = [u for u, v in sc.items() if v >= best - 50]
        if mv.uci() in safe or len(safe) > 4:
            continue
        b2 = b.copy(); b2.push(mv)
        i2 = eng.analyse(b2, L)
        after = -i2["score"].pov(b2.turn).score(mate_score=10000)
        if best - after < 150:
            continue
        out.append({"game": g["game"], "fen": m["fen"], "mine": mv.uci(), "mine_san": m["played"], "phase": m["phase"],
                    "best_cp": best, "after_cp": after, "safe": safe, "safe_san": [b.san(chess.Move.from_uci(u)) for u in safe],
                    "pv_after": b2.variation_san(i2["pv"][:5]), "pv_best": b.variation_san(infos[0]["pv"][:5])})
        print(len(out), m["played"], best, "->", after, "|", out[-1]["pv_after"], "| safe", out[-1]["safe_san"], flush=True)
json.dump(out, open("data/work/l18.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("всего", len(out))
