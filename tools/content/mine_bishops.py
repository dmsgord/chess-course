"""Позиции из партий базы Lichess (row[1], до ошибки), где у одной из сторон плохой слон: не меньше трёх своих пешек
на полях цвета слона, из них хотя бы две заблокированы пешками соперника. Лучший ход Stockfish (depth 14) не взятие
фигуры и не шах, запас над вторым >=70 cp, оценка от -50 до +250, материал равный (+-1).
Метки: mybad_move (ходит сам плохой слон), trade (после хода мой слон бьёт чужого слона того же цвета или коня),
opp_bad (плохой слон у соперника). Результат: data/work/bishop_db.json."""
import sys, csv, json, chess, chess.engine
V = {1: 1, 2: 3, 3: 3, 4: 5, 5: 9, 6: 0}
def mat(b): return sum(V[p.piece_type] * (1 if p.color == b.turn else -1) for p in b.piece_map().values())
def sqcolor(s): return (chess.square_file(s) + chess.square_rank(s)) % 2
def bad_bishops(b, c):
    res = []
    for s in b.pieces(chess.BISHOP, c):
        own = [p for p in b.pieces(chess.PAWN, c) if sqcolor(p) == sqcolor(s)]
        blocked = [p for p in own if b.piece_at(p + (8 if c else -8)) == chess.Piece(chess.PAWN, not c)]
        if len(own) >= 3 and len(blocked) >= 2: res.append(s)
    return res
e = chess.engine.SimpleEngine.popen_uci("/opt/homebrew/bin/stockfish")
out = []; seen = 0
for row in csv.reader(sys.stdin):
    try: r = int(row[3]); pl = int(row[6])
    except: continue
    if not (1200 <= r <= 2100 and pl >= 100): continue
    b = chess.Board(row[1])
    if len(b.piece_map()) < 10 or b.is_check() or abs(mat(b)) > 1: continue
    mine, opp = bad_bishops(b, b.turn), bad_bishops(b, not b.turn)
    if not mine and not opp: continue
    seen += 1
    info = e.analyse(b, chess.engine.Limit(depth=14), multipv=2)
    if len(info) < 2: continue
    m0 = info[0]["pv"][0]
    if b.gives_check(m0) or (b.is_capture(m0) and b.piece_type_at(m0.to_square) not in (None, chess.PAWN)): continue
    s0 = info[0]["score"].pov(b.turn).score(mate_score=10000); s1 = info[1]["score"].pov(b.turn).score(mate_score=10000)
    if s0 - s1 < 70 or not (-50 <= s0 <= 250): continue
    tags = []
    if m0.from_square in mine: tags.append("mybad_move")
    bb = b.copy(); bb.push(m0)
    if b.piece_type_at(m0.from_square) == chess.BISHOP:
        for t in bb.attacks(m0.to_square):
            p = bb.piece_at(t)
            if p and p.color != b.turn and p.piece_type in (chess.BISHOP, chess.KNIGHT): tags.append("trade")
    if opp: tags.append("opp_bad")
    if mine and not tags: tags.append("mybad_other")
    out.append(dict(id=row[0], fen=b.fen(), best=b.san(m0), uci=m0.uci(), cp=s0, margin=s0 - s1, tags=tags,
                    pv=b.variation_san(info[0]["pv"][:8]), rating=r))
    print(len(out), seen, row[0], b.san(m0), tags, s0, s0 - s1, flush=True)
    json.dump(out, open("data/work/bishop_db.json", "w"), indent=1)
    if len(out) >= 80: break
e.quit()
