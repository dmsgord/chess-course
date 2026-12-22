"""Задачи урока L38 (номер 35) «Изолированная пешка»: позиции из партий базы Lichess (до ошибки) с изолированной пешкой d4/d5
(mine_iqp.py → data/work/iqp_db.json). Проверка verify.py depth 20 → data/work/l38_items.json."""
import json, sys, chess, chess.engine
sys.path.insert(0, "tools/content")
from verify import Verifier
V = Verifier(depth=20)
d = {x["id"]: x for x in json.load(open("data/work/iqp_db.json"))}
e = chess.engine.SimpleEngine.popen_uci("/opt/homebrew/bin/stockfish")
out = {}
for k in "0p25j 0Kcsx 0kLFo 0IIDj".split():
    x = d[k]; acc = V.accepted_moves(x["fen"], [x["uci"]])
    b = chess.Board(x["fen"]); info = e.analyse(b, chess.engine.Limit(depth=20), multipv=3)
    pvs = [(i["score"].pov(b.turn).score(mate_score=10000), b.variation_san(i["pv"][:10])) for i in info]
    out[k] = {"fen": x["fen"], "line": [x["uci"]], "accepted": acc, "pvs": pvs}
    print(k, acc, pvs, flush=True)
b = chess.Board(d["0p25j"]["fen"]); b.push_san("Ncd4"); b.push_san("Ra6"); out["drill"] = b.fen()
print("drill", b.fen(), e.analyse(b, chess.engine.Limit(depth=20))["score"].white())
e.quit()
json.dump(out, open("data/work/l38_items.json", "w"), indent=1, ensure_ascii=False)
# Свои партии (data/moves.jsonl): позиции с изолированной d-пешкой, где сыгранный ход потерял ≥8% шансов.
OWN = {"KfR2N3Q3": ("r3r1k1/1b3ppp/p4qn1/1pbp4/8/P1P1N1BP/1PBQ1PP1/4RRK1 b - - 0 21", "d5d4", "Bxe3"),
       "6z2eRfqj": ("r1br2k1/1p2bppp/pq2p3/4N3/P2P4/8/BP1Q1PPP/R4RK1 b - - 0 19", "d8d4", "f6")}
out2 = json.load(open("data/work/l38_items.json"))
for k, (fen, mv, played) in OWN.items():
    out2[k] = {"fen": fen, "line": [mv], "accepted": V.accepted_moves(fen, [mv]), "played": played}
    print(k, out2[k]["accepted"], flush=True)
json.dump(out2, open("data/work/l38_items.json", "w"), indent=1, ensure_ascii=False)
