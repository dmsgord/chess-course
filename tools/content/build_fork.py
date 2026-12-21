# -*- coding: utf-8 -*-
"""Урок 6 «Вилка» (схема v2). Позиции Lichess (тема fork), проверены verify.py. Тексты объяснений собираются
из доски: какие фигуры атакует вилочная фигура после хода и что в итоге забрано по линии решения."""
import json
import sys

import chess

sys.path.insert(0, "tools/content")
from puzzles import select  # noqa: E402
from verify import Verifier  # noqa: E402

ACC = {1: "пешку", 2: "коня", 3: "слона", 4: "ладью", 5: "ферзя", 6: "короля"}
NOM = {1: "Пешка", 2: "Конь", 3: "Слон", 4: "Ладья", 5: "Ферзь", 6: "Король"}
GEN = {2: "конём", 3: "слоном", 4: "ладьёй", 5: "ферзём", 1: "пешкой", 6: "королём"}
VAL = {1: 1, 2: 3, 3: 3, 4: 5, 5: 9, 6: 100}


def fork_facts(fen, line):
    """Первый ход создаёт вилку: фигура атакует ≥2 ценные цели. Возвращает текстовые факты или None."""
    b = chess.Board(fen)
    me = b.turn
    m = chess.Move.from_uci(line[0])
    piece = b.piece_at(m.from_square).piece_type
    b.push(m)
    targets = []
    for sq in b.attacks(m.to_square):
        t = b.piece_at(sq)
        if t and t.color != me and (t.piece_type == 6 or VAL[t.piece_type] > VAL[piece] or not b.attackers(not me, sq)):
            targets.append((VAL[t.piece_type], sq, t.piece_type))
    if len(targets) < 2:
        return None
    targets.sort(reverse=True)
    # что забрано по линии решения
    bb = chess.Board(fen)
    won = []
    for i, u in enumerate(line):
        mv = chess.Move.from_uci(u)
        cap = bb.piece_at(mv.to_square)
        if i % 2 == 0 and cap:
            won.append(cap.piece_type)
        bb.push(mv)
    names = [f"{ACC[t]} {chess.square_name(s)}" for _, s, t in targets[:2]]
    return {"piece": piece, "to": chess.square_name(m.to_square), "names": names, "won": won,
            "check": b.is_check(), "san": chess.Board(fen).variation_san([chess.Move.from_uci(x) for x in line])}


def pick(rating, n, knight_only=False, used=()):
    res = []
    V = Verifier(depth=18)
    for p in select("fork", rating=rating, n=60, max_line=4):
        if p["id"] in used:
            continue
        f = fork_facts(p["fen"], p["line"])
        if not f or (knight_only and f["piece"] != 2) or not f["won"]:
            continue
        if not V.is_unique(p["fen"], p["line"][0]):
            continue
        acc = V.accepted_moves(p["fen"], p["line"])
        res.append({**p, "facts": f, "accepted": acc})
        if len(res) >= n:
            break
    V.close()
    return res


easy = pick((1000, 1300), 3, knight_only=True)
used = {p["id"] for p in easy}
mid = pick((1300, 1550), 2, used=used)
used |= {p["id"] for p in mid}
hard = pick((1550, 1800), 2, knight_only=True, used=used)
used |= {p["id"] for p in hard}
first = pick((900, 1150), 1, knight_only=True, used=used)[0]

