"""Отбор задач из базы Lichess (CC0) по темам и рейтингу.

Запуск (один раз, создаёт выжимку): .venv/bin/python tools/content/puzzles.py extract
Колонки: PuzzleId,FEN,Moves,Rating,RatingDeviation,Popularity,NbPlays,Themes,GameUrl,OpeningTags
В задачах Lichess первый ход в Moves делает соперник; позиция урока — после него.
"""
from __future__ import annotations

import csv
import io
import json
import sys

import chess
import zstandard

SRC = "data/puzzles/lichess_db_puzzle.csv.zst"
OUT = "data/puzzles/selected.jsonl"
KEEP_THEMES = {
    "hangingPiece", "fork", "pin", "skewer", "discoveredAttack", "doubleCheck", "deflection", "attraction",
    "capturingDefender", "intermezzo", "backRankMate", "mateIn1", "mateIn2", "sacrifice", "kingsideAttack",
    "queensideAttack", "rookEndgame", "pawnEndgame", "endgame", "crushing", "advantage", "trappedPiece",
    "defensiveMove", "quietMove", "short", "oneMove", "opening", "middlegame", "overloading", "xRayAttack",
}


def extract(rating=(800, 2000), min_pop=80, min_plays=500):
    dctx = zstandard.ZstdDecompressor()
    n = kept = 0
    with open(SRC, "rb") as fh, open(OUT, "w") as out:
        reader = csv.DictReader(io.TextIOWrapper(dctx.stream_reader(fh), encoding="utf-8"))
        for r in reader:
            n += 1
            rt = int(r["Rating"])
            if not (rating[0] <= rt <= rating[1]):
                continue
            if int(r["Popularity"]) < min_pop or int(r["NbPlays"]) < min_plays:
                continue
            themes = r["Themes"].split()
            if not KEEP_THEMES.intersection(themes):
                continue
            moves = r["Moves"].split()
            b = chess.Board(r["FEN"])
            b.push_uci(moves[0])
            out.write(json.dumps({
                "id": r["PuzzleId"], "fen": b.fen(), "line": moves[1:], "rating": rt,
                "pop": int(r["Popularity"]), "plays": int(r["NbPlays"]), "themes": themes,
                "opp_first": moves[0],
            }) + "\n")
            kept += 1
    print(f"всего {n}, отобрано {kept}")


def select(theme: str, rating=(1300, 1900), n=30, max_line=None, extra=None) -> list[dict]:
    res = []
    for line in open(OUT):
        p = json.loads(line)
        if theme not in p["themes"] or not (rating[0] <= p["rating"] <= rating[1]):
            continue
        if max_line and len(p["line"]) > max_line:
            continue
        if extra and not extra(p):
            continue
        res.append(p)
    res.sort(key=lambda p: (-p["pop"], -p["plays"]))
    return res[:n]


if __name__ == "__main__" and sys.argv[1:] == ["extract"]:
    extract()
