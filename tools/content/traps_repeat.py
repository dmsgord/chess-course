# -*- coding: utf-8 -*-
"""Блок «Ловушки»: позиции из начала партии (ход ≤ 12), которые повторяются во многих задачах Lichess.
Повтор = одна и та же ловушка срабатывала в разных партиях. Ключ: позиция до ошибки соперника (FEN без счётчиков).
Пишет data/work/traps_repeat.json (топ-200 с примером задачи и тегом дебюта)."""
import collections, csv, io, json
import zstandard, chess

cnt = collections.Counter(); ex = {}
with open("data/puzzles/lichess_db_puzzle.csv.zst", "rb") as f:
    for d in csv.DictReader(io.TextIOWrapper(zstandard.ZstdDecompressor().stream_reader(f), encoding="utf-8")):
        if int(d["FEN"].split()[-1]) > 12:
            continue
        key = " ".join(d["FEN"].split()[:4])  # позиция до хода-ошибки соперника
        cnt[key] += 1
        r = int(d["Rating"])
        if key not in ex or abs(r - 1500) < abs(ex[key]["rating"] - 1500):
            ex[key] = {"id": d["PuzzleId"], "fen": d["FEN"], "moves": d["Moves"].split(), "rating": r,
                       "themes": d["Themes"].split(), "tags": d["OpeningTags"].split(), "plays": int(d["NbPlays"])}
top = []
for k, n in cnt.most_common(200):
    e = ex[k]; b = chess.Board(e["fen"])
    e["count"] = n; e["san"] = b.variation_san([chess.Move.from_uci(m) for m in e["moves"]])
    top.append(e)
json.dump(top, open("data/work/traps_repeat.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for e in top[:70]:
    print(e["count"], e["rating"], (e["tags"] or ["-"])[-1], "|", e["fen"], "|", e["san"])
