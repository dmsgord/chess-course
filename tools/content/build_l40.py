"""Задачи урока L40 «Проходная пешка» (номер 37). База: data/work/pp_db.json (темы advancedPawn/promotion, рейтинг 1150–1750),
свои партии: data/work/pp_own.json (лучший ход был ходом проходной, сыграно другое, потеря ≥10% шансов).
Проверка verify.py depth 20 → data/work/l40_items.json."""
import json, sys, chess
sys.path.insert(0, "tools/content")
from verify import Verifier
V = Verifier(depth=20)
db = {x["id"]: x for x in json.load(open("data/work/pp_db.json"))}
own = {g: (fen, pl) for g, fen, pl, *_ in json.load(open("data/work/pp_own.json"))}
OWN_LINES = {"pldhBUCa": ["f6f7", "g8f8", "e6e7", "e8e7", "e1e7"], "BVxaBynf": ["d5d6", "e5d6", "c6d6"], "JYrgT3w8": ["f3f2", "g1h2", "f2f1q"]}
out = {}
for pid in ["sB8S3", "9OVqg", "gjRzl"]:
    x = db[pid]; acc = V.accepted_moves(x["fen"], x["line"])
    out[pid] = {"fen": x["fen"], "blunder": x["blunder"], "line": x["line"], "accepted": acc, "unique": V.is_unique(x["fen"], x["line"][0])}
    print(pid, acc, out[pid]["unique"], flush=True)
for g, line in OWN_LINES.items():
    fen, pl = own[g]; b = chess.Board(fen)
    for u in line: b.push_uci(u)  # проверка легальности линии
    acc = V.accepted_moves(fen, line)
    out[g] = {"fen": fen, "played": pl, "line": line, "accepted": acc, "unique": V.is_unique(fen, line[0])}
    print(g, acc, out[g]["unique"], flush=True)
json.dump(out, open("data/work/l40_items.json", "w"), indent=1)
