# -*- coding: utf-8 -*-
"""Урок 3 «Проверка перед ходом»: позиции из партий ученика ПЕРЕД его зевком.
Задание: показан его ход (стрелка); найти ход, после которого ничего не висит.
Принимается любой «безопасный» ход: не хуже лучшего на 80 сантипешек и того же класса исхода (verify.outcome_class).
Пишет data/work/l03_checks.json."""
import json
import sys

import chess
import chess.engine

sys.path.insert(0, "tools/content")
from verify import outcome_class  # noqa: E402

NAME = {1: "пешку", 2: "коня", 3: "слона", 4: "ладью", 5: "ферзя"}
# Позиции ДО зевка: ход ученика с падением шанса ≥30 пунктов, после которого соперник сразу взял.
D = []
for line in open("data/moves.jsonl", encoding="utf-8"):
    mv = json.loads(line)["moves"]
    for m, nxt in zip(mv, mv[1:]):
        if m["me"] and m["wp_drop"] >= 30 and "x" in (nxt["played"] or ""):
            D.append({"fen": m["fen"], "my_move_san": m["played"]})
eng = chess.engine.SimpleEngine.popen_uci("/opt/homebrew/bin/stockfish")
out = []
import atexit  # noqa: E402
atexit.register(eng.quit)  # иначе при ошибке процесс движка держит скрипт живым
for k, x in enumerate(D):
    b = chess.Board(x["fen"])
    mine = b.parse_san(x["my_move_san"])
    infos = eng.analyse(b, chess.engine.Limit(depth=14), multipv=min(40, b.legal_moves.count()))
    sc = {i["pv"][0].uci(): i["score"].pov(b.turn).score(mate_score=10000) for i in infos if i.get("pv")}
    best = max(sc.values())
    safe = [m for m, v in sc.items() if v >= best - 80 and outcome_class(v) == outcome_class(best)]
    if mine.uci() in safe or not (1 <= len(safe) <= 12):
        continue
    # что происходит после зевка: ответ соперника по движку
    b2 = b.copy(); b2.push(mine)
    i2 = eng.analyse(b2, chess.engine.Limit(depth=16))
    reply = i2["pv"][0]
    after = -i2["score"].pov(b2.turn).score(mate_score=10000)  # с точки зрения ученика
    if best - after < 200:
        continue
    cap = b2.piece_at(reply.to_square)
    out.append({
        "fen": x["fen"], "mine": mine.uci(), "mine_san": x["my_move_san"], "safe": safe, "best": max(sc, key=sc.get),
        "best_cp": best, "after_cp": after, "reply": reply.uci(), "reply_san": b2.san(reply),
        "takes": NAME.get(cap.piece_type) if cap and cap.color == b.turn else None,
        "pv_after": b2.variation_san(i2["pv"][:4]),
    })
json.dump(out, open("data/work/l03_checks.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("годных позиций:", len(out))
for i, o in enumerate(out[:40]):
    print(i, o["mine_san"], "->", o["pv_after"], "| безопасных:", len(o["safe"]), "| потеря", o["best_cp"] - o["after_cp"])
