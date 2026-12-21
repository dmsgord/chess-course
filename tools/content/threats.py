# -*- coding: utf-8 -*-
"""Урок 4 «Что задумал соперник»: Lichess defensiveMove — после хода соперника есть угроза, спасает один ход.
Угрозу считаем движком: даём сопернику сходить ещё раз (нулевой ход) и смотрим, что он выигрывает.
Пишет data/work/l04_threats.json."""
import json
import sys

import chess
import chess.engine

sys.path.insert(0, "tools/content")
from puzzles import select  # noqa: E402
from verify import Verifier  # noqa: E402

NAME = {1: "пешку", 2: "коня", 3: "слона", 4: "ладью", 5: "ферзя"}
C = select("defensiveMove", rating=(1150, 1800), n=60, max_line=4,
           extra=lambda p: "mate" not in p["themes"] or "mateIn1" not in p["themes"])
V = Verifier(depth=18)
eng = V.engine
out = []
for p in C:
    b = chess.Board(p["fen"])
    if b.is_check():
        continue
    # угроза: что соперник сделает, если пропустить ход
    nb = b.copy(); nb.push(chess.Move.null())
    if nb.is_check():
        continue
    i0 = eng.analyse(b, chess.engine.Limit(depth=16))
    i1 = eng.analyse(nb, chess.engine.Limit(depth=16))
    base = i0["score"].pov(b.turn).score(mate_score=10000)
    if_pass = i1["score"].pov(b.turn).score(mate_score=10000)
    if base - if_pass < 250:
        continue
    t = i1["pv"][0]
    victim = nb.piece_at(t.to_square)
    mate = i1["score"].pov(nb.turn).is_mate()
    threat = ("мат: " + nb.variation_san(i1["pv"][:3])) if mate else (
        f"{nb.san(t)} — забирает {NAME.get(victim.piece_type, 'материал')}" if victim else nb.san(t))
    if not V.is_unique(p["fen"], p["line"][0]):
        continue
    acc = V.accepted_moves(p["fen"], p["line"])
    out.append({**p, "accepted": acc, "threat": threat, "threat_uci": t.uci(),
                "san": b.variation_san([chess.Move.from_uci(m) for m in p["line"]])})
    print(p["id"], p["rating"], out[-1]["san"], "| угроза:", threat, flush=True)
    if len(out) >= 14:
        break
V.close()
json.dump(out, open("data/work/l04_threats.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("всего", len(out))
