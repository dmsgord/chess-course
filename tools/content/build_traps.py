# -*- coding: utf-8 -*-
"""Блок «Ловушки»: берёт выбранные повторяющиеся позиции из data/work/traps_repeat.json,
делает ход-ошибку соперника, проверяет решение verify.py (depth 20). Пишет data/work/traps_items.json."""
import json, sys
import chess
sys.path.insert(0, "tools/content")
from verify import Verifier

T = {e["id"]: e for e in json.load(open("data/work/traps_repeat.json", encoding="utf-8"))}
want = sys.argv[1:]
V = Verifier(depth=20)
out = {}
for pid in want:
    e = T[pid]; b = chess.Board(e["fen"]); blunder = b.san(chess.Move.from_uci(e["moves"][0])); b.push_uci(e["moves"][0])
    line = e["moves"][1:]
    acc = V.accepted_moves(b.fen(), line)
    out[pid] = {"fen": b.fen(), "before": e["fen"], "blunder": e["moves"][0], "blunder_san": blunder, "line": line, "accepted": acc,
                "san": b.variation_san([chess.Move.from_uci(m) for m in line]), "count": e["count"], "rating": e["rating"], "tags": e["tags"]}
    print(pid, e["count"], e["rating"], (e["tags"] or ["-"])[-1], "| ошибка", blunder, "|", out[pid]["san"], "| acc", acc, flush=True)
V.close()
old = json.load(open("data/work/traps_items.json")) if __import__("os").path.exists("data/work/traps_items.json") else {}
old.update(out); json.dump(old, open("data/work/traps_items.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
