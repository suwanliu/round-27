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

The solver runs one breadth-first search with unit-cost edges. Two bits represent each placement, one per direction. Each pair of adjacent placements shares an XOR mask for both slides. The only occupancy changes occur at the entering and departing squares. Identical boards within one file share a result.

## Why a slide can wait

Fix the current board. Measure each direction's remaining travel from this board to the corresponding end of the vehicle's interval, ignoring obstacles. Always consider a rightward move of A and any direction with more travel than the length of its vehicle. Call these directions primary. A longer run can enter an intersection and leave it again.

For each other direction, collect the first slides of other vehicles that would enter one of the squares this run can free. These are its waiters. Defer the move if there is no waiter, or if the only waiter is itself a nonprimary direction with no waiter. This second check is made on the same board. Multiple waiters are kept without further checks.

To justify the rule, take any shortest solution from the fixed board. Stop at the first primary move or the first reversal by any vehicle, whichever comes first. Such a point exists because A must advance. Before it, each vehicle moves monotonically by at most its own length. Every square it releases belonged to it on the fixed board. Consequently, a vehicle entering a new square cannot release it again during this prefix.

The stopping move cannot be a reversal. The square it would reenter has been empty since that vehicle's previous slide, since anyone else entering it would still be there. Deleting both slides would leave every intervening move legal and shorten the solution. Thus the stopping move is a primary direction and is that vehicle's first slide.

Trace the first slide of this primary vehicle back to the fixed board. If its destination was occupied there, the occupant must have started earlier in a direction that could free the square. The primary slide is a waiter of that earlier direction. Repeat with the occupant's first slide. First-move times strictly decrease, so the chain ends with a slide into an initially empty square. That square stayed empty until this slide, which can therefore be moved to the front. It either is primary or starts a chain of waiters ending in a primary direction. Both checks retain it. Hence there is always a shortest solution beginning with a retained slide.

## Independent slides

At each position, order legal moves with deferred moves last, then by decreasing bit index within each group. Consider the first of all shortest solutions in this order. Every suffix is also first among shortest solutions from its starting position, so the argument above excludes deferred steps throughout. Deferred moves remain available for reconsideration in children.

Once a sibling has been explored, its slide can sleep in later siblings while its vehicle stays put and the destination remains free. A solution taking that slide while asleep could move it back to the earlier sibling, contradicting the chosen order. Occupying and then freeing its destination wakes the slide. Immediately undoing a vehicle's last slide before anyone has used the vacated square would only add two unnecessary steps.

Breadth-first search visits prefixes in increasing length and then in the chosen order. If the chosen solution reached a position already visited by another prefix, substituting that prefix would give a shorter or earlier solution with the same suffix. The search therefore preserves the first shortest solution. An empty frontier proves the exit is unreachable.
