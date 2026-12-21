# -*- coding: utf-8 -*-
"""Урок 5 «Ловим подарки»: какие подарки соперника ученик пропускает и почему (по всем партиям).
Пишет data/work/l05_gifts.json: позиции, где лучший ход — взятие с выигрышем материала, с признаками."""
import json
import sys

import chess

sys.path.insert(0, "tools/content")
from features import capture_features  # noqa: E402
from verify import Verifier  # noqa: E402

D = json.load(open("data/own_candidates.json", encoding="utf-8"))["missed_gift"]
V = Verifier(depth=18)
out, stats = [], {"всего": len(D), "лучший ход — взятие": 0}
for x in D:
    b = chess.Board(x["fen"])
    mv = b.parse_san(x["best_san"])
    if not b.is_capture(mv):
        continue
    stats["лучший ход — взятие"] += 1
    f = capture_features(x["fen"], mv.uci())
    fr, to = mv.from_square, mv.to_square
    dist = max(abs(chess.square_file(fr) - chess.square_file(to)), abs(chess.square_rank(fr) - chess.square_rank(to)))
    back = (chess.square_rank(to) - chess.square_rank(fr)) * (1 if b.turn else -1) < 0
    pl = b.parse_san(x["played_san"])
    tags = {
        "бьёт": f["mover"], "берёт": f["target"], "выигрыш": f["gain"], "дальность": dist, "назад": back,
        "сыграл взятие": b.is_capture(pl), "сыграл шах": b.gives_check(pl),
        "сыграл той же фигурой": pl.from_square == fr,
        "был шах": b.is_check(),
    }
    for k in ("назад", "сыграл взятие", "сыграл шах", "был шах"):
        stats[k] = stats.get(k, 0) + int(bool(tags[k]))
    stats[f"дальность≥4"] = stats.get("дальность≥4", 0) + int(dist >= 4)
    stats[f"бьёт:{f['mover']}"] = stats.get(f"бьёт:{f['mover']}", 0) + 1
    if not V.is_unique(x["fen"], mv.uci()):
        continue
    acc = V.accepted_moves(x["fen"], [mv.uci()])
    out.append({**x, "uci": mv.uci(), "accepted": acc, **tags})
V.close()
json.dump({"stats": stats, "items": out}, open("data/work/l05_gifts.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(stats, ensure_ascii=False, indent=1))
print("уникальных:", len(out))
