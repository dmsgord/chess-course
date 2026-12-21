# -*- coding: utf-8 -*-
"""Блок «Ловушки»: какие дебютные ловушки реально случаются. Задачи Lichess с темой opening,
ход ≤ 15, рейтинг 1200–1900. Считает по вариантам (OpeningTags), сохраняет примеры.
Пишет data/work/traps_scan.json."""
import collections, csv, io, json
import zstandard

cnt = collections.Counter(); ex = collections.defaultdict(list)
with open("data/puzzles/lichess_db_puzzle.csv.zst", "rb") as f:
    r = csv.DictReader(io.TextIOWrapper(zstandard.ZstdDecompressor().stream_reader(f), encoding="utf-8"))
    for d in r:
        th = d["Themes"].split()
        if "opening" not in th or not d["OpeningTags"]:
            continue
        rt = int(d["Rating"])
        if not (1200 <= rt <= 1900) or int(d["Popularity"]) < 80 or int(d["NbPlays"]) < 300:
            continue
        if int(d["FEN"].split()[-1]) > 15:
            continue
        tags = d["OpeningTags"].split()
        key = tags[-1]
        cnt[key] += 1
        if len(ex[key]) < 25:
            ex[key].append({"id": d["PuzzleId"], "fen": d["FEN"], "moves": d["Moves"].split(), "rating": rt,
                            "themes": th, "tags": tags, "plays": int(d["NbPlays"])})
top = cnt.most_common(150)
json.dump({"top": top, "ex": {k: ex[k] for k, _ in top}}, open("data/work/traps_scan.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for k, n in top[:80]:
    print(n, k)
