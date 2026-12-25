"""Задачи урока L39 (номер 36) «Сдвоенные, отсталые, висячие пешки»: позиции из партий базы Lichess (до ошибки),
где лучший ход тихий и бьёт по слабой пешке (mine_weakpawns.py, mine_hanging.py). Проверка verify.py depth 20,
multipv 3 для объяснений → data/work/l39_items.json."""
import json, sys, chess, chess.engine
sys.path.insert(0, "tools/content")
from verify import Verifier
V = Verifier(depth=20)
e = chess.engine.SimpleEngine.popen_uci("/opt/homebrew/bin/stockfish")
SEL = {
    "0wgbo": ("8/1p3p2/p2p2k1/P1pP4/2Pb1P2/2N5/1P4K1/8 w - - 1 38", "Ne4"),
    "0Lqf2": ("2kr3r/Qpp2p1p/2q1b1p1/8/2P5/2P1B3/P4PPP/3RR1K1 b - - 2 21", "Qa6"),
    "0GN8H": ("r1bq1rk1/5pbp/p2p2pn/1pn5/3pP3/P2B1NBP/1PQN1PP1/2R1R1K1 w - - 3 18", "Nb3"),
    "0L9PG": ("1k1rr3/p2q1ppp/Qpp5/3n1p2/2P5/P2P1B2/1R3PPP/5RK1 b - - 0 25", "Nf4"),
}
SEL.update(json.loads(sys.argv[1]) if len(sys.argv) > 1 else {})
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
try: old = json.load(open("data/work/l39_items.json"))
except Exception: pass
old.update(out)
json.dump(old, open("data/work/l39_items.json", "w"), indent=1, ensure_ascii=False)
