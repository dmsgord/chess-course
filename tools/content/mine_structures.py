"""Ищет в позициях из партий базы Lichess (row[1], до ошибки) тихие лучшие ходы по пешечным темам (Stockfish depth 14,
запас над вторым ходом ≥70 cp, оценка от −50 до +250, не взятие фигуры и не шах):
 iqp_break   — у стороны изолированная пешка d4/d5, лучший ход её прорыв d5/d4;
 iqp_block   — у соперника изолированная d-пешка, лучший ход ставит коня на поле перед ней;
 weak_pawn   — лучший ход нападает фигурой на изолированную или отсталую пешку соперника, которую нельзя защитить пешкой;
 bad_bishop  — у стороны слон, на цвете которого ≥4 своих пешек, и лучший ход меняет его.
Результат: data/work/struct_db.json."""
import sys, csv, json, random, chess, chess.engine
random.seed(3)
FILES = range(8)

def pawns(b, c, f): return [s for s in b.pieces(chess.PAWN, c) if chess.square_file(s) == f]
def isolated(b, c, s):
    f = chess.square_file(s); return not any(pawns(b, c, g) for g in (f - 1, f + 1) if 0 <= g < 8)
def iqp(b, c):
    d = pawns(b, c, 3)
    return d[0] if len(d) == 1 and not pawns(b, c, 2) and not pawns(b, c, 4) and not pawns(b, not c, 3) else None
def weak(b, c, s):  # пешка цвета c на s: изолированная или отсталая (соседние пешки впереди), фигурой защищать
    if isolated(b, c, s): return True
    f = chess.square_file(s); r = chess.square_rank(s)
    nb = [p for g in (f - 1, f + 1) if 0 <= g < 8 for p in pawns(b, c, g)]
    return all((chess.square_rank(p) > r) if c else (chess.square_rank(p) < r) for p in nb)

def classify(b, m):
    me = b.turn; kinds = []
    q = iqp(b, me)
    if q is not None and m.from_square == q: kinds.append("iqp_break")
    q2 = iqp(b, not me)
    if q2 is not None and b.piece_type_at(m.from_square) == chess.KNIGHT and m.to_square == q2 + (-8 if not me == chess.BLACK else 8) * (1 if me == chess.WHITE else 1) * 0 + (8 if me == chess.WHITE and False else 0):
        pass
    if q2 is not None and b.piece_type_at(m.from_square) == chess.KNIGHT:
        block = q2 - 8 if (not me) == chess.BLACK else q2 + 8  # поле перед пешкой соперника (для чёрной пешки ниже, для белой выше)
        if m.to_square == block: kinds.append("iqp_block")
    if b.piece_type_at(m.from_square) in (chess.KNIGHT, chess.BISHOP, chess.ROOK, chess.QUEEN):
        bb = b.copy(); bb.push(m)
        for s in bb.attacks(m.to_square):
            if bb.piece_type_at(s) == chess.PAWN and bb.color_at(s) == (not me) and weak(bb, not me, s) and not b.is_attacked_by(me, s):
                kinds.append("weak_pawn"); break
    if b.piece_type_at(m.from_square) == chess.BISHOP and b.is_capture(m) and b.piece_type_at(m.to_square) in (chess.BISHOP, chess.KNIGHT):
        light = chess.BB_LIGHT_SQUARES & chess.BB_SQUARES[m.from_square]
        same = sum(1 for s in b.pieces(chess.PAWN, me) if bool(chess.BB_SQUARES[s] & chess.BB_LIGHT_SQUARES) == bool(light))
        if same >= 4: kinds.append("bad_bishop")
    return kinds

e = chess.engine.SimpleEngine.popen_uci("/opt/homebrew/bin/stockfish")
out = []; seen = 0; cnt = {}
for row in csv.reader(sys.stdin):
    try: r = int(row[3]); pl = int(row[6])
    except: continue
    if not (1300 <= r <= 1900 and pl >= 200): continue
    b = chess.Board(row[1])
    if len(b.piece_map()) < 14 or b.is_check(): continue
    hasiqp = iqp(b, chess.WHITE) is not None or iqp(b, chess.BLACK) is not None
    if not hasiqp and random.random() > 0.08: continue
    seen += 1
    info = e.analyse(b, chess.engine.Limit(depth=14), multipv=2)
    if len(info) < 2: continue
    m0 = info[0]["pv"][0]
    if b.gives_check(m0): continue
    if b.is_capture(m0) and b.piece_type_at(m0.to_square) != chess.PAWN and b.piece_type_at(m0.from_square) != chess.BISHOP: continue
    s0 = info[0]["score"].pov(b.turn).score(mate_score=10000); s1 = info[1]["score"].pov(b.turn).score(mate_score=10000)
    if s0 - s1 < 70 or not (-50 <= s0 <= 250): continue
    kinds = classify(b, m0)
    if not kinds: continue
    for k in kinds: cnt[k] = cnt.get(k, 0) + 1
    out.append(dict(id=row[0], fen=b.fen(), best=b.san(m0), uci=m0.uci(), cp=s0, margin=s0 - s1, kinds=kinds,
                    pv=b.variation_san(info[0]["pv"][:8]), rating=r))
    print(len(out), seen, cnt, row[0], b.san(m0), kinds, s0, s0 - s1, flush=True)
    json.dump(out, open("data/work/struct_db.json", "w"), indent=1)
    if min(cnt.get(k, 0) for k in ("iqp_break", "iqp_block", "weak_pawn", "bad_bishop")) >= 15 or seen >= 30000: break
e.quit()
