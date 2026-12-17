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

The solver runs one breadth-first search with unit-cost edges. Two bits represent each placement, one per direction. Both directions between adjacent placements share an XOR mask. They use the same move-table builder, swapping the vacated and entering squares and negating the stride for the reverse direction. Remaining travel is measured as a nonnegative distance in board indices. The only occupancy changes occur at the entering and departing squares. Identical boards within one file share a result.

## Ordering the search

A has the highest bits. Among the remaining vehicles the search tries those whose initial top or left endpoint is nearest the central four cells first, using Manhattan distance. This prioritizes moves close to busy intersections. It affects which independent moves the search can skip later. The ordering is fixed for the board, with ties broken by the order of discovery in the closure.

## Why a slide can wait

Fix the board at the start of a shortest solution. For each direction, consider a straight run to the end of the vehicle's allowed interval, ignoring obstacles. Call a square a crossing if the run would enter it and later leave it. Only a two-cell car can do this. A three-slide run crosses its first destination. A four-slide run crosses its first two destinations.

Two cars can both cross the same square only in the central two-by-two area. Cars sharing a lane have at most two empty cells between them and the ends of the lane in total, so neither can cross a square. For perpendicular cars, the square must have room for two cells on either side along both axes. A four-slide run crosses either two central squares or no central squares.

For each direction the solver builds a mask of first slides by other vehicles that would use a square the run could free. This includes rivals wanting to enter a crossing. The mask also detects occupants of crossings. For A moving right or a four-slide run through the central area, the mask matches the entire position.

A legal slide is deferred if its mask has no match. If it has only one match, the solver also defers it when the matching direction has no match of its own on the fixed board. The first destination is empty for a legal slide. If a second crossing is occupied, the mask matches both bits of the occupant. Thus a single match always identifies a direction, and multiple matches automatically pass.

### Why these two tests preserve an optimum

Call a direction primary if at least one of these conditions holds.

- It advances A or its run crosses two central squares.
- A crossing is occupied on the fixed board.
- Another vehicle's first slide would enter a crossing and that rival direction has a nonempty match on the fixed board.

Every primary direction has a match. A legal primary direction passes both tests. In particular, occupancy of the second crossing suffices on its own.

Consider the first time a vehicle starts in a primary direction or any vehicle reverses. One of these events must occur because A must advance. Before this event, each vehicle moves monotonically. Any square it enters and later releases during this prefix was initially empty, since crossing an occupied square would have made the direction primary.

The event cannot be a reversal. The last outward slide and its reversal could be deleted if the freed square stayed empty. Otherwise a second vehicle entered that square and released it again before the reversal. That vehicle crossed it, so it was initially empty. The reversing vehicle must therefore also have crossed it. Such a double crossing is possible only in the central area. Neither car could have started a four-slide run there without being primary, so they crossed the same first destination. Each has a match from the other. That too makes both primary, a contradiction.

Now trace the primary vehicle's first slide back to the fixed board. If its destination was occupied, the occupant started earlier in a direction that would free that square. Its mask matches the waiting slide. Repeat with the occupant's first slide. Start times strictly decrease, so this chain terminates at a slide into an initially empty square.

Every direction on this chain has a match. The slide at the start of the chain therefore passes both tests. Its destination stayed empty until that slide. Any earlier vehicle using and leaving the square would have crossed it with a rival having a nonempty match, making it primary too early. The slide can thus move to the front of the solution. This gives a shortest solution beginning with a retained slide.

## Independent slides

At each position, order legal moves with deferred moves last, then by decreasing bit index within each group. Consider the first of all shortest solutions in this order. Every suffix is also first among shortest solutions from its starting position, so the argument above excludes deferred steps throughout. Deferred moves remain available for reconsideration in children.

Once a sibling has been explored, its slide can sleep in later siblings while its vehicle stays put and the destination remains free. A solution taking that slide while asleep could move it back to the earlier sibling, contradicting the chosen order. Occupying and then freeing its destination wakes the slide. Immediately undoing a vehicle's last slide before anyone has used the vacated square would only add two unnecessary steps.

Breadth-first search visits prefixes in increasing length and then in the chosen order. If the chosen solution reached a position already visited by another prefix, substituting that prefix would give a shorter or earlier solution with the same suffix. The search therefore preserves the first shortest solution. An empty frontier proves the exit is unreachable.

## Recognizing the last two slides

After the range reductions, take the rightmost square ahead of A that another retained vehicle can occupy. There is at least one such square because the initial path was blocked. Use it as the search goal. Every solution reaches this square, and from there A can immediately complete the remaining slides. Their number is fixed and included in the answer.

The opening check handles every start within two slides of the shortened goal. Either the way is clear or A needs one slide after a blocker moves one cell. Such a move also attains the independent lower bound for the full board.

For all other starts, test each newly discovered position for a two-slide finish. The last move must advance A. A shortest solution with two moves left has exactly two possibilities.

- A can advance twice. Its first slide must be available and the goal square must be empty.
- A is one square short and a blocker can clear that square in a single available slide. Reversing the directions of all slides that enter the goal gives the mask of slides that clear it.

A has the highest bits in each state, so numeric comparisons identify these placements. In the first case its right slide also has the highest possible move bit at that placement. The two checks always give a legal completion. In the first shortest solution described above, the first of the two slides is available when the prefix reaches this position. The check therefore finds a finish at that depth at the latest. Breadth-first discovery order makes the first match optimal.
