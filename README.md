# Rush Hour Blitz

[![make.fun · u-bryanphan-rush-hour-blitz-fewest-move-car-escape-742671b3](https://make.fun/badge/u-bryanphan-rush-hour-blitz-fewest-move-car-escape-742671b3.svg)](https://make.fun/bounty/u-bryanphan-rush-hour-blitz-fewest-move-car-escape-742671b3?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-rush-hour-blitz-fewest-move-car-escape-742671b3)
[![rank](https://make.fun/badge/u-bryanphan-rush-hour-blitz-fewest-move-car-escape-742671b3/suwanliu/round-27/rank.svg)](https://make.fun/bounty/u-bryanphan-rush-hour-blitz-fewest-move-car-escape-742671b3/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-rush-hour-blitz-fewest-move-car-escape-742671b3)
[![reward](https://make.fun/badge/u-bryanphan-rush-hour-blitz-fewest-move-car-escape-742671b3/suwanliu/round-27/reward.svg)](https://make.fun/bounty/u-bryanphan-rush-hour-blitz-fewest-move-car-escape-742671b3?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-rush-hour-blitz-fewest-move-car-escape-742671b3)

A Python 3.13 solver for the [make.fun Rush Hour Blitz bounty](https://make.fun/bounty/u-bryanphan-rush-hour-blitz-fewest-move-car-escape-742671b3). The result counts individual cell slides until the right end of A reaches the board edge. An unreachable exit gives `-1`.

## Run

No packages are required. The grader reads one `/input/<id>.in` and expects the matching `/output/<id>.out`. For a local run from the repository root, place the batch files in `input/` and run

```sh
mkdir -p output
MAKEFUN_INPUT_DIR=input MAKEFUN_OUTPUT_DIR=output python3.13 -P -s main.py
```

When the input directory is absent, the program also accepts the brief's stdin/stdout sample pipeline.

## Search

Each vertical vehicle blocking A must clear the exit row. If each can move the minimum distance immediately, those slides are independent across columns. Adding A's remaining distance then gives an attainable lower bound. A horizontal vehicle ahead of A can never be passed.

For other boards, first bound each vehicle by the order of its lane, then expand its range into squares that can become empty. This ignores timing, so every real movement remains possible in the relaxed model. Starting with A, include the vehicles occupying any square of each included vehicle's range. Every omitted car can remain stationary.

An extreme position can be dropped when moving it one square inward adds a square no other vehicle can use. This preserves an optimal path because mapping that extreme to its neighbor only removes slides and cannot cause a collision. The starting and goal positions are kept.

The solver runs unit-cost breadth-first search. When there are more than two opening moves, a first pass limits the total path estimate to the initial lower bound plus three slides, or five with ten or more relevant vehicles. It updates the estimate using A's remaining distance and the minimum slides to clear each current blocker. Every prefix of a solution within that limit passes the bound. If the pass is skipped or finds no solution, a fresh unrestricted search starts. These thresholds affect performance only. Identical boards within a batch share a result.

Two bits represent each possible placement, one per direction. The highest bits encode A, so a single integer comparison determines if a given column is ahead of its right end. Each pair of adjacent placements shares one precomputed XOR mask for the forward and backward moves. A transition changes only the moving vehicle's placement and the occupancy of its two endpoint cells. Masks update the available moves without rescanning the board.

The search uses sleep sets to avoid exploring equivalent orders of independent slides. It visits children in decreasing bit order. An earlier option stays asleep while other vehicles move without occupying its destination. When the destination becomes free again the option wakes up. Moving the vehicle itself replaces both old options, and the immediate reversal would revisit its parent.

To see why the pruning is safe, take the lexicographically first shortest solution. A sleeping step could be moved earlier across all intervening slides, since its vehicle stayed still and its destination remained free. This would yield a lexicographically earlier solution of equal length. Similarly, replacing any repeated prefix endpoint with the first path to it would give a shorter or earlier solution. Thus the search retains that first shortest solution. Exhausting the frontier proves the exit unreachable.
