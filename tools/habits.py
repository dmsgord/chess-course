"""Системные привычки по ВСЕМ партиям (и выигранным, и проигранным — без ошибки выжившего).

Каждая цифра — доля от числа ситуаций, где привычка могла проявиться, а не от проигрышей.
Запуск: .venv/bin/python tools/habits.py data/moves.jsonl
"""
import json
import sys
from collections import defaultdict

import chess

sys.path.insert(0, "tools/content")
from features import VAL, hanging_pieces  # noqa: E402

G = [json.loads(l) for l in open(sys.argv[1])]


def score(g):
    r = g["result"]
    if r == "1/2-1/2":
        return 0.5
    return 1.0 if (r == "1-0") == (g["color"] == "white") else 0.0


def material(b, c):
    return sum(VAL[p.piece_type] * (1 if p.color == c else -1) for p in b.piece_map().values())


def pct(a, b):
    return f"{100 * a / b:.0f}% ({a}/{b})" if b else "—"


# 1. Ожидаемый результат по рейтингу против фактического
exp = sum(1 / (1 + 10 ** ((int(g["opp_elo"]) - int(g["my_elo"])) / 400)) for g in G)
act = sum(score(g) for g in G)
print(f"Очки: факт {act:.0f}, ожидание по рейтингу {exp:.0f} из {len(G)}")

# 2. Зевки в выигранных и проигранных партиях — одинаково ли часто
for name, sel in (("выигранные", lambda g: score(g) == 1), ("проигранные", lambda g: score(g) == 0)):
    gs = [g for g in G if sel(g)]
    mv = [m for g in gs for m in g["moves"] if m["me"]]
    opp = [m for g in gs for m in g["moves"] if not m["me"]]
    print(f"{name:11s}: мои зевки {100 * sum(m['wp_drop'] >= 30 for m in mv) / len(mv):.1f}/100 ходов, "
          f"зевки соперника {100 * sum(m['wp_drop'] >= 30 for m in opp) / len(opp):.1f}/100")

# 3. Дебютные привычки (первые 10 своих ходов)
castle_by = defaultdict(int)
pawn_moves = queen_moves = repeat_piece = undeveloped = 0
n_open = 0
for g in G:
    me = chess.WHITE if g["color"] == "white" else chess.BLACK
    b = chess.Board()
    moved_from = []
    my_count = 0
    castled_at = None
    for m in g["moves"]:
        mv = b.parse_san(m["played"])
        if m["me"]:
            my_count += 1
            p = b.piece_at(mv.from_square)
            if b.is_castling(mv) and castled_at is None:
                castled_at = my_count
            if my_count <= 10:
                if p.piece_type == chess.PAWN:
                    pawn_moves += 1
                if p.piece_type == chess.QUEEN:
                    queen_moves += 1
                if p.piece_type in (chess.KNIGHT, chess.BISHOP) and mv.from_square in moved_from:
                    repeat_piece += 1
            moved_from.append(mv.to_square)
        b.push(mv)
        if m["me"] and my_count == 10:
            back = chess.BB_RANK_1 if me == chess.WHITE else chess.BB_RANK_8
            undeveloped += len([s for s in b.pieces(chess.KNIGHT, me) | b.pieces(chess.BISHOP, me) if chess.BB_SQUARES[s] & back])
    n_open += 1
    key = "до 10 хода" if castled_at and castled_at <= 10 else "11–15" if castled_at and castled_at <= 15 else "позже/никогда"
    castle_by[key] += 1
print(f"\nДебют, на партию за 10 ходов: пешечных ходов {pawn_moves / n_open:.1f}, ходов ферзём {queen_moves / n_open:.1f}, "
      f"лёгкая фигура пошла второй раз {repeat_piece / n_open:.1f}, не развито лёгких к 10-му ходу {undeveloped / n_open:.1f}")
print("Рокировка:", dict(castle_by))

# 4. Реакция на угрозу: перед моим ходом моя фигура висит (статически)
threat = ignored = 0
gift = missed = 0
for g in G:
    for m in g["moves"]:
        if not m["me"]:
            continue
        b = chess.Board(m["fen"])
        me = b.turn
        if hanging_pieces(m["fen"], me):
            threat += 1
            if m["wp_drop"] >= 15:
                ignored += 1
        if hanging_pieces(m["fen"], not me):
            gift += 1
            if m["wp_drop"] >= 15:
                missed += 1
print(f"\nМоя фигура под ударом перед ходом: ошибся {pct(ignored, threat)}")
print(f"Фигура соперника под ударом перед моим ходом: упустил {pct(missed, gift)}")

# 5. Когда впереди по материалу (≥ +2): меняю ли фигуры, как этого хочет движок
def is_trade(b, mv):
    if not b.is_capture(mv) or b.is_en_passant(mv):
        return False
    t, s = b.piece_at(mv.to_square), b.piece_at(mv.from_square)
    return t.piece_type != chess.PAWN and VAL[t.piece_type] >= VAL[s.piece_type] and b.is_attacked_by(not b.turn, mv.to_square)

for label, cond in (("впереди ≥ +2", lambda d: d >= 2), ("поровну", lambda d: -1 <= d <= 1)):
    n = my_trade = eng_trade = 0
    drop = 0.0
    for g in G:
        for m in g["moves"]:
            if not m["me"] or m["phase"] == "opening":
                continue
            b = chess.Board(m["fen"])
            if not cond(material(b, b.turn)):
                continue
            n += 1
            my_trade += is_trade(b, b.parse_san(m["played"]))
            if m["best"]:
                eng_trade += is_trade(b, b.parse_san(m["best"]))
            drop += max(0, m["wp_drop"])
    print(f"{label:13s}: ходов {n}, мои размены {100 * my_trade / n:.1f}%, у движка {100 * eng_trade / n:.1f}%, средняя потеря шанса {drop / n:.1f}%/ход")

# 6. Плавная потеря (неточности 5–15%) против зевков, по фазам
print("\nНа 100 ходов: неточности (5–15%) / ошибки (15–30%) / зевки (≥30%)")
for ph in ("opening", "middlegame", "endgame"):
    mv = [m for g in G for m in g["moves"] if m["me"] and m["phase"] == ph]
    a = sum(5 <= m["wp_drop"] < 15 for m in mv)
    b_ = sum(15 <= m["wp_drop"] < 30 for m in mv)
    c = sum(m["wp_drop"] >= 30 for m in mv)
    print(f"  {ph:10s} {100 * a / len(mv):4.1f} / {100 * b_ / len(mv):4.1f} / {100 * c / len(mv):4.1f}")

# 7. Белые/чёрные с поправкой на рейтинг
for c in ("white", "black"):
    gs = [g for g in G if g["color"] == c]
    e = sum(1 / (1 + 10 ** ((int(g["opp_elo"]) - int(g["my_elo"])) / 400)) for g in gs)
    print(f"{c}: факт {sum(map(score, gs)):.0f}, ожидание {e:.0f} из {len(gs)}")
