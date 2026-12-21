# -*- coding: utf-8 -*-
"""Урок 4: позиции из своих партий, где у соперника уже была угроза (если пропустить ход — теряешь ≥250),
а ход ученика её не отразил: движок у соперника отвечает именно угрожающим ходом.
Пишет data/work/l04_own.json. Сырые партии наружу не уходят."""
import atexit
import json
import sys

import chess
import chess.engine

sys.path.insert(0, "tools/content")
from verify import outcome_class  # noqa: E402

NAME = {1: "пешку", 2: "коня", 3: "слона", 4: "ладью", 5: "ферзя"}
eng = chess.engine.SimpleEngine.popen_uci("/opt/homebrew/bin/stockfish")
atexit.register(eng.quit)
L = chess.engine.Limit(depth=13)
out = []
for line in open("data/moves.jsonl", encoding="utf-8"):
    mv = json.loads(line)["moves"]
    for m in mv:
        if not m["me"] or m["wp_drop"] < 25 or m["ply"] < 12:
            continue
        b = chess.Board(m["fen"])
        if b.is_check() or len(b.piece_map()) < 12:
            continue
        nb = b.copy(); nb.push(chess.Move.null())
        if nb.is_check():
            continue
        base = eng.analyse(b, L)["score"].pov(b.turn).score(mate_score=10000)
        i1 = eng.analyse(nb, L)
        threat = i1["pv"][0]
        if base - i1["score"].pov(b.turn).score(mate_score=10000) < 250:
            continue
        mine = b.parse_san(m["played"])
        b2 = b.copy(); b2.push(mine)
        i2 = eng.analyse(b2, L)
        if not i2.get("pv") or i2["pv"][0] != threat:
            continue  # соперник наказал чем-то другим — это не «пропущенная угроза»
        infos = eng.analyse(b, L, multipv=min(30, b.legal_moves.count()))
        sc = {i["pv"][0].uci(): i["score"].pov(b.turn).score(mate_score=10000) for i in infos if i.get("pv")}
        best = max(sc.values())
        safe = [u for u, v in sc.items() if v >= best - 80 and outcome_class(v) == outcome_class(best)]
        if not (1 <= len(safe) <= 8) or mine.uci() in safe:
            continue
        cap = nb.piece_at(threat.to_square)
        out.append({"fen": m["fen"], "mine": mine.uci(), "mine_san": m["played"], "safe": safe,
                    "threat": threat.uci(), "threat_san": nb.san(threat),
                    "threat_takes": NAME.get(cap.piece_type) if cap else None,
                    "threat_pv": nb.variation_san(i1["pv"][:3]), "loss": best - (-i2["score"].pov(b2.turn).score(mate_score=10000))})
        print(len(out), m["played"], "| угроза", out[-1]["threat_pv"], "| safe", len(safe), flush=True)
json.dump(out, open("data/work/l04_own.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("всего", len(out))
