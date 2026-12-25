"""Позиции из партий базы Lichess (row[1], до ошибки) с висячими пешками c+d соперника (рядом на одной горизонтали,
на линиях b и e его пешек нет). Лучший ход Stockfish (depth 14) не взятие фигуры и не шах, запас над вторым >=70 cp,
оценка от -50 до +250, материал равный (+-1). Результат: data/work/hanging_db.json."""
import sys, csv, json, chess, chess.engine
V = {1: 1, 2: 3, 3: 3, 4: 5, 5: 9, 6: 0}
def mat(b): return sum(V[p.piece_type] * (1 if p.color == b.turn else -1) for p in b.piece_map().values())
def hanging(b, c):
    P = b.pieces(chess.PAWN, c)
    files = lambda f: [s for s in P if chess.square_file(s) == f]
    for f in (2, 3):  # c+d или d+e
        a, d = files(f), files(f + 1)
        if len(a) == 1 and len(d) == 1 and chess.square_rank(a[0]) == chess.square_rank(d[0]) \
           and not files(f - 1) and not files(f + 2) and not b.pieces(chess.PAWN, not c) & (chess.BB_FILES[f] | chess.BB_FILES[f + 1]):
            return [chess.square_name(a[0]), chess.square_name(d[0])]
    return None
e = chess.engine.SimpleEngine.popen_uci("/opt/homebrew/bin/stockfish")
out = []; seen = 0
for row in csv.reader(sys.stdin):
    try: r = int(row[3]); pl = int(row[6])
    except: continue
    if not (1200 <= r <= 2100 and pl >= 100): continue
    b = chess.Board(row[1])
    if len(b.piece_map()) < 14 or b.is_check() or abs(mat(b)) > 1: continue
    hp = hanging(b, not b.turn); mine = hanging(b, b.turn)
    if not hp and not mine: continue
    seen += 1
    info = e.analyse(b, chess.engine.Limit(depth=14), multipv=2)
    if len(info) < 2: continue
    m0 = info[0]["pv"][0]
    if b.gives_check(m0) or (b.is_capture(m0) and b.piece_type_at(m0.to_square) not in (None, chess.PAWN)): continue
    s0 = info[0]["score"].pov(b.turn).score(mate_score=10000); s1 = info[1]["score"].pov(b.turn).score(mate_score=10000)
    if s0 - s1 < 70 or not (-50 <= s0 <= 250): continue
    out.append(dict(id=row[0], fen=b.fen(), best=b.san(m0), uci=m0.uci(), cp=s0, margin=s0 - s1, opp_hanging=hp, my_hanging=mine,
                    pv=b.variation_san(info[0]["pv"][:8]), rating=r))
    print(len(out), seen, row[0], b.san(m0), hp, mine, s0, s0 - s1, flush=True)
    json.dump(out, open("data/work/hanging_db.json", "w"), indent=1)
    if len(out) >= 40: break
e.quit()
