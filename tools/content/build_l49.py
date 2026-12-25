"""Задачи урока L49 (номер 46) «Время на часах»: свои быстрые грубые ошибки (data/work/fast_blunders.json из
tools/content/clock_stats.py: ход быстрее 10 с при остатке 5+ мин, потеря >=20% шансов). Проверка verify.py depth 20,
multipv 3 → data/work/l49_items.json. Аргумент: JSON {id: [fen, san]}."""
import json, sys, chess, chess.engine
sys.path.insert(0, "tools/content")
from verify import Verifier
V = Verifier(depth=20)
e = chess.engine.SimpleEngine.popen_uci("/opt/homebrew/bin/stockfish")
SEL = json.loads(sys.argv[1])
out = {}
for k, (fen, san) in SEL.items():
    b = chess.Board(fen); mv = b.parse_san(san).uci()
    acc = V.accepted_moves(fen, [mv])
    info = e.analyse(b, chess.engine.Limit(depth=20), multipv=3)
    pvs = [(str(i["score"].white()), b.variation_san(i["pv"][:10])) for i in info]
    out[k] = {"fen": fen, "line": [mv], "accepted": acc, "pvs": pvs}
    print(k, acc, pvs, flush=True)
e.quit(); V.close()
old = {}
try: old = json.load(open("data/work/l49_items.json"))
except Exception: pass
old.update(out)
json.dump(old, open("data/work/l49_items.json", "w"), indent=1, ensure_ascii=False)
