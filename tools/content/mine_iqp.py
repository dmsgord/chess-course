"""Позиции с изолированной пешкой d4 (у белых) или d5 (у чёрных) из партий базы Lichess (row[1], до ошибки), ≥20 фигур и пешек.
Stockfish depth 14: лучший ход не шах, запас над вторым ≥60 cp, оценка от −60 до +250. Метка: чья пешка и что делает лучший ход.
Результат: data/work/iqp_db.json."""
import sys, csv, json, chess, chess.engine

def files(b, c): return {chess.square_file(s) for s in b.pieces(chess.PAWN, c)}
def iqp_side(b):
    for c, sq in ((chess.WHITE, chess.D4), (chess.BLACK, chess.D5)):
        if b.piece_type_at(sq) == chess.PAWN and b.color_at(sq) == c:
            f = files(b, c)
            if 2 not in f and 4 not in f and 3 not in files(b, not c) and len(b.pieces(chess.PAWN, c) & chess.BB_FILE_D) == 1:
                return c, sq
    return None

e = chess.engine.SimpleEngine.popen_uci("/opt/homebrew/bin/stockfish")
out = []; seen = 0
for row in csv.reader(sys.stdin):
    try: r = int(row[3]); pl = int(row[6])
    except: continue
    if not (1200 <= r <= 2000 and pl >= 150): continue
    b = chess.Board(row[1])
    if len(b.piece_map()) < 20 or b.is_check(): continue
    t = iqp_side(b)
    if not t: continue
    seen += 1
    info = e.analyse(b, chess.engine.Limit(depth=14), multipv=2)
    if len(info) < 2: continue
    m0 = info[0]["pv"][0]
    if b.gives_check(m0): continue
    s0 = info[0]["score"].pov(b.turn).score(mate_score=10000); s1 = info[1]["score"].pov(b.turn).score(mate_score=10000)
    if s0 - s1 < 60 or not (-60 <= s0 <= 250): continue
    owner, sq = t
    tag = ("own" if owner == b.turn else "opp") + ":" + ("push" if m0.from_square == sq else "capture" if b.is_capture(m0) else "piece")
    out.append(dict(id=row[0], fen=b.fen(), best=b.san(m0), uci=m0.uci(), cp=s0, margin=s0 - s1, tag=tag,
                    pv=b.variation_san(info[0]["pv"][:8]), rating=r))
    print(len(out), seen, row[0], tag, b.san(m0), s0, s0 - s1, flush=True)
    json.dump(out, open("data/work/iqp_db.json", "w"), indent=1)
    if len(out) >= 80: break
e.quit()
