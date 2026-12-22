"""Задачи урока «Открытые линии и ладья на 7-й»: data/work/r7_open.json (ладья врывается на 7-ю/2-ю по открытой линии).
Проверка verify.py depth 20, результат data/work/l37_items.json."""
import json, sys, chess
sys.path.insert(0, "tools/content")
from verify import Verifier
V = Verifier(depth=20)
d = {x["id"]: x for x in json.load(open("data/work/r7_open.json"))}
out = {}
for pid in "zbsTr aupOi QaCea 1Emeh KeitE FDwqM".split():
    x = d[pid]; mv = x["moves"].split(); b = chess.Board(x["fen"]); b.push_uci(mv[0])
    line = mv[1:]
    acc = V.accepted_moves(b.fen(), line)
    uniq = V.is_unique(b.fen(), line[0])
    out[pid] = {"fen": b.fen(), "blunder": mv[0], "line": line, "accepted": acc, "unique": uniq}
    print(pid, acc, uniq, flush=True)
json.dump(out, open("data/work/l37_items.json", "w"), indent=1)
