# -*- coding: utf-8 -*-
"""Урок 19 «Как реализовать перевес». Свои позиции с перевесом ≥ +3, где ход из партии его упустил.
Для каждой: ход из партии, ответ соперника и оценка после; ходы, сохраняющие перевес (в пределах 0.8 от лучшего и ≥ +2.5).
Пишет data/work/l19.json. Сырые партии наружу не уходят."""
import atexit
import json

import chess
import chess.engine

eng = chess.engine.SimpleEngine.popen_uci("/opt/homebrew/bin/stockfish")
atexit.register(eng.quit)
L = chess.engine.Limit(depth=16)
NAME = {1: "пешку", 2: "коня", 3: "слона", 4: "ладью", 5: "ферзя"}
out = []
for x in json.load(open("data/own_candidates.json", encoding="utf-8"))["convert"]:
    b = chess.Board(x["fen"])
    if b.is_check():
        continue
    try:
        mine = b.parse_san(x["played_san"])
    except ValueError:
        continue
    infos = eng.analyse(b, L, multipv=min(25, b.legal_moves.count()))
    sc = {i["pv"][0].uci(): i["score"].pov(b.turn).score(mate_score=10000) for i in infos if i.get("pv")}
    best = max(sc.values())
    if not (300 <= best < 1500):
        continue
    safe = [u for u, v in sc.items() if v >= best - 80 and v >= 250]
    if mine.uci() in safe or not (1 <= len(safe) <= 6):
        continue
    b2 = b.copy(); b2.push(mine)
    i2 = eng.analyse(b2, L)
    after = -i2["score"].pov(b2.turn).score(mate_score=10000)
    if after > 120:
        continue  # перевес не упущен — не наш случай
    reply = i2["pv"][0]
    cap = b2.piece_at(reply.to_square)
    bi = eng.analyse(b, L)
    out.append({"fen": x["fen"], "mine": mine.uci(), "mine_san": x["played_san"], "safe": safe,
                "best_san": b.san(chess.Move.from_uci(max(sc, key=sc.get))), "best_cp": best, "after_cp": after,
                "reply_san": b2.san(reply), "reply_takes": NAME.get(cap.piece_type) if cap else None,
                "reply_check": b2.gives_check(reply), "pv_after": b2.variation_san(i2["pv"][:4]),
                "pv_best": b.variation_san(bi["pv"][:5]), "pieces": len(b.piece_map())})
    print(len(out), x["played_san"], f"+{best/100:.1f} → {after/100:+.1f}", "|", out[-1]["pv_after"], "| лучше:", out[-1]["pv_best"], "| safe", len(safe), flush=True)
json.dump(out, open("data/work/l19.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("всего", len(out))
