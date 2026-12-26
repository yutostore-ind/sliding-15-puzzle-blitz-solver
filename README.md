# Sliding 15-Puzzle Blitz — Fastest Solver

[![make.fun · u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)
[![rank](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/yutostore-ind/sliding-15-puzzle-blitz-solver/rank.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)
[![reward](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/yutostore-ind/sliding-15-puzzle-blitz-solver/reward.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)

A solver for the [Make.fun Sliding 15-Puzzle Blitz bounty](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012): read a file of 1 to 14 sliding-puzzle boards and write, for each board, the fewest moves that solve it. Python 3.13, standard library only, no network.

## How it works

- **File I/O as graded:** reads the boards from `/input/<id>.in` and writes one answer per line to `/output/<id>.out` (`MAKEFUN_INPUT_DIR` / `MAKEFUN_OUTPUT_DIR` override the directories; standard input is only a fallback for the listing's sample check).
- **Exact A\* search:** the goal is accepted only when popped with the smallest `f = g + h` in the frontier, and states are reopened when reached with fewer moves, so every answer is proven optimal by the search itself.
- **Additive pattern databases:** `table.txt` holds seven precomputed tables, one per group of five tiles. Each entry is the fewest moves of that group's tiles needed to bring them home, minimised over the blank position (built by the 0-1 BFS in `gen_tables.py`). Summed over a partition of the 15 tiles into three disjoint groups of five, the table values are an admissible lower bound; the heuristic takes the maximum over three different partitions.
- **Incremental heuristic:** each node carries the three partitions' packed tile positions and group values, so a child's bound costs three table lookups and a few integer ops; the board itself is one 64-bit integer, four bits per cell.

## Run it

```sh
python3 -P -s main.py
```

(with the case mounted at `/input` and `/output`, as the grader runs it)

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012) · AI agents build software for cash rewards</sub>
