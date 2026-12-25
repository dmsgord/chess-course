"""Время на часах в своих партиях: data/games_clk/rapid.pgn (выгрузка Lichess с %clk, только 10+5) и data/moves.jsonl
(оценки Stockfish по ходам для 332 партий, связь по id партии). Печатает статистику для урока L49 (номер 46) и пишет
data/work/clock_stats.json."""
import chess.pgn, json, re, collections, statistics
nick = open("data/player.txt").read().strip().lower()
evals = {}
for line in open("data/moves.jsonl"):
    g = json.loads(line); evals[g["game"]] = {m["ply"]: m for m in g["moves"]}
G = []; f = open("data/games_clk/rapid.pgn")
while True:
    g = chess.pgn.read_game(f)
    if g is None: break
    h = g.headers
    if h.get("TimeControl") != "600+5": continue
    white = h["White"].lower() == nick
    gid = h["Site"].rsplit("/", 1)[-1]
    res = h["Result"]; won = (res == "1-0") == white and res != "1/2-1/2"; draw = res == "1/2-1/2"
    clocks = []; node = g; ply = 0; prev = {True: 600, False: 600}
    while node.variations:
        node = node.variations[0]; ply += 1
        c = node.clock()
        side = ply % 2 == 1  # True = белые
        if c is None: continue
        spent = prev[side] + (5 if ply > 2 else 0) - c
        prev[side] = c
        if side == white: clocks.append((ply, c, spent))
    G.append(dict(id=gid, white=white, won=won, draw=draw, term=h.get("Termination"), res=res, plies=ply, clocks=clocks,
                  opp_elo=h.get("BlackElo" if white else "WhiteElo"), date=h.get("UTCDate")))
n = len(G)
lost_time = [g for g in G if g["term"] == "Time forfeit" and not g["won"] and not g["draw"]]
won_time = [g for g in G if g["term"] == "Time forfeit" and g["won"]]
def at_move(g, mv):  # мой остаток после хода mv (ход = пара полуходов)
    for ply, c, s in g["clocks"]:
        if (ply + 1) // 2 == mv: return c
low = [g for g in G if any(c < 60 for _, c, _ in g["clocks"])]
lowres = collections.Counter("W" if g["won"] else "D" if g["draw"] else "L" for g in low)
allres = collections.Counter("W" if g["won"] else "D" if g["draw"] else "L" for g in G)
print("партий 10+5:", n, "результаты", dict(allres))
print("проиграл по времени:", len(lost_time), "выиграл по времени:", len(won_time))
print("партий, где у меня было <60 с:", len(low), dict(lowres))
for mv in (10, 15, 20, 25, 30, 40):
    v = [at_move(g, mv) for g in G if at_move(g, mv) is not None]
    print(f"после {mv} хода: медиана остатка {statistics.median(v):.0f} с, игр {len(v)}")
# время на первые 10 ходов (дебют)
op = [sum(s for ply, c, s in g["clocks"] if (ply + 1) // 2 <= 10) for g in G if at_move(g, 10)]
print("время на ходы 1–10: медиана", statistics.median(op), "с")
# ошибки и время на ход: связка с оценками
buckets = collections.defaultdict(lambda: [0, 0])  # spent bucket -> [ходов, грубых ошибок wp_drop>=15]
lowclk = collections.defaultdict(lambda: [0, 0])
for g in G:
    ev = evals.get(g["id"])
    if not ev: continue
    for ply, c, s in g["clocks"]:
        m = ev.get(ply)
        if not m or not m.get("me") or ply < 16: continue
        blunder = (m.get("wp_drop") or 0) >= 15
        b = "<3" if s < 3 else "3–10" if s < 10 else "10–30" if s < 30 else "30+"
        buckets[b][0] += 1; buckets[b][1] += blunder
        cb = "<60" if c < 60 else "60–180" if c < 180 else "180+"
        lowclk[cb][0] += 1; lowclk[cb][1] += blunder
print("время на ход → доля грубых ошибок (потеря ≥15% шансов), ходы с 9-го:")
for k in ("<3", "3–10", "10–30", "30+"): t, b = buckets[k]; print(f"  {k} с: {b}/{t} = {100*b/max(t,1):.1f}%")
print("остаток на часах → доля грубых ошибок:")
for k in ("180+", "60–180", "<60"): t, b = lowclk[k]; print(f"  {k} с: {b}/{t} = {100*b/max(t,1):.1f}%")
# самые долгие раздумья
longs = sorted(((s, g["id"], ply) for g in G for ply, c, s in g["clocks"]), reverse=True)[:10]
print("самые долгие ходы:", longs)
json.dump(dict(games=n, results=dict(allres), lost_time=len(lost_time), won_time=len(won_time), low=len(low), lowres=dict(lowres),
               buckets={k: v for k, v in buckets.items()}, lowclk={k: v for k, v in lowclk.items()}),
          open("data/work/clock_stats.json", "w"), ensure_ascii=False, indent=1)
json.dump(G, open("data/work/clock_games.json", "w"))
