# -*- coding: utf-8 -*-
"""Урок 20 «Переход в выигранный эндшпиль». Свои позиции: у тебя лишний материал, лучший ход движка —
равный размен фигур (ладья на ладью, ферзь на ферзя, лёгкая на лёгкую), он сохраняет перевес ≥ +2,
а ход из партии был хуже. Пишет data/work/l20.json. Лимит времени на анализ."""
import atexit, json
import chess, chess.engine

V = {1: 1, 2: 3, 3: 3, 4: 5, 5: 9, 6: 0}
eng = chess.engine.SimpleEngine.popen_uci("/opt/homebrew/bin/stockfish")
eng.configure({"Threads": 8, "Hash": 256})
atexit.register(eng.quit)
L = chess.engine.Limit(depth=18, time=5)

def mat(b, c):
    return sum(V[p.piece_type] * (1 if p.color == c else -1) for p in b.piece_map().values())

def eq_trade(b, mv):
    a, t = b.piece_at(mv.from_square), b.piece_at(mv.to_square)
    return a and t and a.piece_type != 1 and V[a.piece_type] == V[t.piece_type]

out = []
for line in open("data/moves.jsonl", encoding="utf-8"):
    g = json.loads(line)
    for m in g["moves"]:
        if not m["me"] or m["phase"] == "opening" or not (150 <= m["cp_before"] <= 900):
            continue
        b = chess.Board(m["fen"])
        if b.is_check() or mat(b, b.turn) < 1:
            continue
        try:
            bm = b.parse_san(m["best"]); pm = b.parse_san(m["played"])
        except ValueError:
            continue
        if not eq_trade(b, bm) or bm == pm or m["cp_before"] - m["cp_after"] < 80:
            continue
        infos = eng.analyse(b, L, multipv=6)
        sc = {i["pv"][0]: i["score"].pov(b.turn).score(mate_score=10000) for i in infos if i.get("pv")}
        best = max(sc.values())
        if best < 200 or sc.get(bm, -99999) < best - 30:
            continue
        safe = [u for u, v in sc.items() if v >= best - 50 and v >= 200]
        if len(safe) > 3:
            continue
        b2 = b.copy(); b2.push(pm); i2 = eng.analyse(b2, L)
        after = -i2["score"].pov(b2.turn).score(mate_score=10000)
        out.append({"game": g["game"], "fen": m["fen"], "phase": m["phase"], "best_san": m["best"], "best_cp": best,
                    "mine_san": m["played"], "mine": pm.uci(), "after_cp": after, "safe": [u.uci() for u in safe],
                    "safe_san": [b.san(u) for u in safe], "pv_best": b.variation_san(infos[0]["pv"][:7]),
                    "pv_after": b2.variation_san(i2["pv"][:5]), "pieces": len(b.piece_map())})
        print(len(out), m["best"], best, "| played", m["played"], after, "|", out[-1]["pv_best"], flush=True)
json.dump(out, open("data/work/l20.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("всего", len(out))
