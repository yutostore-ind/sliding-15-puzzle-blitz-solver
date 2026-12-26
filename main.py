"""Sliding 15-Puzzle Blitz: fewest moves for each board in the file.

Exact A* search guided by additive pattern databases.  table.txt holds
seven precomputed tables, one per group of five tiles: for every
arrangement of the group's tiles (packed as five nibbles) the fewest
moves of those tiles that bring them home, minimised over the blank
position (see gen_tables.py for how they were built).  Summed over a
partition of the 15 tiles into three disjoint groups of five this is
an admissible lower bound, because every move slides exactly one tile
and each group's real cost in any solution is at least its table
value.  The heuristic is the maximum of the bound over three
different partitions.  A* with reopening (a state is re-expanded if
reached with fewer moves) therefore returns the exact optimum: the
goal is only accepted when it is popped with the smallest f in the
frontier, so no shorter solution can exist.

Input: /input/<id>.in holding 1 to 14 boards back to back, four lines
of four numbers each (0 is the blank).  Output: /output/<id>.out with
one line per board, the fewest moves.  MAKEFUN_INPUT_DIR /
MAKEFUN_OUTPUT_DIR override the directories when set.  With no input
file present the boards are read from standard input instead (the
listing's sample check) and answers printed.
"""

import base64
import heapq
import lzma
import os
import sys

# Three partitions of the tiles; group tables are shared where a group
# occurs in two partitions.  Unique groups, in table.txt order:
#   0:[1,2,5,6,3] 1:[4,7,8,11,12] 2:[9,10,13,14,15] 3:[1,2,3,4,8]
#   4:[5,6,7,11,12] 5:[7,6,5,9,10] 6:[11,12,15,14,13]
PARTS = [
    [[1, 2, 5, 6, 3], [4, 7, 8, 11, 12], [9, 10, 13, 14, 15]],
    [[1, 2, 3, 4, 8], [5, 6, 7, 11, 12], [9, 10, 13, 14, 15]],
    [[1, 2, 3, 4, 8], [7, 6, 5, 9, 10], [11, 12, 15, 14, 13]],
]
GROUP_TABLE = [0, 1, 2, 3, 4, 2, 3, 5, 6]  # table index per (partition, group)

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
        NEIGH.append(tuple(_nb))


def load_tables():
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "table.txt"), "rb") as fh:
        text = b"".join(fh.read().split())
    raw = lzma.decompress(base64.b85decode(text))
    size = 1 << 20
    unique = [raw[i * size : (i + 1) * size] for i in range(7)]
    return [unique[i] for i in GROUP_TABLE]


TAB = load_tables()

# Per tile, for each partition: (group index, field shift in the
# partition's packed word, nibble shift inside the group's field).
TILEINFO = [None] * 16
for _pi, _part in enumerate(PARTS):
    for _gi, _tiles in enumerate(_part):
        for _i, _t in enumerate(_tiles):
            _info = TILEINFO[_t] or [0] * 9
            _info[_pi * 3] = _pi * 3 + _gi
            _info[_pi * 3 + 1] = 20 * _gi
            _info[_pi * 3 + 2] = 16 - 4 * _i
            TILEINFO[_t] = _info
TILEINFO = [tuple(x) if x else (0, 0, 0) * 3 for x in TILEINFO]


