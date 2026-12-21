"""Сводка по разобранным партиям: где и как ученик теряет очки.

Запуск: .venv/bin/python tools/summarize.py data/moves.jsonl
"""
import json
import sys
from collections import Counter, defaultdict

BLUNDER, MISTAKE = 30, 15

games = [json.loads(l) for l in open(sys.argv[1])]
print(f"Партий: {len(games)}  период: {min(g['date'] for g in games)} — {max(g['date'] for g in games)}")


def score(g):
    r = g["result"]
    if r == "1/2-1/2":
        return 0.5
    return 1.0 if (r == "1-0") == (g["color"] == "white") else 0.0


for c in ("white", "black"):
    gs = [g for g in games if g["color"] == c]
    print(f"{c}: {len(gs)} партий, очки {sum(map(score, gs)) / len(gs):.0%}")

# Рейтинг по кварталам
by_month = defaultdict(list)
for g in games:
    by_month[g["date"][:7]].append(int(g["my_elo"]))
print("\nРейтинг по месяцам (средний):")
for m in sorted(by_month):
    v = by_month[m]
    print(f"  {m}: {sum(v) // len(v)}  ({len(v)} партий)")

# Как заканчиваются проигрыши
losses = [g for g in games if score(g) == 0]
print(f"\nПроигрышей {len(losses)}, по времени: {sum(g['termination'] == 'Time forfeit' for g in losses)}")

# Ошибки по фазам на 100 ходов
my_moves = [m for g in games for m in g["moves"] if m["me"]]
per_phase = Counter(m["phase"] for m in my_moves)
bl = Counter(m["phase"] for m in my_moves if m["wp_drop"] >= BLUNDER)
mi = Counter(m["phase"] for m in my_moves if MISTAKE <= m["wp_drop"] < BLUNDER)
print("\nОшибки на 100 своих ходов (зевок ≥30% шанса, ошибка 15–30%):")
for p in ("opening", "middlegame", "endgame"):
    n = per_phase[p] or 1
    print(f"  {p:10s} ходов {per_phase[p]:5d}  зевков {100 * bl[p] / n:4.1f}  ошибок {100 * mi[p] / n:4.1f}")

# Первые зевки: на каком ходу партии
first = []
for g in games:
    for m in g["moves"]:
        if m["me"] and m["wp_drop"] >= BLUNDER:
            first.append((m["ply"] + 1) // 2)
            break
print(f"\nПартий с хотя бы одним зевком: {len(first)} из {len(games)}; медиана первого зевка: ход {sorted(first)[len(first) // 2]}")

# Упущенные подарки: соперник зевнул, а ученик не наказал
missed = punished = 0
for g in games:
    mv = g["moves"]
    for i in range(len(mv) - 1):
        if not mv[i]["me"] and mv[i]["wp_drop"] >= BLUNDER and mv[i + 1]["me"]:
            if mv[i + 1]["wp_drop"] >= MISTAKE:
                missed += 1
            else:
                punished += 1
print(f"Зевков соперника: {missed + punished}, наказал {punished}, упустил {missed}")

# Слил выигранную партию
thrown = sum(
    1 for g in games if score(g) < 1 and any(m["me"] and m["cp_after"] >= 300 for m in g["moves"])
)
print(f"Не выиграл партию, где был +3 и больше: {thrown}")

# Какого рода зевки: был ли лучший ход взятием/шахом (упущенная тактика)
tactical = sum(
    1 for m in my_moves if m["wp_drop"] >= BLUNDER and m["best"] and ("x" in m["best"] or "+" in m["best"])
)
print(f"Зевков, где лучший ход был взятием или шахом: {tactical} из {sum(bl.values())}")

# Дебюты: первые 2 хода
op = defaultdict(list)
for g in games:
    key = " ".join(m["played"] for m in g["moves"][:4])
    op[(g["color"], key)].append(score(g))
print("\nЧастые начала (первые 2 хода), очки:")
for (c, k), v in sorted(op.items(), key=lambda x: -len(x[1]))[:12]:
    print(f"  {c:5s} {k:28s} {len(v):3d} партий  {sum(v) / len(v):.0%}")

# Оценка после дебюта (ход 12) с точки зрения ученика
evals = []
for g in games:
    mv = [m for m in g["moves"] if m["ply"] == 24]
    if mv:
        m = mv[0]
        cp = m["cp_after"] if m["me"] else -m["cp_after"]
        evals.append(cp)
evals.sort()
print(f"\nОценка после 12-го хода (медиана): {evals[len(evals) // 2] / 100:+.1f} пешки; "
      f"хуже −1.5: {sum(e <= -150 for e in evals)} партий, лучше +1.5: {sum(e >= 150 for e in evals)}")
