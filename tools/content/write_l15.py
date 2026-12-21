# -*- coding: utf-8 -*-
"""Урок 15 «Ходы-кандидаты». Позиции: build_l15.py (data/work/l15.json). Объяснение собрано из опровержений движка:
для каждого другого шаха/взятия — первый ответ соперника и итог по оценке."""
import json

import chess

P = {p["id"]: p for p in json.load(open("data/work/l15.json", encoding="utf-8"))}


def verdict(cp, side):
    other = "чёрные" if side == "белые" else "белые"
    if cp <= -9000:
        return f"и дело идёт к мату — {other} выигрывают"
    if cp < -250:
        return f"и {side} остаются без материала"
    return "и выигрыша нет"


def expl(p):
    b = chess.Board(p["fen"])
    side = "белые" if b.turn else "чёрные"
    sol = b.san(chess.Move.from_uci(p["line"][0]))
    parts = [f"Шахов и взятий здесь {len(p['forcing'])}: {', '.join(p['forcing'])}. Работает {sol}: {p['san']}."]
    for k, (line, cp) in p["refut"].items():
        t = line.split()
        reply = t[0].split("...")[1] if "..." in t[0] else t[1]
        parts.append(f"{k}? — {reply}, {verdict(cp, side)}.")
    return " ".join(parts)


order = ["6GBpS", "XFzVF", "eHFhj", "Q54dg", "uTmQ8", "qDY4m"]
items = []
for n, k in enumerate(order, 1):
    p = P[k]
    b = chess.Board(p["fen"])
    side = "Белые" if b.turn else "Чёрные"
    items.append({"id": f"L15:{n}", "fen": p["fen"], "theme": "candidates", "purpose": f"выбор из {len(p['forcing'])} шахов и взятий, ≈{p['rating']}, {k}",
                  "source": "lichess", "sourceRef": k, "line": p["line"], "accepted": p["accepted"],
                  "prompt": f"{side} выигрывают. Здесь {len(p['forcing'])} шахов и взятий — работает один. Выпиши их в уме и проверь каждый.",
                  "hint": "Перечисли все шахи и взятия. Для каждого спроси: чем ответит соперник?",
                  "explanation": expl(p),
                  "why": {"options": ["После остальных шахов и взятий у соперника есть хороший ответ", "Этот ход просто самый агрессивный", "Остальные ходы зевают короля"], "correct": 0}})
f = P["5D1WZ"]
L = {
 "id": "L15", "number": 15, "block": "C", "title": "Ходы-кандидаты",
 "why": "На этом уровне чаще всего играют первый ход, пришедший в голову. Сильные игроки сначала составляют короткий список.",
 "goal": "Перед ходом в острой позиции выписывать в уме все шахи и взятия и проверять ответ соперника на каждый.",
 "tryFirst": {"fen": f["fen"], "accepted": f["accepted"][0], "prompt": "Чёрные выигрывают материал. Шахов и взятий здесь четыре — работает один.",
  "reveal": expl(f) + " Перебрать все шахи и взятия — об этом урок."},
 "idea": ("**Ходы-кандидаты** — короткий список ходов, которые стоит считать. Не один ход, не двадцать — два-четыре.\n\n"
          "С чего начинать список: **шахи, взятия, угрозы**. Это ходы, на которые соперник обязан отвечать, поэтому их легче всего посчитать до конца.\n\n"
          "Как работать со списком:\n"
          "1. Выпиши все шахи и взятия. Все, даже глупые на вид — так ты не пропустишь жертву.\n"
          "2. Для каждого найди лучший ответ соперника.\n"
          "3. Выбери ход, после которого лучший ответ соперника тебя устраивает.\n\n"
          "Нашёл хороший ход — глянь ещё один-два. Первый ход, который пришёл в голову, редко лучший. "
          "В спокойной позиции, где шахов и взятий нет, список строится из планов (урок 37)."),
 "altIdea": ("Представь меню в столовой. Не хватай первое блюдо — пробеги глазами всё, что есть. Шахи и взятия — это горячее, с него начинают.\n\n"
             "Каждый кандидат проверяешь одним вопросом: «А он что?»"),
 "rule": "В острой позиции: выпиши все шахи и взятия, на каждый спроси «а он что?», выбери лучший.",
 "illustrations": [],
 "practice": items, "drills": [],
}
json.dump(L, open("public/lessons/L15.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
I = json.load(open("public/lessons/index.json", encoding="utf-8"))
for e in I:
    if e["id"] == "L15":
        e["available"] = True
json.dump(I, open("public/lessons/index.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for it in items:
    print(it["explanation"]); print()
print(L["tryFirst"]["reveal"])
