# -*- coding: utf-8 -*-
"""Урок 7 «Связка» (схема v2). Позиции Lichess (тема pin), проверены verify.py.
Объяснение собирается из доски: после первого хода python-chess находит связанную фигуру соперника
(board.pin) и фигуру за ней. Каждое объяснение затем сверяется с линией решения вручную."""
import json
import sys

import chess

sys.path.insert(0, "tools/content")
from puzzles import select  # noqa: E402
from verify import Verifier  # noqa: E402

ACC = {1: "пешку", 2: "коня", 3: "слона", 4: "ладью", 5: "ферзя", 6: "короля"}
NOM = {1: "пешка", 2: "конь", 3: "слон", 4: "ладья", 5: "ферзь", 6: "король"}
VAL = {1: 1, 2: 3, 3: 3, 4: 5, 5: 9, 6: 100}


def pin_facts(fen, line):
    """Ищет связку после первого хода (создана им) или до него (используется им)."""
    b0 = chess.Board(fen)
    me = b0.turn
    m = chess.Move.from_uci(line[0])
    b1 = b0.copy(); b1.push(m)
    for when, b in (("после", b1), ("до", b0)):
        for sq, pc in b.piece_map().items():
            if pc.color == me or pc.piece_type == 6:
                continue
            if b.is_pinned(not me, sq):
                ray = b.pin(not me, sq)
                king = b.king(not me)
                # пиннер: своя фигура на луче, которая бьёт связанную (SquareSet идёт по возрастанию, первый — не всегда тот)
                attacker = next((s for s in ray if b.piece_at(s) and b.piece_at(s).color == me and sq in b.attacks(s)), None)
                if attacker is None:
                    continue
                # связка должна работать в решении: связанная фигура «бьёт» поле первого хода, но взять не может,
                # или её забирают по линии решения
                taken = any(chess.Move.from_uci(u).to_square == sq for u in line[::2])
                if not (m.to_square in chess.Board(fen).attacks(sq) or taken):
                    continue
                return {"when": when, "pinned": (pc.piece_type, chess.square_name(sq)),
                        "behind": ("король", chess.square_name(king)),
                        "by": (b.piece_at(attacker).piece_type, chess.square_name(attacker)),
                        "san": b0.variation_san([chess.Move.from_uci(x) for x in line])}
    return None


def pick(rating, n, used):
    res = []
    V = Verifier(depth=18)
    for p in select("pin", rating=rating, n=80, max_line=4):
        if p["id"] in used:
            continue
        f = pin_facts(p["fen"], p["line"])
        if not f:
            continue
        if not V.is_unique(p["fen"], p["line"][0]):
            continue
        res.append({**p, "facts": f, "accepted": V.accepted_moves(p["fen"], p["line"])})
        used.add(p["id"])
        if len(res) >= n:
            break
    V.close()
    return res


used = set(json.load(open('data/work/l01_ids.json')) if False else [])
used |= {'WS3dO','ym03V','Q4oDR','ZkDCE','jjMxg','8Q57I','9eXvi','o2Vqv'}
first = pick((900, 1150), 1, used)[0]
items_raw = pick((1100, 1350), 3, used) + pick((1350, 1600), 2, used) + pick((1600, 1800), 2, used)
out = {"first": first, "items": items_raw}
json.dump(out, open("data/work/l07_pins.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for p in [first] + items_raw:
    f = p["facts"]
    print(p["id"], p["rating"], f["san"], "| связка", f["when"], "хода:", NOM[f["by"][0]], f["by"][1], "→", NOM[f["pinned"][0]], f["pinned"][1], "→ король", f["behind"][1])
