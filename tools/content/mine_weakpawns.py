"""Позиции из партий базы Lichess (row[1], до ошибки), где у соперника отсталая пешка на полуоткрытой линии или сдвоенные пешки,
а лучший ход Stockfish (depth 14) тихий (не взятие фигуры, не шах) и после него фигура бьёт эту пешку. Запас над вторым ≥70 cp,
оценка от −50 до +250. Результат: data/work/weakpawn_db.json."""
import sys, csv, json, chess, chess.engine

def pawns(b, c, f): return [s for s in b.pieces(chess.PAWN, c) if chess.square_file(s) == f]
def kind(b, c, s):
    f = chess.square_file(s); r = chess.square_rank(s)
    nb = [p for g in (f - 1, f + 1) if 0 <= g < 8 for p in pawns(b, c, g)]
    if len(pawns(b, c, f)) >= 2: return "doubled"
    if nb and all((chess.square_rank(p) > r) if c else (chess.square_rank(p) < r) for p in nb) and not pawns(b, not c, f):
        return "backward"
    return None

e = chess.engine.SimpleEngine.popen_uci("/opt/homebrew/bin/stockfish")
out = []; seen = 0
for row in csv.reader(sys.stdin):
    try: r = int(row[3]); pl = int(row[6])
    except: continue
    if not (1200 <= r <= 2000 and pl >= 150): continue
    b = chess.Board(row[1])
    if len(b.piece_map()) < 16 or b.is_check(): continue
    opp = not b.turn
    targets = {s: kind(b, opp, s) for s in b.pieces(chess.PAWN, opp)}
    targets = {s: k for s, k in targets.items() if k}
    if not targets: continue
    seen += 1
    info = e.analyse(b, chess.engine.Limit(depth=14), multipv=2)
    if len(info) < 2: continue
    m0 = info[0]["pv"][0]
    if b.gives_check(m0) or b.piece_type_at(m0.from_square) in (chess.PAWN, chess.KING): continue
    if b.is_capture(m0) and b.piece_type_at(m0.to_square) != chess.PAWN: continue
    s0 = info[0]["score"].pov(b.turn).score(mate_score=10000); s1 = info[1]["score"].pov(b.turn).score(mate_score=10000)
    if s0 - s1 < 70 or not (-50 <= s0 <= 250): continue
    bb = b.copy(); bb.push(m0)
    hit = [(chess.square_name(s), k) for s, k in targets.items() if s in bb.attacks(m0.to_square) or m0.to_square == s]
    if not hit: continue
    out.append(dict(id=row[0], fen=b.fen(), best=b.san(m0), uci=m0.uci(), cp=s0, margin=s0 - s1, hit=hit,
                    pv=b.variation_san(info[0]["pv"][:8]), rating=r))
    print(len(out), seen, row[0], b.san(m0), hit, s0, s0 - s1, flush=True)
    json.dump(out, open("data/work/weakpawn_db.json", "w"), indent=1)
    if len(out) >= 60: break
e.quit()
