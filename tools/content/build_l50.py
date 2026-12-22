"""Задачи урока L50 (номер 47) «Как получить разряд»: свои упущенные ничьи (data/work/missed_draws.json:
материала меньше на 3+, лучший ход держит ≈0, сыгранный проигрывает). Проверка verify.py depth 20 → data/work/l50_items.json."""
import json, sys, chess
sys.path.insert(0, "tools/content")
from verify import Verifier
V = Verifier(depth=20)
D = {(g, ply): fen for g, ply, fen, *_ in json.load(open("data/work/missed_draws.json"))}
SEL = {"jDYKohoK": (79, ["Rgg7"]), "QVLwj77R": (72, ["Qf5+", "Kh4", "Qf2+", "Kh3", "Qf3+"]),
       "Uj9QL5Al": (88, ["Qh4+", "Kg1", "Qd4+", "Kf1", "Qxa1+"]), "tFwiDZt6": (80, ["Qf4+", "Kg1", "Qc1+", "Kf2", "Qd2+"])}
out = {}
for g, (ply, sans) in SEL.items():
    fen = D[(g, ply)]; b = chess.Board(fen); line = []
    for s in sans: m = b.parse_san(s); line.append(m.uci()); b.push(m)
    acc = V.accepted_moves(fen, line)
    out[g] = {"fen": fen, "line": line, "accepted": acc}
    print(g, acc, flush=True)
json.dump(out, open("data/work/l50_items.json", "w"), indent=1)
