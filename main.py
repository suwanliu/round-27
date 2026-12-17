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

    # Give A and the earliest vehicles in the closure the highest bits.
    required.reverse()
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
                edges.append((bit, start, dest, step, start - origin, hi - dest, car == 65, span))
            bit <<= 2

    mask = bit - 1
    table = [None] * bit.bit_length()

    awake = 0
    for bit, start, dest, step, back, forth, target, span in edges:
        pos, neg = bit << 1, bit << 2
        change = 15 * bit

        if state & pos and board[dest] == 46:
            awake |= pos
        if state & neg and board[start] == 46:
            awake |= neg
        idx = pos.bit_length()
        # Moves into the newly vacant square, excluding the reversal.
        fp = enter[start] ^ neg
        fn = enter[dest] ^ pos
        # A right slide and any run longer than the vehicle always
        # qualify. Otherwise collect the first slides waiting on any
        # original square the run could free. The first square is
        # already covered by fp or fn. At most two more can follow.
        fcheck = bcheck = 0
        if forth > span or target:
            fcheck = mask
        elif forth:
            fcheck = enter[start + step]
            if forth > step:
                fcheck |= enter[start + 2 * step]
        if back > span:
            bcheck = mask
        elif back:
            bcheck = enter[dest - step]
            if back > step:
                bcheck |= enter[dest - 2 * step]
        table[idx] = (fcheck | fp, pos, change, mask ^ (enter[dest] | (3 * bit)), fp,
                      bit << 3 if forth else 0, cover[dest + step] if forth else 0)
        table[idx + 1] = (bcheck | fn, neg, change, mask ^ (enter[start] | (12 * bit)), fn,
                          bit if back else 0, cover[start - step] if back else 0)

    if not awake:
        return -1

    # FIFO search. A deferred move leaves todo but stays available
    # in sibling branches. An explored move sleeps in later branches
    # until its destination is occupied and becomes free again.
    # Store alternating state and available-move masks without tuples.
    layer = [state, awake]
    visited = {state}
    depth = 0
    while layer:
        depth += 1
        following = []
        it = iter(layer)
        for s, available in zip(it, it):
            todo = available
            while True:
                check, move, change, keep, wake, forward, obstacle = table[todo.bit_length()]
                # If only one vehicle could use this run, check its
                # direction too. An unconditional mask matches all of
                # s, which always has at least two bits per vehicle.
                need = s & check
                if not need or (need.bit_count() == 1
                                and not s & table[need.bit_length()][0]):
                    if todo == move:
                        break
                    todo ^= move
                    continue
                if forward:
                    options = (available & keep) | (s & wake)
                    if not s & obstacle:
                        options |= forward
                else:
                    if move == finish:
                        return depth
                    options = (available & keep) | need
                if options and (child := s ^ change) not in visited:
                    visited.add(child)
                    following.append(child)
                    following.append(options)
                if todo == move:
                    break
                todo ^= move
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
