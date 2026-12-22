"""Ищет в позициях из партий базы Lichess (позиция ДО ошибки, row[1]) тихий лучший ход коня на форпост.
Форпост: поле на половине соперника, защищено своей пешкой, ни одна пешка соперника не может его атаковать.
Отбор: лучший ход Stockfish (depth 14) = ход на форпост, не взятие и не шах, лучше второго на ≥70 cp, оценка от −50 до +250.
Результат: data/work/outpost_db.json."""
import sys, csv, json, random, chess, chess.engine
random.seed(1)

def outpost(b, sq, color):
    r = chess.square_rank(sq); f = chess.square_file(sq)
    if (color and r < 4) or (not color and r > 3): return False
    if not any(b.piece_type_at(s) == chess.PAWN and b.color_at(s) == color for s in b.attackers(color, sq)): return False
    for s in b.pieces(chess.PAWN, not color):
        ff = chess.square_file(s); rr = chess.square_rank(s)
        if abs(ff - f) == 1 and ((rr > r) if color else (rr < r)): return False
    return True

e = chess.engine.SimpleEngine.popen_uci("/opt/homebrew/bin/stockfish")
out = []; seen = 0
for row in csv.reader(sys.stdin):
    try: r = int(row[3]); pl = int(row[6])
    except: continue
    if not (1300 <= r <= 1900 and pl >= 300) or "opening" in row[7]: continue
    b = chess.Board(row[1])
    if len(b.piece_map()) < 16: continue
    cand = [m for m in b.legal_moves if b.piece_type_at(m.from_square) == chess.KNIGHT and not b.is_capture(m)
            and not b.gives_check(m) and outpost(b, m.to_square, b.turn)]
    if not cand or random.random() > 0.35: continue
    seen += 1
    info = e.analyse(b, chess.engine.Limit(depth=14), multipv=2)
    if len(info) < 2: continue
    m0 = info[0]["pv"][0]
    if m0 not in cand: continue
    s0 = info[0]["score"].pov(b.turn).score(mate_score=10000); s1 = info[1]["score"].pov(b.turn).score(mate_score=10000)
    if s0 - s1 < 70 or not (-50 <= s0 <= 250): continue
    out.append(dict(id=row[0], fen=b.fen(), best=b.san(m0), uci=m0.uci(), cp=s0, margin=s0 - s1, pv=b.variation_san(info[0]["pv"][:8]), rating=r))
    print(len(out), seen, row[0], b.san(m0), s0, s0 - s1, flush=True)
    json.dump(out, open("data/work/outpost_db.json", "w"), indent=1)
    if len(out) >= 60 or seen >= 9000: break
e.quit()
