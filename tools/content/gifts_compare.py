# -*- coding: utf-8 -*-
"""Без ошибки выжившего: подарки, которые ученик ЗАБРАЛ, против тех, что ПРОПУСТИЛ (все партии).
Подарок = ход ученика, где лучший ход движка — взятие с чистым выигрышем ≥2 (capture_features.gain)."""
import json
import sys
from collections import Counter

import chess

sys.path.insert(0, "tools/content")
from features import capture_features  # noqa: E402

taken, missed = Counter(), Counter()
nt = nm = 0
for line in open("data/moves.jsonl", encoding="utf-8"):
    g = json.loads(line)
    for m in g["moves"]:
        if not m["me"]:
            continue
        b = chess.Board(m["fen"])
        try:
            best = b.parse_san(m["best"])
        except ValueError:
            continue
        if not b.is_capture(best) or b.is_en_passant(best):
            continue
        f = capture_features(m["fen"], best.uci())
        if not f or f["gain"] < 2:
            continue
        fr, to = best.from_square, best.to_square
        dist = max(abs(chess.square_file(fr) - chess.square_file(to)), abs(chess.square_rank(fr) - chess.square_rank(to)))
        back = (chess.square_rank(to) - chess.square_rank(fr)) * (1 if b.turn else -1) < 0
        played = b.parse_san(m["played"])
        tags = [f"бьёт:{f['mover']}", f"дальность≥4:{dist >= 4}", f"назад:{back}", f"был шах:{b.is_check()}",
                f"фаза:{m['phase']}", f"берёт:{f['target']}"]
        if played == best or (b.is_capture(played) and played.to_square == to):
            taken.update(tags); nt += 1
        elif m["wp_drop"] >= 10:  # реально упустил: шанс упал ≥10 пунктов, а не сыграл другой равный ход
            missed.update(tags); nm += 1
print(f"забрал {nt}, пропустил {nm} ({100 * nm / (nt + nm):.0f}%)")
print("признак: доля пропуска среди подарков с этим признаком")
for k in sorted(set(taken) | set(missed)):
    t, mi = taken[k], missed[k]
    if t + mi >= 10:
        print(f"  {k:24s} {mi:3d}/{t + mi:3d} = {100 * mi / (t + mi):.0f}%")
