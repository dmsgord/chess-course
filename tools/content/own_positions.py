"""Позиции из партий ученика для блоков A и D. Без ника, даты и id партии в выводе.

Запуск: .venv/bin/python tools/content/own_positions.py data/moves.jsonl data/own_candidates.json
"""
from __future__ import annotations

import json
import sys

import chess

BLUNDER, MISTAKE = 30, 15


def own_candidates(moves_jsonl: str) -> dict[str, list[dict]]:
    out = {"hanging": [], "missed_gift": [], "convert": []}
    for line in open(moves_jsonl):
        g = json.loads(line)
        mv = g["moves"]
        won = (g["result"] == "1-0") == (g["color"] == "white") and g["result"] != "1/2-1/2"
        for i, m in enumerate(mv):
            if i + 1 >= len(mv):
                break
            nxt = mv[i + 1]
            # Ученик зевнул, соперник сразу что-то взял: позиция ПОСЛЕ зевка, ход соперника
            if m["me"] and m["wp_drop"] >= BLUNDER and nxt["played"] and "x" in nxt["played"]:
                b = chess.Board(m["fen"])
                b.push_san(m["played"])
                out["hanging"].append({
                    "fen": b.fen(), "my_move_san": m["played"], "opp_best_san": nxt["best"],
                    "opp_played_san": nxt["played"], "cp_before": m["cp_before"], "ply": m["ply"],
                })
            # Соперник зевнул, ученик не наказал: позиция ПЕРЕД ходом ученика
            if not m["me"] and m["wp_drop"] >= BLUNDER and nxt["me"] and nxt["wp_drop"] >= MISTAKE:
                out["missed_gift"].append({
                    "fen": nxt["fen"], "best_san": nxt["best"], "played_san": nxt["played"],
                    "cp_before": nxt["cp_before"], "ply": nxt["ply"],
                })
        # Позиции с +3 и больше, после которых партия не выиграна: первая такая позиция
        if not won:
            for m in mv:
                if m["me"] and m["cp_before"] >= 300 and m["cp_before"] < 2000:
                    out["convert"].append({
                        "fen": m["fen"], "best_san": m["best"], "played_san": m["played"],
                        "cp_before": m["cp_before"], "ply": m["ply"], "phase": m["phase"],
                    })
                    break
    return out


if __name__ == "__main__":
    res = own_candidates(sys.argv[1])
    json.dump(res, open(sys.argv[2], "w"), ensure_ascii=False, indent=1)
    print({k: len(v) for k, v in res.items()})
