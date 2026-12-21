# -*- coding: utf-8 -*-
"""Подбор позиций Lichess по теме для ручного написания объяснений.
python pick_theme.py <тема> <out.json> <lo-hi> <n> [<lo-hi> <n> ...]
Исключает позиции, уже использованные в курсе (sourceRef во всех public/lessons/*.json).
Каждую проверяет verify.py: первый ход единственный, принимаемые ходы по всей линии."""
import glob
import os
import json
import sys

import chess

sys.path.insert(0, "tools/content")
from puzzles import select  # noqa: E402
from verify import Verifier  # noqa: E402

theme, outp = sys.argv[1], sys.argv[2]
used = set()
for f in glob.glob("public/lessons/*.json"):
    try:
        L = json.load(open(f, encoding="utf-8"))
    except Exception:
        continue
    if isinstance(L, dict):
        for it in L.get("practice", []):
            used.add(it.get("sourceRef"))
V = Verifier(depth=18)
res = []
args = sys.argv[3:]
for k in range(0, len(args), 2):
    lo, hi = map(int, args[k].split("-"))
    n = int(args[k + 1])
    got = 0
    for p in select(theme, rating=(lo, hi), n=200, max_line=int(os.environ.get("MAXLINE", 4))):
        if p["id"] in used or len(p["line"]) < int(os.environ.get("MINLINE", 1)):
            continue
        if os.environ.get("TO"):  # первый ход — на одно из полей (например TO=h7,h2)
            if p["line"][0][2:4] not in os.environ["TO"].split(","):
                continue
        if os.environ.get("DISC"):  # первый ход — вскрытый шах: шах даёт не та фигура, что пошла
            bb = chess.Board(p["fen"]); mv = chess.Move.from_uci(p["line"][0]); bb.push(mv)
            if not bb.is_check() or set(bb.checkers()) <= {mv.to_square}:
                continue
        if not V.is_unique(p["fen"], p["line"][0]):
            continue
        b = chess.Board(p["fen"])
        p["accepted"] = V.accepted_moves(p["fen"], p["line"])
        p["san"] = b.variation_san([chess.Move.from_uci(x) for x in p["line"]])
        res.append(p); used.add(p["id"]); got += 1
        print(p["id"], p["rating"], p["fen"], "|", p["san"], "| acc", p["accepted"], flush=True)
        print(b, flush=True)
        if got >= n:
            break
V.close()
json.dump(res, open(outp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