def solve(board):
    pos = [0] * 16
    state = 0
    for i, t in enumerate(board):
        pos[t] = i
        state |= t << (4 * i)
    blank = pos[0]
    packed = [0, 0, 0]
    for pi in range(3):
        for gi, tiles in enumerate(PARTS[pi]):
            p = 0
            for i, t in enumerate(tiles):
                p |= pos[t] << (16 - 4 * i)
            packed[pi] |= p << (20 * gi)
    gv = [TAB[gi][(packed[gi // 3] >> (20 * (gi % 3))) & 0xFFFFF] for gi in range(9)]
    s1 = gv[0] + gv[1] + gv[2]
    s2 = gv[3] + gv[4] + gv[5]
    s3 = gv[6] + gv[7] + gv[8]
    h0 = max(s1, s2, s3)
    if h0 == 0:
        return 0
    # Node tuple: state, blank, previous blank cell, the three packed
    # partition words, the three partition sums, and the nine group
    # values packed five bits each (so a child's sums update by
    # replacing one group value per partition).
    nodes = [
        (
            state,
            blank,
            -1,
            packed[0],
            packed[1],
            packed[2],
            s1,
            s2,
            s3,
            sum(v << (5 * i) for i, v in enumerate(gv)),
        )
    ]
    # Heap entries are single ints packing (f, -g, node id): f in the
    # high bits, then 255 - g (so deeper nodes pop first at equal f),
    # then the node id.  Comparing ints is cheaper than tuples.
    heap = [(h0 << 35) | (255 << 27)]
    best = {state: 0}
    push = heapq.heappush
    pop = heapq.heappop
    tab = TAB
    tileinfo = TILEINFO
    neigh = NEIGH
    while heap:
        key = pop(heap)
        nid = key & 0x7FFFFFF
        g = 255 - ((key >> 27) & 255)
        state, blank, prev, p1, p2, p3, s1, s2, s3, gvp = nodes[nid]
        if best[state] < g:
            continue
        if max(s1, s2, s3) == 0:
            return g
        ng = g + 1
        for c in neigh[blank]:
            if c == prev:
                continue
            t = (state >> (4 * c)) & 15
            gi1, fs1, ns1, gi2, fs2, ns2, gi3, fs3, ns3 = tileinfo[t]
            bc = blank ^ c
            np1 = p1 ^ (bc << (fs1 + ns1))
            np2 = p2 ^ (bc << (fs2 + ns2))
            np3 = p3 ^ (bc << (fs3 + ns3))
            nv1 = tab[gi1][(np1 >> fs1) & 0xFFFFF]
            nv2 = tab[gi2][(np2 >> fs2) & 0xFFFFF]
            nv3 = tab[gi3][(np3 >> fs3) & 0xFFFFF]
            ns1v = s1 - ((gvp >> (5 * gi1)) & 31) + nv1
            ns2v = s2 - ((gvp >> (5 * gi2)) & 31) + nv2
            ns3v = s3 - ((gvp >> (5 * gi3)) & 31) + nv3
            ch = ns1v if ns1v > ns2v else ns2v
            if ns3v > ch:
                ch = ns3v
            nstate = state ^ (t << (4 * blank)) ^ (t << (4 * c))
            old = best.get(nstate)
            if old is not None and old <= ng:
                continue
            best[nstate] = ng
            ngv = (
                (gvp & ~(31 << (5 * gi1)) & ~(31 << (5 * gi2)) & ~(31 << (5 * gi3)))
                | (nv1 << (5 * gi1))
                | (nv2 << (5 * gi2))
                | (nv3 << (5 * gi3))
            )
            nodes.append((nstate, c, blank, np1, np2, np3, ns1v, ns2v, ns3v, ngv))
            push(heap, ((ng + ch) << 35) | ((255 - ng) << 27) | (len(nodes) - 1))
    return -1


def answers(data):
    nums = list(map(int, data.split()))
    # Only whole boards are answered; a trailing partial board (which
    # the graded format never contains) is ignored rather than
    # crashing the run.
    whole = len(nums) - (len(nums) % 16)
    return [solve(nums[i : i + 16]) for i in range(0, whole, 16)]


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    name = None
    if os.path.isdir(in_dir):
        for entry in sorted(os.listdir(in_dir)):
            if entry.endswith(".in"):
                name = entry
                break
    if name is None:
        data = sys.stdin.buffer.read()
        if data.split():
            sys.stdout.write("".join(f"{a}\n" for a in answers(data)))
        return
    with open(os.path.join(in_dir, name), "rb") as fh:
        data = fh.read()
    out = "".join(f"{a}\n" for a in answers(data))
    with open(os.path.join(out_dir, name[:-3] + ".out"), "w") as fh:
        fh.write(out)


if __name__ == "__main__":
    main()
