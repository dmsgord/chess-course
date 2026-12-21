"""Прогоняет партии ученика через Stockfish и сохраняет оценку каждого хода.

Запуск: .venv/bin/python tools/analyze_games.py data/games.pgn data/moves.jsonl
"""
import json
from pathlib import Path
import math
import sys
from concurrent.futures import ProcessPoolExecutor

import chess
import chess.engine
import chess.pgn

# ник на Lichess — в data/player.txt (не в git)
PLAYER = open(Path(__file__).resolve().parent.parent / "data/player.txt").read().strip()
DEPTH = 12
PIECE_VALUES = {chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3, chess.ROOK: 5, chess.QUEEN: 9}


def win_prob(cp):
    """Шанс на победу (0..100) по формуле Lichess, cp — с точки зрения ходящего."""
    return 50 + 50 * (2 / (1 + math.exp(-0.00368208 * cp)) - 1)


def score_cp(info, pov):
    return info["score"].pov(pov).score(mate_score=10000)


def phase(board, ply):
    material = sum(
        len(board.pieces(p, c)) * v
        for p, v in PIECE_VALUES.items() if p != chess.PAWN
        for c in (chess.WHITE, chess.BLACK)
    )
    if ply <= 24:
        return "opening"
    if material <= 26:
        return "endgame"
    return "middlegame"


def analyze(game_text):
    import io
    game = chess.pgn.read_game(io.StringIO(game_text))
    h = game.headers
    color = chess.WHITE if h["White"].lower() == PLAYER else chess.BLACK
    engine = chess.engine.SimpleEngine.popen_uci("stockfish")
    engine.configure({"Threads": 1, "Hash": 64})
    out = []
    board = game.board()
    limit = chess.engine.Limit(depth=DEPTH)
    info = engine.analyse(board, limit)
    for ply, move in enumerate(game.mainline_moves(), start=1):
        mover = board.turn
        before = score_cp(info, mover)
        best = info.get("pv", [None])[0]
        fen = board.fen()
        san = board.san(move)
        best_san = board.san(best) if best else None
        is_capture = board.is_capture(move)
        board.push(move)
        if board.is_game_over():
            after = 10000 if board.is_checkmate() else 0
            info = None
        else:
            info = engine.analyse(board, limit)
            after = score_cp(info, mover)
        out.append({
            "game": h["GameId"], "date": h.get("UTCDate", ""), "ply": ply,
            "me": mover == color, "color": "white" if mover else "black",
            "phase": phase(chess.Board(fen), ply), "fen": fen,
            "played": san, "best": best_san, "capture": is_capture,
            "cp_before": before, "cp_after": after,
            "wp_drop": round(win_prob(before) - win_prob(after), 1),
        })
        if info is None:
            break
    engine.quit()
    return {
        "game": h["GameId"], "date": h.get("UTCDate", ""), "color": "white" if color else "black",
        "result": h["Result"], "my_elo": h["WhiteElo" if color else "BlackElo"],
        "opp_elo": h["BlackElo" if color else "WhiteElo"], "termination": h.get("Termination", ""),
        "opening": h.get("Opening", ""), "eco": h.get("ECO", ""), "moves": out,
    }


def split_games(path):
    with open(path) as f:
        text = f.read()
    parts = text.split('[Event "')
    return ['[Event "' + p for p in parts if p.strip()]


if __name__ == "__main__":
    src, dst = sys.argv[1], sys.argv[2]
    games = split_games(src)
    with ProcessPoolExecutor(max_workers=6) as pool, open(dst, "w") as f:
        for i, res in enumerate(pool.map(analyze, games), start=1):
            f.write(json.dumps(res, ensure_ascii=False) + "\n")
            if i % 25 == 0:
                print(f"{i}/{len(games)}", flush=True)
    print("done")
