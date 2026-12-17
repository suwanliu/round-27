"""Minimum unit-slide distance on a six by six board."""
import os


def distance(board):
    x = board.index(65) - 12
    gap = 4 - x
    if not gap or board[14 + x:18] == b"." * gap:
        return gap

    # The independent lower bound is exact if each blocker can make
    # its cheapest exit immediately. Vertical paths in distinct columns
    # are disjoint. A length-three truck can only clear row 2 downward.
    lower = gap
    for cell in range(14 + x, 18):
        car = board[cell]
        if car == 46:
            continue
        top = board.index(car)
        bottom = board.rindex(car)
        if bottom - top < 6:
            return -1
        if bottom - top == 6:
            dest = top - 6 if cell == bottom else bottom + 6
            if board[dest] != 46:
                break
            lower += 1
        else:
            if any(board[c] != 46 for c in range(bottom + 6, 36, 6)):
                break
            lower += (cell - top) // 6 + 1
    else:
        return lower

    cars = {}
    lanes = {}
    holes = set()
    for cell, car in enumerate(board):
        if car == 46:
            holes.add(cell)
        elif car not in cars:
            end = board.rindex(car)
            step = 1 if end - cell < 3 else 6
            start = cell % 6 if step == 6 else cell - cell % 6
            if start == 12 and cell > 12 + x:
                return -1
            # Original endpoints, stride, lane bounds, reachable endpoints.
            info = [cell, end, step, start, start + step * 5, cell, end]
            cars[car] = info
            lanes.setdefault((start, step), []).append(info)

    # Vehicles sharing a lane can never exchange places. Pack them
    # against each end to bound each vehicle's swept interval.
    for lane in lanes.values():
        if len(lane) > 1:
            for left, right in zip(lane, lane[1:]):
                right[3] = left[3] + left[1] - left[0] + left[2]
            for i in range(len(lane) - 1, 0, -1):
                right = lane[i]
                lane[i - 1][4] = right[4] - (right[1] - right[0]) - right[2]

    # Relax timing: a square that might ever be empty stays available.
    # Every real slide is represented, even when the relaxation also
    # admits mutually incompatible slides.
    changed = True
    while changed:
        changed = False
        for info in cars.values():
            cell, end, step, start, limit, lo, hi = info
            while lo > start and lo - step in holes:
                holes.add(lo + end - cell)
                lo -= step
                changed = True
            while hi < limit and hi + step in holes:
                holes.add(hi - end + cell)
                hi += step
                changed = True
            info[5], info[6] = lo, hi
    if cars[65][6] < 17:
        return -1

    # Vehicles outside this closure can stay at their original locations.
    required = [65]
    busy = [0] * 36
    for car in required:
        _, _, step, _, _, lo, hi = cars[car]
        for q in range(lo, hi + 1, step):
            busy[q] += 1
            other = board[q]
            if other != 46 and other not in required:
                required.append(other)

    # Clamp an extreme placement to its neighbor if the sole square
    # added by that substitution is unreachable by every other vehicle.
    # Projecting a solution this way only deletes steps. Keep the start
    # and the exit. Shrinking one interval can make others shrinkable.
    changed = True
    while changed:
        changed = False
        for car in required:
            info = cars[car]
            cell, end, step, _, _, lo, hi = info
            span = end - cell
            while lo < cell and busy[lo + span + step] == 1:
                busy[lo] -= 1
                lo += step
                changed = True
            while hi > end and car != 65 and busy[hi - span - step] == 1:
                busy[hi] -= 1
                hi -= step
                changed = True
            info[5], info[6] = lo, hi

    # Take A's moves first, then consider the other vehicles in board
    # order. A occupies the high bits of the packed position.
    required.remove(65)
    required.sort(key=board.index, reverse=True)
    required.append(65)
    enter = [0] * 36
    cover = [0] * 36
    edges = []
    state = 0
    bit = 1
    for car in required:
        cell, end, step, _, _, origin, hi = cars[car]
        span = end - cell
        last = hi - span
        state |= (3 * bit) << (2 * ((cell - origin) // step))
        if car == 65:
            finish = bit << (2 * (last - origin) - 1)
            # below[c] exceeds the packed state exactly when column c
            # lies ahead of A. Its first possible right end is origin-11.
            below = [bit << (2 * max(0, c + 11 - origin)) for c in range(6)]
        for start in range(origin, last + 1, step):
            stop = start + span
            cover[start] |= bit
            cover[stop] |= bit
            if span != step:
                cover[start + step] |= bit
            if start < last:
                # Both directions use the same pair of placements.
                dest = stop + step
                enter[dest] |= bit << 1
                enter[start] |= bit << 2
                if car == 65 or span == 12:
                    delta = -1
                elif step == 6:
                    delta = (14 <= dest < 18) - (14 <= start < 18)
                else:
                    delta = 0
                edges.append((bit, start, dest, step, start > origin, dest < hi, delta))
            bit <<= 2

    table = [None] * bit.bit_length()
    awake = 0
    for bit, start, dest, step, back, forth, delta in edges:
        pos, neg = bit << 1, bit << 2
        change = 15 * bit
        if state & pos and not state & cover[dest]:
            awake |= pos
        if state & neg and not state & cover[start]:
            awake |= neg
        # The bound counts vertical blockers only ahead of A. For
        # horizontal moves only A has nonzero delta, always counted.
        threshold = below[start % 6] if step == 6 else below[5]
        idx = pos.bit_length()
        # Keep lower-priority independent moves. Wake entrants to the
        # vacated square except the immediate reversal of this slide.
        table[idx] = (pos, change, (bit - 1) & ~enter[dest], enter[start] ^ neg,
                      bit << 3 if forth else 0, cover[dest + step] if forth else 0,
                      delta, threshold)
        table[idx + 1] = (neg, change, (neg - 1) & ~enter[start], enter[dest] ^ pos,
                          bit if back else 0, cover[start - step] if back else 0,
                          -delta, threshold)

    # First try paths up to five slides beyond the lower bound. Slack
    # changes by -1 minus the change in the bound. Passing a column
    # cannot change a blocker contribution: the crossing cell is empty.
    # A miss always restarts with unrestricted BFS below.
    if not awake:
        return -1
    margin = 5 if len(required) >= 10 else 3
    layer = [(state, awake, margin)] if awake.bit_count() > 2 else []
    visited = {state}
    depth = 0
    while layer:
        depth += 1
        following = []
        for s, available, slack in layer:
            while available:
                (move, change, keep, wake, forward, obstacle,
                 cost, threshold) = table[available.bit_length()]
                available ^= move
                left = slack - 1
                if cost and s < threshold:
                    left -= cost
                if left < 0:
                    continue
                if move == finish:
                    return depth
                options = (available & keep) | (s & wake)
                if forward and not s & obstacle:
                    options |= forward
                if options and (child := s ^ change) not in visited:
                    visited.add(child)
                    following.append((child, options, left))
        layer = following

    # FIFO breadth first, with a fixed move order at each node. An
    # earlier sibling can be skipped in later branches as long as its
    # move stays enabled: it commutes to the front of that suffix,
    # producing an earlier path of the same length to the same board.
    # Store alternating state and available-move masks without tuples.
    layer = [state, awake]
    visited = {state}
    depth = 0
    while layer:
        depth += 1
        following = []
        it = iter(layer)
        for s in it:
            available = next(it)
            while True:
                move, change, keep, wake, forward, obstacle, _, _ = table[available.bit_length()]
                if move == finish:
                    return depth
                options = (available & keep) | (s & wake)
                if forward and not s & obstacle:
                    options |= forward
                if options and (child := s ^ change) not in visited:
                    visited.add(child)
                    following.append(child)
                    following.append(options)
                if available == move:
                    break
                available ^= move
        layer = following
    return -1


def solve(data):
    rows = data.split()
    answers = []
    cache = {}
    for i in range(1, 6 * int(rows[0]) + 1, 6):
        board = b"".join(rows[i:i + 6])
        if board not in cache:
            cache[board] = str(distance(board))
        answers.append(cache[board])
    return "\n".join(answers) + "\n"


def main():
    inputs = os.getenv("MAKEFUN_INPUT_DIR", "/input")
    outputs = os.getenv("MAKEFUN_OUTPUT_DIR", "/output")
    if not os.path.isdir(inputs):
        # Local sample pipeline from the brief.
        import sys
        sys.stdout.write(solve(sys.stdin.buffer.read()))
        return
    for name in os.listdir(inputs):
        if name.endswith(".in"):
            with open(os.path.join(inputs, name), "rb") as source:
                answer = solve(source.read())
            with open(os.path.join(outputs, name[:-3] + ".out"), "w") as dest:
                dest.write(answer)


if __name__ == "__main__":
    main()
