"""Сверка утверждений в текстах урока с доской.

Ловит фразы вида «X защищает Y», «Y без защиты», «X бьёт/видит/нападает на Y».
Проверка нестрогая: утверждение считается верным, если оно верно хотя бы в одной позиции
линии (до хода, после любого хода решения). Всё, что не подтвердилось, печатается для ручной проверки.

Запуск: .venv/bin/python tools/content/check_claims.py public/lessons/L02.json
"""
from __future__ import annotations

import json
import re
import sys

import chess

SQ = re.compile(r"\b([a-h][1-8])\b")
NEG = re.compile(r"(никем не защищ|никто не защищ|не защищ|без защиты|нечем защит|некому защит|остал\w* без защиты)")
DEF = re.compile(r"защищ")
ATT = re.compile(r"(бьёт|бьют|видит|нападает|нападал|смотрит)")


def boards(fen: str, line: list[str]) -> list[chess.Board]:
    b = chess.Board(fen)
    out = [b.copy()]
    for mv in line:
        try:
            b.push_uci(mv)
        except ValueError:
            break
        out.append(b.copy())
    return out


def sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?:;—])\s+", text.replace("**", "")) if s.strip()]


def check_sentence(s: str, bs: list[chess.Board]) -> str | None:
    sqs = [chess.parse_square(x) for x in SQ.findall(s)]
    if len(sqs) == 0:
        return None
    if NEG.search(s):
        # хотя бы одна упомянутая фигура в какой-то позиции без защиты
        for b in bs:
            for q in sqs:
                p = b.piece_at(q)
                if p and not b.attackers(p.color, q):
                    return None
        return "нет позиции, где упомянутая фигура без защиты"
    if DEF.search(s) and len(sqs) >= 2:
        for b in bs:
            for x in sqs:
                for y in sqs:
                    px, py = b.piece_at(x), b.piece_at(y)
                    if x != y and px and py and px.color == py.color and y in b.attacks(x):
                        return None
        return "ни одна пара «защитник → фигура» не подтверждается"
    if ATT.search(s) and len(sqs) >= 2:
        for b in bs:
            for x in sqs:
                for y in sqs:
                    px = b.piece_at(x)
                    if x != y and px and y in b.attacks(x):
                        return None
        return "ни одна пара «кто бьёт → куда» не подтверждается"
    return None


def check_lesson(path: str) -> list[str]:
    L = json.load(open(path))
    problems = []
    for il in L.get("illustrations", []):
        bs = boards(il["fen"], [])
        for s in sentences(il["caption"]):
            r = check_sentence(s, bs)
            if r:
                problems.append(f"иллюстрация: «{s}» — {r}")
    for it in L.get("practice", []):
        bs = boards(it["fen"], it["line"])
        # позиция до хода ученика в партии: для текстов про «уйдёт/ушёл» достаточно линии
        for field in ("hint", "explanation", "prompt"):
            for s in sentences(it.get(field, "") or ""):
                r = check_sentence(s, bs)
                if r:
                    problems.append(f"{it['id']} {field}: «{s}» — {r}")
    return problems


if __name__ == "__main__":
    bad = 0
    for p in sys.argv[1:]:
        for line in check_lesson(p):
            print(line)
            bad += 1
    print(f"замечаний: {bad}")
