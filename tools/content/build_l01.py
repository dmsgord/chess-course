# -*- coding: utf-8 -*-
"""Урок 1 «Входной тест»: по 2 позиции Lichess (≈1500 и ≈1700) на каждую тему, которую можно проверить одной задачей.
Каждая позиция проверена Stockfish (единственность первого хода, принятые ходы). Пишет public/lessons/L01.json."""
import json
import sys

sys.path.insert(0, "tools/content")
from puzzles import select  # noqa: E402
from verify import Verifier  # noqa: E402

# ключ темы в приложении: (тема Lichess, номер урока, название по-русски, доп. фильтр)
THEMES = [
    ("hanging", "hangingPiece", 2, "висячая фигура", lambda p: len(p["line"]) <= 3),
    ("fork", "fork", 6, "вилка", None),
    ("pin", "pin", 7, "связка", None),
    ("skewer", "skewer", 8, "рентген", None),
    ("discovered", "discoveredAttack", 9, "открытое нападение", None),
    ("deflection", "deflection", 10, "отвлечение", None),
    ("removal", "capturingDefender", 11, "уничтожение защиты", None),
    ("intermezzo", "intermezzo", 12, "промежуточный ход", None),
    ("mate", "mateIn2", 13, "мат в 2 хода", None),
    ("attack", "kingsideAttack", 34, "атака на короля", None),
    ("calculation", "long", 15, "счёт вариантов", lambda p: len(p["line"]) >= 5),
    ("endgame", "endgame", 38, "эндшпиль", lambda p: "mate" not in p["themes"]),
]
BANDS = [((1450, 1600), "≈1500"), ((1650, 1800), "≈1700")]

V = Verifier(depth=18)
items, used = [], set()
for key, lt, lesson, ru, extra in THEMES:
    for band, label in BANDS:
        for p in select(lt, rating=band, n=12, max_line=7, extra=extra):
            if p["id"] in used:
                continue
            if not V.is_unique(p["fen"], p["line"][0]):
                continue
            acc = V.accepted_moves(p["fen"], p["line"])
            if not acc:
                continue
            used.add(p["id"])
            items.append({
                "id": f"L01:{len(items) + 1}", "fen": p["fen"], "theme": key,
                "purpose": f"проверка: {ru}, уровень {label}", "source": "lichess", "sourceRef": p["id"],
                "line": p["line"], "accepted": acc,
                "hint": f"Тема позиции — {ru}.",
                "explanation": f"Тема: {ru}. Подробно — в уроке {lesson}.",
            })
            print(key, label, p["id"], p["rating"], flush=True)
            break
        else:
            print("НЕ НАЙДЕНО", key, label, flush=True)
V.close()

L = {
    "id": "L01", "number": 1, "block": "0", "kind": "test", "title": "Входной тест",
    "why": "Тест показывает, какие темы у тебя уже работают, а какие нет. Результат заполнит карту навыков на главной. Порядок уроков от него не меняется.",
    "idea": "",
    "illustrations": [],
    "practice": items,
    "drills": [],
}
json.dump(L, open("public/lessons/L01.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("позиций:", len(items))
