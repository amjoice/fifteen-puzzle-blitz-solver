"""Optimal solver for the 4x4 sliding 15-puzzle.

Method
------
A* search (priority f = g + h, ties broken toward larger g) with an
admissible heuristic built from additive pattern databases.

The 15 tiles are split into groups of five in four different ways
(partitions).  For one group, a pattern database stores, for every
placement of the group's five tiles, a lower bound on the number of
moves of those tiles needed to bring them home: the exact optimum of
the abstract problem in which the blank moves for free through cells
that hold no group tile, sliding a group tile costs 1, and the blank
may start in whichever cell makes that optimum smallest.  Summing the
three group bounds of a partition is admissible because every real
move slides exactly one tile, so it is charged to exactly one group.
The heuristic is the maximum of the four partition sums.

Each table is stored in table.txt as (bound - Manhattan distance of
the group) / 2, one byte per placement of the five tiles indexed in
base 16 by their cells, lzma-compressed and base64-encoded.  The
heuristic of a partition is therefore
    Manhattan(board) + 2 * sum of its three table entries,
which the search maintains incrementally: a move changes the
Manhattan distance by one and changes exactly one table entry in
each partition (the group holding the moved tile).

build_tables.py regenerates table.txt from scratch.
"""

import base64
import heapq
import lzma
import os
import sys

# Four partitions of the tiles into three groups of five.
PARTITIONS = (
    ((1, 2, 5, 6, 9), (10, 11, 13, 14, 15), (3, 4, 7, 8, 12)),
    ((1, 2, 3, 5, 6), (4, 7, 8, 11, 12), (9, 10, 13, 14, 15)),
    ((1, 2, 3, 6, 7), (4, 8, 11, 12, 15), (5, 9, 10, 13, 14)),
    ((1, 2, 3, 4, 8), (7, 6, 5, 9, 10), (11, 12, 15, 14, 13)),
)

# Moves of the blank: for each cell, (neighbour cell, 4*neighbour,
# blank - neighbour).
MOVES = []
for _p in range(16):
    _r, _c = divmod(_p, 4)
    _ns = []
    if _r > 0:
        _ns.append(_p - 4)
    if _r < 3:
        _ns.append(_p + 4)
    if _c > 0:
        _ns.append(_p - 1)
    if _c < 3:
        _ns.append(_p + 1)
    MOVES.append(tuple((nb, 4 * nb, _p - nb) for nb in _ns))

# Manhattan distance of tile t on cell p, at MD[t * 16 + p].
MD = [0] * 256
for _t in range(1, 16):
    for _p in range(16):
        MD[_t * 16 + _p] = abs((_t - 1) // 4 - _p // 4) + abs((_t - 1) % 4 - _p % 4)


def load_tables():
    """Return per-partition lookup data.

    For partition i and tile t: TAB[i][t] is the table of t's group,
    SH[i][t] the bit shift of t's cell inside that group's base-16
    index, TOT[i][t] the shift of that index inside the packed
    three-index integer, and GI[i][t] = 20 * (group number).
    """
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "table.txt"), "rb") as fh:
        lines = fh.read().split()
    tables = [lzma.decompress(base64.b64decode(line)) for line in lines]
    parts = []
    k = 0
    for groups in PARTITIONS:
        tab = [None] * 16
        sh = [0] * 16
        tot = [0] * 16
        gi = [0] * 16
        group_tables = []
        for gno, group in enumerate(groups):
            group_tables.append(tables[k])
            k += 1
            for slot, t in enumerate(group):
                tab[t] = group_tables[gno]
                sh[t] = 4 * (4 - slot)
                tot[t] = gno * 20 + sh[t]
                gi[t] = gno * 20
        parts.append((groups, group_tables, tab, sh, tot, gi))
    return parts


