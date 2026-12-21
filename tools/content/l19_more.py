# -*- coding: utf-8 -*-
"""Урок 19: доп. кандидаты из своих партий.
trade — перевес ≥ +3 по материалу, ход из партии отдал ≥1.5, а среди сохраняющих ходов есть равный размен.
drill — спокойные позиции +3.5…+6 с лишней фигурой, партия не выиграна (для закрепления).
Пишет data/work/l19_more.json."""
import atexit, json
import chess, chess.engine

V = {1: 1, 2: 3, 3: 3, 4: 5, 5: 9, 6: 0}
eng = chess.engine.SimpleEngine.popen_uci("/opt/homebrew/bin/stockfish")
atexit.register(eng.quit)
L = chess.engine.Limit(depth=16, time=8)

def mat(b, c):
    return sum(V[p.piece_type] * (1 if p.color == c else -1) for p in b.piece_map().values())

trade, drill = [], []
for line in open("data/moves.jsonl", encoding="utf-8"):
    g = json.loads(line)
    won = (g["result"] == "1-0") == (g["color"] == "white") and g["result"] != "1/2-1/2"
    used_drill = False
    for m in g["moves"]:
        if not m["me"] or m["phase"] == "opening":
            continue
        b = chess.Board(m["fen"])
        if b.is_check() or not (300 <= m["cp_before"] <= 700) or mat(b, b.turn) < 3:
            continue
        lost = m["cp_before"] - m["cp_after"] >= 150 and m["cp_after"] < 200
        calm = not any(b.is_capture(x) for x in b.legal_moves if b.is_attacked_by(not b.turn, x.to_square) is False and b.piece_at(x.to_square) and V[b.piece_at(x.to_square).piece_type] >= 3)
        if not won and not used_drill and calm and 350 <= m["cp_before"] <= 600 and 6 <= len([p for p in b.piece_map().values() if p.piece_type not in (1, 6)]) <= 10:
            drill.append({"game": g["game"], "fen": m["fen"], "cp": m["cp_before"], "ply": m["ply"], "result": g["result"]})
            used_drill = True
        if not lost:
            continue
        infos = eng.analyse(b, L, multipv=min(12, b.legal_moves.count()))
        sc = {i["pv"][0]: i["score"].pov(b.turn).score(mate_score=10000) for i in infos if i.get("pv")}
        best = max(sc.values())
        safe = [u for u, v in sc.items() if v >= best - 60 and v >= 250]
        tr = [u for u in safe if b.is_capture(u) and b.piece_at(u.to_square) and b.piece_at(u.to_square).piece_type == b.piece_at(u.from_square).piece_type and b.is_attacked_by(not b.turn, u.to_square)]
        if tr and len(safe) <= 5:
            trade.append({"game": g["game"], "fen": m["fen"], "played": m["played"], "cp_before": m["cp_before"], "cp_after": m["cp_after"],
                          "best": b.san(max(sc, key=sc.get)), "safe": [b.san(u) for u in safe], "trade": [b.san(u) for u in tr], "result": g["result"]})
            print("T", trade[-1], flush=True)
        print(".", g["game"], flush=True)
json.dump({"trade": trade, "drill": drill}, open("data/work/l19_more.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(trade), len(drill))
