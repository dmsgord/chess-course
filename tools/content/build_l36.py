"""Задачи урока L36 (номер 33) «Слабые поля и форпосты»: позиции из партий базы Lichess (до ошибки), где лучший ход
тихий ход коня на форпост (mine_outposts.py → data/work/outpost_db.json). Проверка verify.py depth 20 → data/work/l36_items.json."""
import json, sys, chess, chess.engine
sys.path.insert(0, "tools/content")
from verify import Verifier
V = Verifier(depth=20)
d = {x["id"]: x for x in json.load(open("data/work/outpost_db.json"))}
e = chess.engine.SimpleEngine.popen_uci("/opt/homebrew/bin/stockfish")
out = {}
for k in "7WjW3 9ZdrL ChIsk 4qnXM AVJT1 0dY88".split():
    x = d[k]; acc = V.accepted_moves(x["fen"], [x["uci"]])
    b = chess.Board(x["fen"]); info = e.analyse(b, chess.engine.Limit(depth=20), multipv=3)
    pvs = [(i["score"].pov(b.turn).score(mate_score=10000), b.variation_san(i["pv"][:10])) for i in info]
    out[k] = {"fen": x["fen"], "line": [x["uci"]], "accepted": acc, "pvs": pvs}
    print(k, acc, pvs, flush=True)
e.quit()
json.dump(out, open("data/work/l36_items.json", "w"), indent=1, ensure_ascii=False)
