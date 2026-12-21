"""Тексты урока несколькими моделями: черновики, слепое судейство, отзывы.

Шахматные факты моделям не доверяем: позиции и решения приходят из Stockfish/Lichess и
передаются в промпт как данные. Ник и сырые партии ученика в промпт не попадают.
"""
from __future__ import annotations

import concurrent.futures as cf
import json
from pathlib import Path
import random
import re
import subprocess

GPT = "opencode-go/gpt-6-luna"
GEMINI = "opencode-go/gemini-4-argon"
CHINESE = ["opencode-go/deepseek-v4-pro", "opencode-go/qwen4-max", "opencode-go/kimi-k3.1-pro"]
DRAFTERS = ["claude", GPT, GEMINI]
# ник ученика не уходит во внешние модели; сам ник — в data/player.txt (не в git)
FORBIDDEN = [open(Path(__file__).resolve().parents[2] / "data/player.txt").read().strip()]


def subprocess_runner(model: str, prompt: str) -> str:
    if model == "claude":
        cmd = ["claude", "-p", "--model", "claude-opus-5-5", prompt]
    else:
        cmd = ["opencode", "run", "-m", model, prompt]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=600, cwd="/private/tmp")
    if r.returncode != 0:
        raise RuntimeError(f"{model}: {r.stderr[-500:]}")
    return r.stdout.strip()


def ask(model: str, prompt: str, runner=subprocess_runner) -> str:
    for f in FORBIDDEN:
        if f.lower() in prompt.lower():
            raise ValueError("в промпте личные данные ученика")
    return runner(model, prompt)


def ask_many(models: list[str], prompt: str, runner=subprocess_runner) -> dict[str, str]:
    with cf.ThreadPoolExecutor(len(models)) as ex:
        futs = {m: ex.submit(ask, m, prompt, runner) for m in models}
        out = {}
        for m, f in futs.items():
            try:
                out[m] = f.result()
            except Exception as e:  # модель недоступна — продолжаем без неё
                out[m] = f"ОШИБКА: {e}"
        return out


def extract_json(text: str):
    m = re.search(r"```(?:json)?\s*(\{.*?\}|\[.*?\])\s*```", text, re.S)
    raw = m.group(1) if m else text[text.find("{"): text.rfind("}") + 1]
    return json.loads(raw)


def blind_judge(drafts: dict[str, str], judges: list[str], task: str, runner=subprocess_runner) -> dict:
    """Каждый судья ранжирует чужие черновики под буквами. Возвращает {модель: сумма мест} (меньше — лучше)."""
    totals = {m: 0 for m in drafts}
    reasons = []
    for j in judges:
        pool = [m for m in drafts if m != j and not drafts[m].startswith("ОШИБКА")]
        random.shuffle(pool)
        letters = {chr(65 + i): m for i, m in enumerate(pool)}
        body = "\n\n".join(f"=== Вариант {k} ===\n{drafts[m]}" for k, m in letters.items())
        prompt = (
            f"{task}\n\nНиже варианты текста. Оцени их строго по критериям: шахматная точность; понятность для "
            "взрослого любителя с рейтингом 1500; нет воды и нет пропусков, без которых непонятно; ни одного "
            "штампа и пустой фразы; одна главная мысль; живой русский язык.\n\n"
            f"{body}\n\nОтветь JSON: {{\"ranking\": [буквы от лучшего к худшему], \"why\": \"2-3 предложения\", "
            "\"best_bits\": \"что стоит взять из проигравших вариантов\"}}"
        )
        for attempt in range(2):
            try:
                res = extract_json(ask(j, prompt, runner))
                for place, letter in enumerate(res["ranking"]):
                    totals[letters[letter]] += place
                reasons.append({"judge": j, **res, "letters": letters})
                break
            except Exception:
                if attempt == 1:
                    reasons.append({"judge": j, "error": True})
    return {"totals": totals, "reasons": reasons}
