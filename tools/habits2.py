"""Привычки миттельшпиля: средняя потеря по типу хода и связь дебютных привычек с оценкой.
Все партии; потеря считается от числа ходов этого типа."""
import json, sys
from collections import defaultdict
import chess
sys.path.insert(0, "tools/content")
from features import VAL
G = [json.loads(l) for l in open(sys.argv[1])]

cat = defaultdict(lambda: [0, 0.0, 0, 0])  # n, сумма потерь, ошибок>=15, сколько раз движок выбрал такой ход
def kind(b, mv, castled_side):
    p = b.piece_at(mv.from_square); me = b.turn
    out = []
    if b.gives_check(mv): out.append("шах")
    if b.is_capture(mv): out.append("взятие")
    if p.piece_type == chess.PAWN and not b.is_capture(mv):
        f = chess.square_file(mv.from_square)
        if castled_side == "K" and f >= 5: out.append("пешка перед своим королём (рокировка O-O)")
        elif castled_side == "Q" and f <= 2: out.append("пешка перед своим королём (O-O-O)")
        else: out.append("ход пешкой")
    if p.piece_type == chess.QUEEN and not b.is_capture(mv): out.append("тихий ход ферзём")
    if p.piece_type == chess.KING and not b.is_castling(mv): out.append("ход королём")
    if p.piece_type in (chess.KNIGHT, chess.BISHOP, chess.ROOK) and not b.is_capture(mv) and not b.gives_check(mv):
        r_from, r_to = chess.square_rank(mv.from_square), chess.square_rank(mv.to_square)
        back = (r_to < r_from) if me == chess.WHITE else (r_to > r_from)
        out.append("отступление фигурой" if back else "тихий ход фигурой")
    return out or ["прочее"]

drift_castle = {"рокировка была": [0, 0.0], "король в центре": [0, 0.0]}
for g in G:
    b = chess.Board(); castled = None; mycount = 0
    for m in g["moves"]:
        mv = b.parse_san(m["played"])
        if m["me"]:
            mycount += 1
            if b.is_castling(mv) and castled is None:
                castled = "K" if chess.square_file(mv.to_square) == 6 else "Q"
            if m["phase"] == "middlegame":
                for k in kind(b, mv, castled):
                    c = cat[k]; c[0] += 1; c[1] += max(0, m["wp_drop"]); c[2] += m["wp_drop"] >= 15
                if m["best"]:
                    for k in kind(b, b.parse_san(m["best"]), castled):
                        cat[k][3] += 1
            if 12 <= mycount <= 25:
                key = "рокировка была" if castled else "король в центре"
                drift_castle[key][0] += 1; drift_castle[key][1] += max(0, m["wp_drop"])
        b.push(mv)

print("Миттельшпиль: тип хода | доля моих ходов | средняя потеря шанса | ошибок ≥15% на 100 | как часто такой ход выбирает движок")
tot = sum(v[0] for k, v in cat.items())
etot = sum(v[3] for v in cat.values())
for k, (n, s, e, eng) in sorted(cat.items(), key=lambda x: -x[1][1] / max(1, x[1][0])):
    if n < 40: continue
    print(f"  {k:42s} {100*n/tot:5.1f}%  {s/n:5.2f}%  {100*e/n:5.1f}  движок {100*eng/etot:5.1f}%")
print("\nХоды 12–25, средняя потеря шанса за ход:")
for k, (n, s) in drift_castle.items(): print(f"  {k}: {s/n:.2f}% ({n} ходов)")
