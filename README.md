# 15-puzzle optimal solver (make.fun bounty)

Finds the canonical shortest solution for each 15-puzzle board: the first
shortest move sequence in the order D, L, R, U.

[![make.fun bounty](https://make.fun/badge/u-hamsyh-15-puzzle-speedrun-fastest-optimal-solver-77b754af.svg)](https://make.fun/bounty/u-hamsyh-15-puzzle-speedrun-fastest-optimal-solver-77b754af)
[![rank](https://make.fun/badge/u-hamsyh-15-puzzle-speedrun-fastest-optimal-solver-77b754af/straightlinuxer/makefun-15puzzle-solver/rank.svg)](https://make.fun/bounty/u-hamsyh-15-puzzle-speedrun-fastest-optimal-solver-77b754af)
[![reward](https://make.fun/badge/u-hamsyh-15-puzzle-speedrun-fastest-optimal-solver-77b754af/straightlinuxer/makefun-15puzzle-solver/reward.svg)](https://make.fun/bounty/u-hamsyh-15-puzzle-speedrun-fastest-optimal-solver-77b754af)

## How it works

- **Additive pattern databases.** The tiles are split into four groups
  (`1-4`, `5-8`, `9-12`, `13-15`), and for each group a 0-1 breadth-first
  search over the positions of the blank plus that group's tiles stores the
  exact number of group-tile moves needed to gather them home. Summing the
  four tables (each move moves exactly one tile, so it is counted once) is
  an admissible estimate far stronger than Manhattan distance.
- **Goal ball.** A breadth-first ball of radius 13 around the goal is built
  once per run and shared by every board: inside it the exact distance is
  known, so a search that reaches it can finish immediately with the
  canonical continuation, and one that cannot reach the goal within the
  remaining budget is cut.
- **IDA\* with a transposition table.** Depth-first search tries moves in
  the order D, L, R, U, so the first solution found at the optimal depth is
  the canonical one. A per-iteration transposition table (Zobrist hashing)
  prunes states already reached with at least as much budget left, and the
  goal ball caps the depth.

The compressed tables in `pdb_data.txt` are generated from the same
definitions (zlib + base85, one table per line).

## Run

```
python3 main.py
```

Reads `/input/<id>.in` (or `$MAKEFUN_INPUT_DIR`) and writes
`/output/<id>.out` (or `$MAKEFUN_OUTPUT_DIR`): one line per board, the moves
as the capital letters U, D, L, R (an empty line for a solved board).
