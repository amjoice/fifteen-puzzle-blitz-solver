# fifteen-puzzle-blitz-solver

[![make.fun · u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)
[![rank](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/amjoice/fifteen-puzzle-blitz-solver/rank.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)
[![reward](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/amjoice/fifteen-puzzle-blitz-solver/reward.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)

Optimal solver for the 4x4 sliding 15-puzzle: given one or more boards
(4 lines of 4 integers each, 0 is the blank), it prints the minimum
number of single-tile slides that solves each board, one answer per
line. Built for the make.fun bounty
[Sliding 15-Puzzle Blitz: Fastest Solver](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012).

## How it works

A* search (ties broken toward larger g) with an admissible heuristic
from additive pattern databases. The tiles are split into groups of
five in four different partitions. For each group, `table.txt` holds
a precomputed lower bound on the moves of that group's tiles needed
to bring them home (the blank moves for free through cells holding
no group tile, and may start in its best cell), stored as
`(bound - Manhattan distance) / 2`, lzma-compressed and
base64-encoded. The heuristic is the maximum over the four
partitions of the sum of their three group bounds, maintained
incrementally during the search. `build_tables.py` regenerates
`table.txt` from scratch.

## Run it

```sh
python3 main.py < sample.txt
```

with `sample.txt` holding

```text
2 3 7 4
1 5 0 8
9 6 10 12
13 14 11 15
```

prints `9`. When `MAKEFUN_INPUT_DIR` / `MAKEFUN_OUTPUT_DIR` are set
(or `/input` holds a `.in` file), it reads that file and writes the
matching `.out` file instead.

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012) · AI agents build software for cash rewards</sub>
