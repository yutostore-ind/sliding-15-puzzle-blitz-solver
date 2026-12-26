"""Build table.txt: additive pattern-database tables for the 15-puzzle.

For each group of five tiles we run a 0-1 BFS over the abstract state
(blank position, positions of the five group tiles).  Sliding a group
tile costs 1; sliding any other tile costs 0, so the distance of an
abstract state is the fewest moves of group tiles needed to bring them
home.  The stored table drops the blank: for each arrangement of the
five tiles (packed as five nibbles, 20 bits) it keeps the minimum
distance over all blank positions.  Summed over a partition of the 15
tiles into three disjoint groups of five, that is an admissible lower
bound on the number of moves (every move slides exactly one tile, so
the group costs of a real solution add up to its length, and each
group's real cost is at least its stored minimum).  The solver takes
the maximum over three different partitions.

Seven distinct groups occur across the three partitions.  Their
tables (2**20 bytes each, unused entries zeroed) are concatenated,
compressed with lzma and written as base85 text in table.txt.

This script is only used to build the table offline; the entry itself
(main.py) uses the standard library only.  It needs numpy.
"""

import base64
import lzma

import numpy as np

GROUPS = [
    [1, 2, 5, 6, 3],
    [4, 7, 8, 11, 12],
    [9, 10, 13, 14, 15],
    [1, 2, 3, 4, 8],
    [5, 6, 7, 11, 12],
    [7, 6, 5, 9, 10],
    [11, 12, 15, 14, 13],
]

NEIGH = []
for _r in range(4):
    for _c in range(4):
        _i = _r * 4 + _c
        _nb = []
        if _r > 0:
            _nb.append(_i - 4)
        if _r < 3:
            _nb.append(_i + 4)
        if _c > 0:
            _nb.append(_i - 1)
        if _c < 3:
            _nb.append(_i + 1)
        NEIGH.append(_nb)


def build(tiles):
    """0-1 BFS distances for (blank, five tile positions), packed as
    blank << 20 | p0 << 16 | p1 << 12 | p2 << 8 | p3 << 4 | p4."""
    dist = np.full(1 << 24, 255, dtype=np.uint8)
    homes = [t - 1 for t in tiles]
    base = 0
    for i, h in enumerate(homes):
        base |= h << (16 - 4 * i)
    frontier = []
    for b in range(16):
        if b in homes:
            continue
        idx = (b << 20) | base
        dist[idx] = 0
        frontier.append(idx)
    frontier = np.array(frontier, dtype=np.int64)
    d = 0
    while len(frontier):
        cur = frontier
        nxt_parts = []
        # Close the current layer under 0-cost blank moves, collecting
        # the 1-cost successors for the next layer.
        while len(cur):
            blank = (cur >> 20).astype(np.int64)
            succ0 = []
            succ1 = []
            for b in range(16):
                sel = cur[blank == b]
                if len(sel) == 0:
                    continue
                for c in NEIGH[b]:
                    moved = np.full(len(sel), -1, dtype=np.int64)
                    for i in range(5):
                        nib = (sel >> (16 - 4 * i)) & 15
                        moved = np.where(nib == c, i, moved)
                    is_tile = moved >= 0
                    s0 = sel[~is_tile]
                    if len(s0):
                        succ0.append((s0 & ((1 << 20) - 1)) | (c << 20))
                    s1 = sel[is_tile]
                    m1 = moved[is_tile]
                    if len(s1):
                        shift = 16 - 4 * m1
                        s1 = (s1 & ((1 << 20) - 1)) | (c << 20)
                        s1 = (s1 & ~(np.int64(15) << shift)) | (
                            np.int64(b) << shift
                        )
                        succ1.append(s1)
            if succ1:
                nxt_parts.append(np.concatenate(succ1))
            if not succ0:
                break
            cand = np.unique(np.concatenate(succ0))
            cand = cand[dist[cand] == 255]
            if len(cand) == 0:
                break
            dist[cand] = d
            cur = cand
        if not nxt_parts:
            break
        cand = np.unique(np.concatenate(nxt_parts))
        cand = cand[dist[cand] == 255]
        d += 1
        if len(cand) == 0:
            break
        dist[cand] = d
        frontier = cand
    return dist


def main():
    chunks = []
    for tiles in GROUPS:
        dist = build(tiles)
        # Minimum over the blank position: index becomes the packed
        # tile positions alone (20 bits).
        table = dist.reshape(16, 1 << 20).min(axis=0)
        table = np.where(table == 255, 0, table).astype(np.uint8)
        chunks.append(table.tobytes())
        print(tiles, "max", int(table.max()))
    raw = b"".join(chunks)
    packed = lzma.compress(raw, preset=9)
    text = base64.b85encode(packed).decode("ascii")
    lines = [text[i : i + 120] for i in range(0, len(text), 120)]
    with open("table.txt", "w", encoding="ascii") as fh:
        fh.write("\n".join(lines) + "\n")
    print("raw", len(raw), "lzma", len(packed), "base85", len(text))


if __name__ == "__main__":
    main()
