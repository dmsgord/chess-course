"""Ищет в позициях из партий базы Lichess (row[1], до ошибки) тихий лучший ход самой пассивной фигуры.
Пассивная: конь, слон или ладья с числом безопасных ходов ≤2, остальные фигуры свободнее. Лучший ход Stockfish (depth 14)
ходит именно ей, не взятие и не шах, лучше второго на ≥70 cp, оценка от −50 до +250. Результат: data/work/worst_db.json."""
import sys, csv, json, random, chess, chess.engine
random.seed(2)

def mobility(b, sq):
    p = b.piece_at(sq); n = 0
    for m in b.legal_moves:
        if m.from_square != sq: continue
        if b.is_attacked_by(not p.color, m.to_square) and not b.is_capture(m): continue
        n += 1
    return n

e = chess.engine.SimpleEngine.popen_uci("/opt/homebrew/bin/stockfish")
out = []; seen = 0
for row in csv.reader(sys.stdin):
    try: r = int(row[3]); pl = int(row[6])
    except: continue
    if not (1300 <= r <= 1900 and pl >= 300) or "opening" in row[7]: continue
    b = chess.Board(row[1])
    if len(b.piece_map()) < 16 or b.is_check() or random.random() > 0.3: continue
    pcs = [s for s in chess.SquareSet(b.occupied_co[b.turn]) if b.piece_type_at(s) in (chess.KNIGHT, chess.BISHOP, chess.ROOK)]
    if len(pcs) < 3: continue
    mob = {s: mobility(b, s) for s in pcs}
    worst = min(mob, key=mob.get)
    if mob[worst] > 2 or sorted(mob.values())[1] <= mob[worst] + 1: continue
    seen += 1
    info = e.analyse(b, chess.engine.Limit(depth=14), multipv=2)
    if len(info) < 2: continue
    m0 = info[0]["pv"][0]
    if m0.from_square != worst or b.is_capture(m0) or b.gives_check(m0): continue
    s0 = info[0]["score"].pov(b.turn).score(mate_score=10000); s1 = info[1]["score"].pov(b.turn).score(mate_score=10000)
    if s0 - s1 < 70 or not (-50 <= s0 <= 250): continue
    out.append(dict(id=row[0], fen=b.fen(), best=b.san(m0), uci=m0.uci(), cp=s0, margin=s0 - s1, mob=mob[worst],
                    pv=b.variation_san(info[0]["pv"][:8]), rating=r))
    print(len(out), seen, row[0], b.san(m0), s0, s0 - s1, flush=True)
    json.dump(out, open("data/work/worst_db.json", "w"), indent=1)
    if len(out) >= 60 or seen >= 9000: break
e.quit()
