"""Проверка позиций урока Stockfish: какие ходы принимать.

Правило (spec): ход принимается, если он не хуже лучшего на 0.3 пешки (30 cp)
и оставляет позицию в том же классе: выигрыш (>= +200), ничья (-70..+70) или прочее.
"""
from __future__ import annotations

import chess
import chess.engine

WIN, DRAW_LO, DRAW_HI, TOL = 200, -70, 70, 30
MATE = 100000


def outcome_class(cp: int) -> str:
    if cp >= WIN:
        return "win"
    if DRAW_LO <= cp <= DRAW_HI:
        return "draw"
    return "other"


def _cp(score: chess.engine.PovScore, pov: chess.Color) -> int:
    return score.pov(pov).score(mate_score=MATE)


class Verifier:
    def __init__(self, depth: int = 20, multipv: int = 8):
        self.engine = chess.engine.SimpleEngine.popen_uci("stockfish")
        self.engine.configure({"Threads": 4, "Hash": 256})
        self.depth = depth
        self.multipv = multipv

    def close(self):
        self.engine.quit()

    def evaluate(self, fen: str) -> int:
        b = chess.Board(fen)
        info = self.engine.analyse(b, chess.engine.Limit(depth=self.depth))
        return _cp(info["score"], b.turn)

    def candidates(self, fen: str) -> list[tuple[str, int]]:
        """Лучшие ходы с оценкой с точки зрения ходящего."""
        b = chess.Board(fen)
        infos = self.engine.analyse(b, chess.engine.Limit(depth=self.depth), multipv=min(self.multipv, b.legal_moves.count()))
        return [(i["pv"][0].uci(), _cp(i["score"], b.turn)) for i in infos if i.get("pv")]

    def accepted_for(self, fen: str, main: str) -> tuple[list[str], int]:
        """Все принятые ходы в позиции (главный — первым) и оценка главного хода."""
        cands = self.candidates(fen)
        scores = dict(cands)
        if main not in scores:
            b = chess.Board(fen)
            b.push_uci(main)
            info = self.engine.analyse(b, chess.engine.Limit(depth=self.depth))
            scores[main] = -_cp(info["score"], b.turn)
        best = max(scores.values())
        main_cp = scores[main]
        acc = [main]
        for mv, cp in cands:
            if mv == main:
                continue
            if cp >= best - TOL and outcome_class(cp) == outcome_class(main_cp):
                acc.append(mv)
        return acc, main_cp

    def accepted_moves(self, fen: str, line: list[str]) -> list[list[str]]:
        b = chess.Board(fen)
        out = []
        for i, mv in enumerate(line):
            if i % 2 == 0:
                acc, _ = self.accepted_for(b.fen(), mv)
                out.append(acc)
            b.push_uci(mv)
        return out

    def is_unique(self, fen: str, main: str, margin: int = 150) -> bool:
        """Главный ход заметно лучше второго — у позиции одно решение."""
        cands = self.candidates(fen)
        if not cands or cands[0][0] != main:
            return False
        if len(cands) == 1:
            return True
        a, b = cands[0][1], cands[1][1]
        return a - b >= margin or (outcome_class(a) != outcome_class(b))