def solve(board, parts):
    """Minimum number of slides that solves one board (list of 16)."""
    pos = [0] * 16
    state = 0
    for i, t in enumerate(board):
        pos[t] = i
        state |= t << (4 * i)
    blank = pos[0]
    manh = 0
    for t in range(1, 16):
        manh += MD[t * 16 + pos[t]]
    if manh == 0:
        return 0
    # Packed group indices and table-entry sums, one per partition.
    packed = [0, 0, 0, 0]
    dsum = [0, 0, 0, 0]
    for pi in range(4):
        groups, group_tables = parts[pi][0], parts[pi][1]
        x = 0
        s = 0
        for gno, group in enumerate(groups):
            idx = 0
            for t in group:
                idx = idx * 16 + pos[t]
            x |= idx << (gno * 20)
            s += group_tables[gno][idx]
        packed[pi] = x
        dsum[pi] = s
    h0 = manh + 2 * max(dsum)
    # Heap entries: (f, -g, state, blank, manh,
    #                packed0..3, dsum0..3)
    heap = [(h0, 0, state, blank, manh,
             packed[0], packed[1], packed[2], packed[3],
             dsum[0], dsum[1], dsum[2], dsum[3])]
    best = {state: 0}
    push = heapq.heappush
    pop = heapq.heappop
    bget = best.get
    tab0, sh0, tot0, gi0 = parts[0][2], parts[0][3], parts[0][4], parts[0][5]
    tab1, sh1, tot1, gi1 = parts[1][2], parts[1][3], parts[1][4], parts[1][5]
    tab2, sh2, tot2, gi2 = parts[2][2], parts[2][3], parts[2][4], parts[2][5]
    tab3, sh3, tot3, gi3 = parts[3][2], parts[3][3], parts[3][4], parts[3][5]
    moves = MOVES
    md = MD
    while heap:
        (f, negg, state, blank, manh,
         x0, x1, x2, x3, s0, s1, s2, s3) = pop(heap)
        g = -negg
        if bget(state, 999) < g:
            continue
        if manh == 0:
            return g
        ng = g + 1
        sb = 4 * blank
        for nb, snb, d in moves[blank]:
            t = (state >> snb) & 15
            nstate = state ^ (t << sb) ^ (t << snb)
            if bget(nstate, 999) <= ng:
                continue
            nmanh = manh + md[t * 16 + blank] - md[t * 16 + nb]
            old = (x0 >> gi0[t]) & 1048575
            new = old + (d << sh0[t])
            ns0 = s0 + tab0[t][new] - tab0[t][old]
            nx0 = x0 + (d << tot0[t])
            old = (x1 >> gi1[t]) & 1048575
            new = old + (d << sh1[t])
            ns1 = s1 + tab1[t][new] - tab1[t][old]
            nx1 = x1 + (d << tot1[t])
            old = (x2 >> gi2[t]) & 1048575
            new = old + (d << sh2[t])
            ns2 = s2 + tab2[t][new] - tab2[t][old]
            nx2 = x2 + (d << tot2[t])
            old = (x3 >> gi3[t]) & 1048575
            new = old + (d << sh3[t])
            ns3 = s3 + tab3[t][new] - tab3[t][old]
            nx3 = x3 + (d << tot3[t])
            ms = ns0
            if ns1 > ms:
                ms = ns1
            if ns2 > ms:
                ms = ns2
            if ns3 > ms:
                ms = ns3
            best[nstate] = ng
            push(heap, (ng + nmanh + 2 * ms, -ng, nstate, nb, nmanh,
                        nx0, nx1, nx2, nx3, ns0, ns1, ns2, ns3))
    return -1  # unreachable for a solvable board


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    in_path = None
    try:
        names = sorted(n for n in os.listdir(in_dir) if n.endswith(".in"))
    except OSError:
        names = []
    if names:
        in_path = os.path.join(in_dir, names[0])
        with open(in_path, "rb") as fh:
            data = fh.read()
    else:
        data = sys.stdin.buffer.read()
    nums = list(map(int, data.split()))
    boards = [nums[i:i + 16] for i in range(0, len(nums) - 15, 16)]
    parts = load_tables()
    answers = [str(solve(board, parts)) for board in boards]
    text = "\n".join(answers) + ("\n" if answers else "")
    if in_path is not None:
        out_name = os.path.basename(in_path)[:-3] + ".out"
        os.makedirs(out_dir, exist_ok=True)
        with open(os.path.join(out_dir, out_name), "w") as fh:
            fh.write(text)
    else:
        sys.stdout.write(text)


if __name__ == "__main__":
    main()
