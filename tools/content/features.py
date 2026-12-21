"""Простые признаки хода, чтобы раскладывать позиции по подзадачам урока."""
from __future__ import annotations

import chess

VAL = {chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3, chess.ROOK: 5, chess.QUEEN: 9, chess.KING: 0}
NAME = {chess.PAWN: "пешка", chess.KNIGHT: "конь", chess.BISHOP: "слон", chess.ROOK: "ладья", chess.QUEEN: "ферзь", chess.KING: "король"}
NAME_ACC = {chess.PAWN: "пешку", chess.KNIGHT: "коня", chess.BISHOP: "слона", chess.ROOK: "ладью", chess.QUEEN: "ферзя", chess.KING: "короля"}


def capture_features(fen: str, uci: str) -> dict | None:
    b = chess.Board(fen)
    m = chess.Move.from_uci(uci)
    if not b.is_capture(m) or b.is_en_passant(m):
        return None
    mover = b.piece_at(m.from_square)
    target = b.piece_at(m.to_square)
    them = not b.turn
    defenders = len(b.attackers(them, m.to_square))
    attackers = len(b.attackers(b.turn, m.to_square))
    return {
        "mover": mover.piece_type,
        "target": target.piece_type,
        "gain": VAL[target.piece_type],
        "defended": defenders > 0,
        "defenders": defenders,
        "attackers": attackers,
        "cheaper_takes": VAL[mover.piece_type] < VAL[target.piece_type],
        "check": b.gives_check(m),
    }


def hanging_pieces(fen: str, color: chess.Color) -> list[tuple[str, int]]:
    """Фигуры цвета color, которые атакованы и не защищены (или защищены меньше, чем атакованы)."""
    b = chess.Board(fen)
    out = []
    for sq, p in b.piece_map().items():
        if p.color != color or p.piece_type == chess.KING:
            continue
        att = b.attackers(not color, sq)
        if not att:
            continue
        dfn = b.attackers(color, sq)
        cheapest = min(VAL[b.piece_at(a).piece_type] for a in att)
        if not dfn or cheapest < VAL[p.piece_type]:
            out.append((chess.square_name(sq), p.piece_type))
    return out
