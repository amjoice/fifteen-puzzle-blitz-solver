"""Regenerate table.txt, the pattern-database tables main.py reads.

For each group of five tiles, run a 0-1 BFS over abstract states
(positions of the five tiles plus the blank, indexed in base 16)
starting from every state with the tiles home and the blank anywhere.
Sliding a group tile into the blank costs 1; moving the blank through
a cell that holds no group tile costs 0.  The table entry for a
placement of the five tiles is the smallest abstract distance over
all blank cells, stored as (distance - Manhattan distance) / 2
(the difference is always even), one byte per placement, then
lzma-compressed and base64-encoded, one line per group.

This is a one-off offline computation (pure Python, a few minutes);
main.py only reads the result.
"""

import base64
import lzma
from collections import deque

from main import PARTITIONS

NEIGH = []
for p in range(16):
    r, c = divmod(p, 4)
    ns = []
    if r > 0:
        ns.append(p - 4)
    if r < 3:
        ns.append(p + 4)
    if c > 0:
        ns.append(p - 1)
    if c < 3:
        ns.append(p + 1)
    NEIGH.append(tuple(ns))


def group_table(group):
    """Bytes of length 16**5: (bound - Manhattan) / 2 per placement."""
    dist = bytearray(b"\xff" * (16 ** 6))
    queue = deque()
    home = [t - 1 for t in group]
    used = 0
    for p in home:
        used |= 1 << p
    base = 0
    for p in home:
        base = base * 16 + p
    for blank in range(16):
        if not (used >> blank) & 1:
            dist[base * 16 + blank] = 0
            queue.append(base * 16 + blank)
    while queue:
        idx = queue.popleft()
        d = dist[idx]
        blank = idx & 15
        # Decode the five tile positions.
        pos = [0] * 5
        tmp = idx >> 4
        for i in range(4, -1, -1):
            pos[i] = tmp & 15
            tmp >>= 4
        for nb in NEIGH[blank]:
            if nb in pos:
                slot = pos.index(nb)
                shift = 4 * (5 - slot)
                nidx = idx + ((blank - nb) << shift) + (nb - blank)
                nd = d + 1
                if nd < dist[nidx]:
                    dist[nidx] = nd
                    queue.append(nidx)
            else:
                nidx = idx + (nb - blank)
                if d < dist[nidx]:
                    dist[nidx] = d
                    queue.appendleft(nidx)
    out = bytearray(16 ** 5)
    for idx in range(16 ** 5):
        pos = [0] * 5
        tmp = idx
        seen = 0
        dup = False
        for i in range(4, -1, -1):
            pos[i] = tmp & 15
            tmp >>= 4
            if (seen >> pos[i]) & 1:
                dup = True
            seen |= 1 << pos[i]
        if dup:
            continue
        best = min(dist[idx * 16 + b] for b in range(16)
                   if not (seen >> b) & 1)
        manh = sum(abs((t - 1) // 4 - p // 4) + abs((t - 1) % 4 - p % 4)
                   for t, p in zip(group, pos))
        out[idx] = (best - manh) // 2
    return bytes(out)


def main():
    lines = []
    for groups in PARTITIONS:
        for group in groups:
            table = group_table(group)
            comp = lzma.compress(table, preset=9 | lzma.PRESET_EXTREME)
            lines.append(base64.b64encode(comp).decode())
            print(group, "done")
    with open("table.txt", "w") as fh:
        fh.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