items = []
for n, p in enumerate(easy + mid + hard, 1):
    f = p["facts"]
    side = "Белые" if p["fen"].split()[1] == "w" else "Чёрные"
    won = ", ".join(ACC[w] for w in f["won"])
    expl = (f"{NOM[f['piece']]} встаёт на {f['to']}{' с шахом' if f['check'] else ''} и бьёт сразу {f['names'][0]} и {f['names'][1]}. "
            f("От шаха надо уходить, и вторая цель достаётся тебе. " if f["check"] else "Одно соперник спасёт, второе — нет. ") + f"Решение: {f['san']}; забрано: {won}.")
    wrong = ["Ход защищает твою фигуру", "Ход ставит мат"] if not f["check"] else ["Ход ставит мат", "Ход разменивает фигуры"]
    items.append({
        "id": f"L06:{n}", "fen": p["fen"], "theme": "fork", "purpose": f"вилка {GEN[f['piece']]}, уровень ≈{p['rating']}",
        "source": "lichess", "sourceRef": p["id"], "line": p["line"], "accepted": p["accepted"],
        "prompt": f"{side} могут выиграть материал вилкой. Найди как.",
        "hint": "Найди поле, откуда твоя фигура бьёт сразу две фигуры соперника." if f["piece"] != 2 else "Проверь поля своих коней: откуда конь бьёт две фигуры сразу?",
        "explanation": expl,
        "why": {"options": [f"{NOM[f['piece']]} нападает сразу на две фигуры", *wrong], "correct": 0},
    })
ff = first["facts"]
L = {
    "id": "L06", "number": 6, "block": "B", "title": "Вилка",
    "goal": "Видеть поле, с которого твоя фигура бьёт сразу две фигуры соперника, — и находить вилки конём, которые глаз пропускает.",
    "why": "Вилка — самый частый тактический удар. Конём ученик бьёт подарки хуже всего (урок 5).",
    "tryFirst": {"fen": first["fen"], "accepted": first["accepted"][0],
                 "prompt": ("Белые" if first["fen"].split()[1] == "w" else "Чёрные") + " могут выиграть материал. Найди как.",
                 "reveal": f"Конь встаёт на {ff['to']}{' с шахом' if ff['check'] else ''} и бьёт сразу {ff['names'][0]} и {ff['names'][1]}. "
                           "Обе спасти нельзя. Это вилка — об этом урок."},
    "idea": ("**Вилка** — ход, после которого одна твоя фигура нападает сразу на две. Соперник спасает одну, вторую забираешь.\n\n"
             "Вилкой может ударить любая фигура, но чаще всех — конь: он бьёт фигуры, которые друг друга не прикрывают, и его удар трудно заметить.\n\n"
             "Лучшие цели для вилки: король (шах нельзя проигнорировать), ферзь, ладьи и незащищённые фигуры. "
             "Если одна из целей — король, вилка почти всегда выигрывает материал.\n\n"
             "Как искать: найди две фигуры соперника, которые стоят «неудобно» — без защиты или дороже твоей. Потом спроси, есть ли поле, откуда твоя фигура бьёт обе."),
    "altIdea": ("Вилка — как два звонка одновременно: ответить можно только на один.\n\n"
                "Для коня есть приём: две фигуры соперника на полях одного цвета, через клетку от одного и того же поля другого цвета — "
                "это поле и есть место для вилки."),
    "rule": "Видишь две фигуры соперника без защиты или дороже твоей — проверь, нет ли поля, откуда их бьёт одна твоя фигура.",
    "illustrations": [
        {"fen": "r3k3/8/8/1N6/8/8/8/4K3 w - - 0 1", "arrows": [["b5", "c7", "green"], ["c7", "e8", "red"], ["c7", "a8", "red"]],
         "caption": "Конь b5 прыгает на c7 с шахом и бьёт ладью a8. Король уходит — конь забирает ладью."},
        {"fen": "r3k3/8/8/8/2N5/8/8/4K3 w - - 0 1", "arrows": [],
         "caption": "**Похоже, но не то.** Те же король и ладья, но конь на c4: за один ход до c7 ему не допрыгнуть. Вилка — это поле, куда фигура успевает за ход."},
    ],
    "practice": items,
    "drills": [],
}
json.dump(L, open("public/lessons/L06.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
I = json.load(open("public/lessons/index.json", encoding="utf-8"))
for e in I:
    if e["id"] == "L06":
        e["available"] = True
json.dump(I, open("public/lessons/index.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for it in items:
    print(it["id"], it["sourceRef"], it["explanation"][:110])
print("tryFirst", first["id"], L["tryFirst"]["reveal"][:100])
