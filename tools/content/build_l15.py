# -*- coding: utf-8 -*-
"""Урок 15 «Ходы-кандидаты». Позиции Lichess, где у решающей стороны ≥4 шахов и взятий, а работает один.
Для каждого неработающего кандидата движок даёт опровержение — из него собирается объяснение."""
import json
import sys

import chess
import chess.engine

sys.path.insert(0, "tools/content")
from puzzles import select  # noqa: E402
from verify import Verifier  # noqa: E402

V = Verifier(depth=18)
eng = V.engine
used = set()
for f in __import__("glob").glob("public/lessons/*.json"):
    try:
        for it in json.load(open(f, encoding="utf-8")).get("practice", []):
            used.add(it.get("sourceRef"))
    except Exception:
        pass


def forcing(b):
    return [m for m in b.legal_moves if b.is_capture(m) or b.gives_check(m)]


res = []
for rating, n in (((1000, 1300), 2), ((1300, 1600), 3), ((1600, 1850), 2)):
    got = 0
    for p in select("advantage", rating=rating, n=400, max_line=4) + select("mate", rating=rating, n=200, max_line=4):
        if p["id"] in used:
            continue
        b = chess.Board(p["fen"])
        sol = chess.Move.from_uci(p["line"][0])
        fm = forcing(b)
        if sol not in fm or not (4 <= len(fm) <= 8):
            continue
        if not V.is_unique(p["fen"], p["line"][0]):
            continue
        refut = {}
        for m in fm:
            if m == sol:
                continue
            bb = b.copy(); bb.push(m)
            if bb.is_game_over():
                break
            i = eng.analyse(bb, chess.engine.Limit(depth=14))
            refut[b.san(m)] = (bb.variation_san(i["pv"][:3]), i["score"].pov(b.turn).score(mate_score=10000))
        else:
            p["accepted"] = V.accepted_moves(p["fen"], p["line"])
            p["san"] = b.variation_san([chess.Move.from_uci(x) for x in p["line"]])
            p["forcing"] = [b.san(m) for m in fm]
            p["refut"] = refut
            res.append(p); used.add(p["id"]); got += 1
            print(p["id"], p["rating"], p["fen"], "|", p["san"], "| кандидаты", p["forcing"], flush=True)
            for k, (l, v) in refut.items():
                print("   ", k, "→", l, v, flush=True)
            if got >= n:
                break
V.close()
json.dump(res, open("data/work/l15.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
