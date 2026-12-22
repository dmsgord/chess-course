"""Задачи урока L34 (номер 31) «Активные и пассивные фигуры»: позиции из партий базы Lichess (до ошибки), лучший ход тихий ход
самой пассивной фигуры (mine_worst_piece.py → data/work/worst_db.json). Проверка verify.py depth 20 → data/work/l34_items.json."""
import json, sys, chess, chess.engine
sys.path.insert(0, "tools/content")
from verify import Verifier
V = Verifier(depth=20)
d = {x["id"]: x for x in json.load(open("data/work/worst_db.json"))}
e = chess.engine.SimpleEngine.popen_uci("/opt/homebrew/bin/stockfish")
out = {}
for k in "1qJHm 4eHch 1Tjjb 3PKrQ".split():
    x = d[k]; acc = V.accepted_moves(x["fen"], [x["uci"]])
    b = chess.Board(x["fen"]); info = e.analyse(b, chess.engine.Limit(depth=20), multipv=3)
    pvs = [(i["score"].pov(b.turn).score(mate_score=10000), b.variation_san(i["pv"][:10])) for i in info]
    out[k] = {"fen": x["fen"], "line": [x["uci"]], "accepted": acc, "pvs": pvs}
    print(k, acc, pvs, flush=True)
e.quit()
json.dump(out, open("data/work/l34_items.json", "w"), indent=1, ensure_ascii=False)
