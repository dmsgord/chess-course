# -*- coding: utf-8 -*-
"""Урок 41: позиции «король и пешка против короля», где ровно один ход сохраняет результат.
Пешка белых на e/d, ранг 2–5. Сторона: белые (выиграть) или чёрные (удержать ничью). Пишет data/work/kpk.json."""
import itertools, json, random
import chess, chess.engine

eng = chess.engine.SimpleEngine.popen_uci("/opt/homebrew/bin/stockfish"); eng.configure({"Threads": 2})
L = chess.engine.Limit(depth=14, time=0.3)
cls = lambda cp: "win" if cp > 500 else "draw" if abs(cp) < 50 else "lose"
random.seed(7)
out = {"white": [], "black": []}
sqs = [chess.square(f, r) for f in range(2, 6) for r in range(1, 7)]
cands = []
for p in [chess.E2, chess.E3, chess.E4, chess.D3, chess.D4]:
    for wk in sqs:
        for bk in sqs:
            if len({p, wk, bk}) < 3 or chess.square_distance(wk, bk) < 2: continue
            if chess.square_rank(wk) < chess.square_rank(p) - 1 or chess.square_rank(bk) <= chess.square_rank(p): continue
            for turn in (chess.WHITE, chess.BLACK):
                b = chess.Board(None); b.set_piece_at(p, chess.Piece(chess.PAWN, chess.WHITE))
                b.set_piece_at(wk, chess.Piece(chess.KING, chess.WHITE)); b.set_piece_at(bk, chess.Piece(chess.KING, chess.BLACK))
                b.turn = turn
                if b.is_valid() and not b.is_check(): cands.append(b)
random.shuffle(cands)
for b in cands[:500]:
    res = {}
    for m in b.legal_moves:
        b.push(m); s = eng.analyse(b, L)["score"].pov(not b.turn).score(mate_score=10000); b.pop(); res[m] = s
    good = "win" if b.turn == chess.WHITE else "draw"
    ok = [m for m, s in res.items() if cls(s) == good]
    if len(ok) == 1 and len(res) >= 4:
        side = "white" if b.turn else "black"
        if len(out[side]) < 8:
            out[side].append({"fen": b.fen(), "move": ok[0].uci(), "san": b.san(ok[0])}); print(side, b.fen(), b.san(ok[0]), flush=True)
    if len(out["white"]) >= 8 and len(out["black"]) >= 8: break
eng.quit()
json.dump(out, open("data/work/kpk.json", "w"), indent=1)
