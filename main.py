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

    # Each placement has two bits, one for each direction. Both bits
    # are set in the position key. An enabled move uses just one.
    cover = [0] * 36
    enter = [0] * 36
    placements = []
    state = 0
    for car in required:
        cell, end, step, _, _, origin, hi = cars[car]
        span = end - cell
        count = 1 + (hi - origin - span) // step
        base = 1 << (2 * len(placements))
        state |= 3 * base << (2 * ((cell - origin) // step))

        # Lower bound: remaining slides of A plus each vertical
        # blocker's distance to clear row 2, only while ahead of A.
        if car == 65:
            # Rightward move from the penultimate placement.
            finish = base << (2 * count - 3)
            costs = range(count - 1, -1, -1)
            ahead = -1
            first_x = origin - 12
            a_mask = (1 << (2 * count)) - 1
        elif step == 6 and origin % 6 > first_x + 1:
            col = origin % 6
            ahead = a_mask & ((1 << (2 * (col - 1 - first_x))) - 1)
            costs = []
            for row in range(origin // 6, origin // 6 + count):
                if row <= 2 <= row + span // 6:
                    costs.append(1 if span == 6 else 3 - row)
                else:
                    costs.append(0)
        else:
            costs = [0] * count
            ahead = 0
        for i in range(count):
            bit = base << (2 * i)
            start = origin + i * step
            stop = start + span
            for c in range(start, stop + 1, step):
                cover[c] |= bit
            if i:
                enter[start - step] |= bit
            if i + 1 < count:
                enter[stop + step] |= 2 * bit
            placements.append((bit, start, stop, step, i, count, costs, ahead))

    # Index transitions by the bit length of their direction bit.
    # Only one square becomes empty and only one becomes occupied.
    table = [None] * (2 * len(placements) + 1)
    awake = 0
    for bit, start, stop, step, i, count, costs, ahead in placements:
        for sign in (-1, 1):
            j = i + sign
            if not 0 <= j < count:
                continue
            if sign < 0:
                move = bit
                dest = start - step
                vacated = stop
                after = bit >> 2
                forward = after if j else 0
            else:
                move = bit * 2
                dest = stop + step
                vacated = start
                after = bit << 2
                forward = after * 2 if j + 1 < count else 0
            if state & move and not state & cover[dest]:
                awake |= move
            # Higher bits were explored first. Keep only lower choices
            # that neither move this car nor enter the occupied cell.
            keep = (move - 1) & ~(enter[dest] | (3 * bit))
            wake = enter[vacated] & ~(3 * after)
            obstacle = cover[dest + sign * step] if forward else 0
            table[move.bit_length()] = (move, 3 * (bit | after), keep, wake,
                                        forward, obstacle, costs[j] - costs[i], ahead)

    # First try paths up to five slides beyond the lower bound. Slack
    # changes by -1 minus the change in the bound. Passing a column
    # cannot change a blocker contribution: the crossing cell is empty.
    # A miss always restarts with unrestricted BFS below.
    layer = [(state, awake, 5)]
    visited = {state}
    depth = 0
    while layer:
        depth += 1
        following = []
        for s, available, slack in layer:
            while available:
                (move, change, keep, wake, forward, obstacle,
                 delta, ahead) = table[available.bit_length()]
                available ^= move
                left = slack - 1
                if delta and ahead & s:
                    left -= delta
                if left < 0:
                    continue
                child = s ^ change
                if move == finish:
                    return depth
                options = (available & keep) | (s & wake)
                if forward and not s & obstacle:
                    options |= forward
                if options and child not in visited:
                    visited.add(child)
                    following.append((child, options, left))
        layer = following

    # FIFO breadth first, with a fixed move order at each node. An
    # earlier sibling can be skipped in later branches as long as its
    # move stays enabled: it commutes to the front of that suffix,
    # producing an earlier path of the same length to the same board.
    layer = [(state, awake)]
    visited = {state}
    depth = 0
    while layer:
        depth += 1
        following = []
        for s, available in layer:
            while available:
                move, change, keep, wake, forward, obstacle, _, _ = table[available.bit_length()]
                available ^= move
                child = s ^ change
                if move == finish:
                    return depth
                options = (available & keep) | (s & wake)
                if forward and not s & obstacle:
                    options |= forward
                if options and child not in visited:
                    visited.add(child)
                    following.append((child, options))
        layer = following
    return -1


def solve(data):
    rows = data.split()
    answers = [str(distance(b"".join(rows[i:i + 6])))
               for i in range(1, 6 * int(rows[0]) + 1, 6)]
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
