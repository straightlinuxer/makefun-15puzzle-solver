"""15-puzzle optimal solver.

Additive pattern databases (blank + 4/4/4/3 tiles) give a strong admissible
estimate; a breadth-first ball around the goal (built once per run, shared by
every board) gives exact distances near it; IDA* with a per-iteration
transposition table finds the canonical shortest sequence (moves tried in the
order D, L, R, U, so the first solution at the optimal depth is the one the
bounty asks for).
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import zlib
import base64
import random

GOAL = (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 0)
GPOS = [0] * 16
for _i, _t in enumerate(GOAL):
    GPOS[_t] = _i
ROW = [i >> 2 for i in range(16)]
COL = [i & 3 for i in range(16)]
DIST = [
    [abs(ROW[p] - ROW[GPOS[t]]) + abs(COL[p] - COL[GPOS[t]]) for p in range(16)]
    for t in range(16)
]

NBP = []
for _b in range(16):
    _r, _c = divmod(_b, 4)
    _l = []
    if _r < 3:
        _l.append((_b + 4, "D"))
    if _c > 0:
        _l.append((_b - 1, "L"))
    if _c < 3:
        _l.append((_b + 1, "R"))
    if _r > 0:
        _l.append((_b - 4, "U"))
    NBP.append(_l)

_rng = random.Random(0xC0FFEE)
Z = [[_rng.getrandbits(64) for _ in range(16)] for _ in range(16)]

GROUPS = ((1, 2, 3, 4), (5, 6, 7, 8), (9, 10, 11, 12), (13, 14, 15))
SHIFT = [0] * 16
GIDX = [0] * 16
for _gi, _grp in enumerate(GROUPS):
    for _slot, _t in enumerate(_grp):
        SHIFT[_t] = 4 * (_slot + 1)
        GIDX[_t] = _gi

BALL_DEPTH = 13


def load_tables():
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "pdb_data.txt")) as fh:
        lines = [line.strip() for line in fh if line.strip()]
    return [zlib.decompress(base64.b85decode(line)) for line in lines]


def zhash(board):
    zh = 0
    for i, t in enumerate(board):
        if t:
            zh ^= Z[t][i]
    return zh


def build_ball(depth):
    zh0 = zhash(GOAL)
    ball = {zh0: 0}
    front = [(GOAL, zh0)]
    for d in range(1, depth + 1):
        nxt = []
        for bd, zh in front:
            z = bd.index(0)
            for nb, _ in NBP[z]:
                t = bd[nb]
                l = list(bd)
                l[z], l[nb] = t, 0
                nzh = zh ^ Z[t][z] ^ Z[t][nb]
                if nzh not in ball:
                    ball[nzh] = d
                    nxt.append((tuple(l), nzh))
        front = nxt
    return ball


def suffix(board, b, zh, bd, ball):
    board = list(board)
    out = []
    while bd:
        for nb, let in NBP[b]:
            t = board[nb]
            nzh = zh ^ Z[t][b] ^ Z[t][nb]
            d = ball.get(nzh)
            if d == bd - 1:
                out.append(let)
                board[b], board[nb] = t, 0
                b, zh, bd = nb, nzh, d
                break
    return out


def solve(board, ball, P, B=BALL_DEPTH, maxdepth=45):
    board = list(board)
    b0 = board.index(0)
    zh0 = zhash(board)
    bd0 = ball.get(zh0)
    if bd0 is not None:
        return "".join(suffix(board, b0, zh0, bd0, ball))
    pos = [0] * 16
    for i, t in enumerate(board):
        pos[t] = i
    keys = []
    for grp in GROUPS:
        k = pos[0]
        for slot, t in enumerate(grp):
            k |= pos[t] << (4 * (slot + 1))
        keys.append(k)
    h = P[0][keys[0]] + P[1][keys[1]] + P[2][keys[2]] + P[3][keys[3]]
    bound = h
    path = []
    while bound <= maxdepth:
        tt = {}
        box = [0]
        if dfs(board, b0, 0, bound, h, -1, tt, zh0, path, pos, keys, ball, B, box, P):
            return "".join(path)
        bound += 1
    return None


def dfs(
    board,
    b,
    g,
    bound,
    h,
    lastpos,
    tt,
    zh,
    path,
    pos,
    keys,
    ball,
    B,
    box,
    P,
    NBP=NBP,
    Z=Z,
    SHIFT=SHIFT,
    GIDX=GIDX,
):
    box[0] += 1
    if h == 0:
        return True
    if g + h > bound:
        return False
    bd = ball.get(zh)
    if bd is not None:
        if g + bd > bound:
            return False
        if bd == 0:
            return True
        path.extend(suffix(board, b, zh, bd, ball))
        return True
    if g + B + 1 > bound:
        return False
    cur = g - bound
    v = tt.get(zh)
    if v is not None and v <= cur:
        return False
    tt[zh] = cur
    for nb, let in NBP[b]:
        if nb == lastpos:
            continue
        t = board[nb]
        board[b], board[nb] = t, 0
        pos[t] = b
        pos[0] = nb
        d = b ^ nb
        k0, k1, k2, k3 = keys
        keys[0] = k0 ^ d
        keys[1] = k1 ^ d
        keys[2] = k2 ^ d
        keys[3] = k3 ^ d
        gi = GIDX[t]
        keys[gi] ^= d << SHIFT[t]
        nh = P[0][keys[0]] + P[1][keys[1]] + P[2][keys[2]] + P[3][keys[3]]
        path.append(let)
        if dfs(
            board,
            nb,
            g + 1,
            bound,
            nh,
            b,
            tt,
            zh ^ Z[t][b] ^ Z[t][nb],
            path,
            pos,
            keys,
            ball,
            B,
            box,
            P,
        ):
            return True
        path.pop()
        keys[0], keys[1], keys[2], keys[3] = k0, k1, k2, k3
        pos[t] = nb
        pos[0] = b
        board[b], board[nb] = 0, t
    return False


def main():
    ind = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    outd = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    boards = []
    src = None
    for name in sorted(os.listdir(ind)):
        p = os.path.join(ind, name)
        if os.path.isfile(p) and name.endswith(".in"):
            src = name
            with open(p) as fh:
                for line in fh:
                    vals = line.split()
                    if vals:
                        boards.append(tuple(int(v) for v in vals))
    P = load_tables()
    if all(sum(DIST[t][i] for i, t in enumerate(bd) if t) <= 6 for bd in boards):
        ball, depth = {}, 0
    else:
        ball, depth = build_ball(BALL_DEPTH), BALL_DEPTH
    memo = {}
    answers = []
    for bd in boards:
        ans = memo.get(bd)
        if ans is None:
            ans = solve(bd, ball, P, B=depth)
            if ans is None:
                ans = ""
            memo[bd] = ans
        answers.append(ans)
    if src is not None:
        os.makedirs(outd, exist_ok=True)
        out_name = os.path.splitext(src)[0] + ".out"
        with open(os.path.join(outd, out_name), "w") as fh:
            fh.write("\n".join(answers))
            if answers:
                fh.write("\n")


if __name__ == "__main__":
    main()
