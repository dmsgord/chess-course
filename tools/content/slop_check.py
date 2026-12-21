# -*- coding: utf-8 -*-
"""Проверка всех текстов курса по эссе ВП:ПРГЕН (полный текст: content/wiki-ai-signs-ru.md).
По каждому разделу эссе — свои шаблоны. Печатает находки по урокам и общий итог. Код возврата 1, если есть находки.
python slop_check.py [--list]"""
import glob
import json
import re
import sys

TEXT_KEYS = {"idea", "altIdea", "rule", "goal", "why", "caption", "explanation", "hint", "prompt", "reveal", "text", "brief", "title"}

# раздел эссе → регулярные выражения (по словам-маркерам и описаниям из статьи)
CHECKS = {
    "Длинные тире": [r"—"],
    "Символизм и важность": [r"служит напоминани", r"является напоминани", r"играет (важн|значительн|ключев)\w* роль", r"ключев\w+ (момент|роль)",
                             r"поворотн\w+ момент", r"подчёркива\w+ (важность|значимость)", r"неизгладим"],
    "Поверхностный анализ (неодушевлённое подлежащее + глагол)": [r"\b(обеспечива|подчёркива|демонстриру|отража|способству|содейству)\w*"],
    "Рекламный язык": [r"\b(богат|ярк|разнообразн|уникальн|потрясающ|вековое|комплексн)\w*"],
    "Дидактические оговорки": [r"(важно|критично|необходимо|стоит) (отметить|учесть|запомнить|подчеркнуть)", r"обратите внимание"],
    "Итоги и выводы": [r"\b(вкратце|в заключение|в целом|подводя итог|таким образом)\b"],
    "Проблемы и перспективы": [r"несмотря на (это|эти)", r"перспектив"],
    "Имитация диалога": [r"\b(конечно|безусловно)\b[,!]", r"надеюсь, (это )?помо", r"отличный вопрос"],
    "Обтекаемые формулировки": [r"по словам экспертов", r"(многие|некоторые) (эксперты|тренеры|считают|критики)", r"исследования показывают"],
    "Параллелизмы": [r"не только\b.*\bно и\b", r"не просто\b", r"\bэто не\b[^.]*,\s*это\b", r"не про\b[^.]*,\s*(а )?про\b"],
    "Крайности (от … до …)": [r"\bот [а-яё]+\w* до [а-яё]+"],
    "Жирный шрифт": [r"\*\*[^*]+\*\*"],
    "Казённые слова": [r"\bпосвящ[её]н", r"\bявляется\b", r"\bданн(ый|ая|ое|ые) (урок|позиц)", r"\bосуществля"],
}
# правило трёх: три однородных слова через запятую с «и» или три коротких фразы подряд
CHESS_WORDS = r"(ферз|ладь|ладей|слон|кон[ьеия]|пешк|корол|шах|взяти|угроз|рокировк|фигур)"
TRIPLE = re.compile(r"\b([а-яё]{4,}), ([а-яё]{4,}) и ([а-яё]{4,})\b", re.I)


def strings(node, path=()):
    if isinstance(node, dict):
        for k, v in node.items():
            if isinstance(v, str) and k in TEXT_KEYS:
                yield path + (k,), v
            elif k == "options" and isinstance(v, list):
                for i, o in enumerate(v):
                    yield path + (k, i), o
            else:
                yield from strings(v, path + (k,))
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from strings(v, path + (i,))


def check_text(s):
    hits = []
    for name, pats in CHECKS.items():
        for p in pats:
            for m in re.finditer(p, s, re.I):
                hits.append((name, s[max(0, m.start() - 40): m.end() + 40].replace("\n", " ")))
    for m in TRIPLE.finditer(s):
        if all(re.match(CHESS_WORDS, w, re.I) for w in m.groups()):
            continue  # «ферзь, ладья и слон», «шахи, взятия и угрозы» — перечисление фактов
        hits.append(("Правило трёх (проверить глазами)", s[max(0, m.start() - 20): m.end() + 20].replace("\n", " ")))
    return hits


def main():
    files = sorted(glob.glob("public/lessons/*.json"))
    total = {}
    show = "--list" in sys.argv
    for f in files:
        data = json.load(open(f, encoding="utf-8"))
        hits = [(p, h) for p, s in strings(data) for h in check_text(s)]
        if hits:
            print(f"\n{f.split('/')[-1]}: {len(hits)}")
            for p, (name, ctx) in hits:
                total[name] = total.get(name, 0) + 1
                if show:
                    print(f"  [{name}] {'/'.join(map(str, p))}: …{ctx}…")
    print("\nИТОГО по разделам эссе:")
    for k in list(CHECKS) + ["Правило трёх (проверить глазами)"]:
        print(f"  {k}: {total.get(k, 0)}")
    hard = {k: v for k, v in total.items() if not k.startswith("Правило трёх")}
    return 1 if hard else 0  # тройки — только на глаз, остальное блокирует выкладку


if __name__ == "__main__":
    sys.exit(main())
