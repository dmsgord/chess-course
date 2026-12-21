# -*- coding: utf-8 -*-
"""Чистка текстов уроков по ВП:ПРГЕН (content/wiki-ai-signs-ru.md). Модель-помощник переписывает только пунктуацию и обороты;
скрипт-сторож принимает правку, только если ходы/поля/числа те же и в том же порядке, слов изменено мало, тире почти нет.
Непрошедшие строки пишутся в data/work/antislop_manual.json для ручной правки."""
import glob
import json
import re
import sys

sys.path.insert(0, "tools/content")
from models import ask, extract_json  # noqa: E402

MODEL = sys.argv[1] if len(sys.argv) > 1 else "opencode-go/gpt-6-luna"
TEXT_KEYS = {"idea", "altIdea", "rule", "goal", "why", "caption", "explanation", "hint", "prompt", "reveal", "text", "brief"}
RULES = """Ты редактор русского текста. Перепиши каждую строку так, чтобы убрать признаки сгенерированного текста по эссе Википедии «Признаки сгенерированности текста».
Строго:
- Длинное тире (—) убрать почти везде: заменить запятой, двоеточием, точкой или переставить слова. Оставить тире можно только между подлежащим и сказуемым-существительным в определении («Вилка — ход, после которого…»), не больше одного на строку.
- Убрать «не только… но и», «не просто X, а Y», «это не X, это Y»; тройки однородных там, где хватает одного-двух; лишний жирный (**…**), кроме названия термина в определении.
- Не трогать шахматную запись (Qxf7#, Nf6+, e4, h7, O-O), числа, номера уроков, переносы строк \\n и нумерацию списков.
- Не добавлять новых мыслей, слов-связок вроде «таким образом», «важно отметить». Смысл и факты не менять. Тон простой, разговорный, на «ты».
Верни только JSON: {"out": [строки в том же порядке]}."""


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


def setp(node, path, val):
    for p in path[:-1]:
        node = node[p]
    node[path[-1]] = val


NOTE = re.compile(r"\b(?:[KQRBN]?[a-h]?[1-8]?x?[a-h][1-8](?:=[QRBN])?[+#]?|O-O(?:-O)?|[0-9]+)\b")
WORD = re.compile(r"[А-Яа-яЁё]+")


def ok(old, new):
    if NOTE.findall(old) != NOTE.findall(new):
        return "ходы/числа"
    if old.count("\n") != new.count("\n"):
        return "переносы"
    if new.count("—") > (1 if "—" in old else 0) and new.count("—") > 0:
        return "тире"
    a, b = WORD.findall(old.lower()), WORD.findall(new.lower())
    sa, sb = set(a), set(b)
    if len(sb - sa) > max(3, len(sa) // 8) or len(sa - sb) > max(4, len(sa) // 6):
        return "слова"
    return None


files = sorted(glob.glob("public/lessons/L*.json")) + ["public/lessons/rules.json"]
manual = []
stat = {"всего": 0, "принято": 0, "без тире-оборотов": 0}
for f in files:
    data = json.load(open(f, encoding="utf-8"))
    todo = [(p, s) for p, s in strings(data) if "—" in s or re.search(r"не только|не просто|\*\*", s)]
    stat["всего"] += len(todo)
    for k in range(0, len(todo), 25):
        chunk = todo[k:k + 25]
        prompt = RULES + "\n\nСтроки:\n" + json.dumps({"in": [s for _, s in chunk]}, ensure_ascii=False)
        try:
            outs = extract_json(ask(MODEL, prompt))["out"]
        except Exception as e:
            outs = [None] * len(chunk)
            print("сбой модели", f, e, flush=True)
        for (p, old), new in zip(chunk, outs + [None] * (len(chunk) - len(outs))):
            why = "нет ответа" if not isinstance(new, str) else ok(old, new)
            if why:
                manual.append({"file": f, "path": list(p), "old": old, "new": new, "why": why})
            else:
                setp(data, p, new); stat["принято"] += 1
    json.dump(data, open(f, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f, "строк", len(todo), flush=True)
json.dump(manual, open("data/work/antislop_manual.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(stat, "на ручную:", len(manual))
