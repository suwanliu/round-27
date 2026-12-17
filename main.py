"""Minimum unit-slide distance on a six by six board."""
import os


def distance(board):
    # Cheapest exits in distinct columns are independent. A truck
    # of length three can only leave row 2 by moving down.
    x = board.index(65)
    lower = 16 - x
    for cell in range(x + 2, 18):
        car = board[cell]
        if car != 46:
            top = board.index(car)
            bottom = board.rindex(car)
            if bottom - top < 6:
                return -1
            if bottom - top == 6:
                if board[top - 6 if cell == bottom else bottom + 6] != 46:
                    break
                lower += 1
            else:
                n = (cell - top) // 6 + 1
                if board[bottom + 6::6] != b"." * n:
                    break
                lower += n
    else:
        return lower

    # Scan in lane order. Reserve room for the adjacent vehicle
    # on each side. Three vehicles in a lane fill it completely.
    cars = {}
    lanes = [None] * 12
    holes = [False] * 36
    for cell, car in enumerate(board):
        if car == 46:
            holes[cell] = True
        elif car not in cars:
            end = board.rindex(car)
            if end - cell < 3:
                step = 1
                row = cell // 6
                start = row * 6
                if start == 12 and cell > x:
                    return -1
                lane = row + 6
            else:
                step = 6
                lane = start = cell % 6
            limit = start + 5 * step
            left = lanes[lane]
            if left:
                left[4] -= end - cell + step
                start = left[3] + left[1] - left[0] + step
            lanes[lane] = cars[car] = [cell, end, step, start, limit, cell, end]

    # Relax timing: a square that might ever be empty stays available.
    # Every real slide is represented, even when the relaxation also
    # admits mutually incompatible slides.
    changed = True
    while changed:
        changed = False
        for info in cars.values():
            cell, end, step, start, limit, lo, hi = info
            while lo > start and holes[lo - step]:
                holes[lo + end - cell] = True
                lo -= step
                changed = True
            while hi < limit and holes[hi + step]:
                holes[hi - end + cell] = True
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

    # Stop at the last square another retained vehicle can occupy.
    # The remaining slides of A have a fixed cost. At least one
    # initial blocker remains, or the opening check already returned.
    goal = 17
    while busy[goal] == 1:
        goal -= 1
    cars[65][6] = goal

    # The highest bit moves first. Keep A highest, then prefer cars
    # whose first cell is near the middle. Each digit below is four
    # minus the Manhattan distance to the nearest central square.
    # Preserve closure order for ties when processing high bits first.
    required.reverse()
    required.sort(key=lambda c: "5" if c == 65 else
                  "012210123321234432234432123321012210"[cars[c][0]])
    enter = [0] * 36
    cover = [0] * 36
    edges = []
    state = 0
    awake = 0
    bit = 1
    for car in required:
        cell, end, step, _, _, origin, hi = cars[car]
        span = end - cell
        last = hi - span
        offset = bit << (2 * ((cell - origin) // step))
        state |= 3 * offset
        if cell > origin and board[cell - step] == 46:
            awake |= offset
        if end < hi and board[end + step] == 46:
            awake |= offset << 1
        for start in range(origin, last + 1, step):
            stop = start + span
            cover[start] |= bit
            cover[stop] |= bit
            if span != step:
                cover[start + step] |= bit
            if start < last:
                # Both directions use the same pair of placements.
                dest = stop + step
                pos, neg = bit << 1, bit << 2
                enter[dest] |= pos
                enter[start] |= neg
                change = 15 * bit
                edges.append((pos, neg, change, start, dest, step, hi - dest,
                              3 * bit, bit << 3, car == 65, span))
                edges.append((neg, pos, change, dest, start, -step, start - origin,
                              12 * bit, bit, False, span))
            bit <<= 2

    # A owns the highest pairs. Its final placement starts at bit >> 2.
    # One cell short of the goal, its low bit is bit >> 4. Two short,
    # its right slide is bit >> 5. If that placement is out of range,
    # the one-left comparison always succeeds first.
    one_left = bit >> 4
    advance = bit >> 5
    mask = bit - 1
    table = [None] * bit.bit_length()

    # Each record describes a slide from its vacated square to its
    # entering square. The stride is signed. Remaining travel and span
    # are nonnegative distances in board indices in either direction.
    for move, reverse, change, src, dst, step, left, pair, more, target, span in edges:
        wake = enter[src] ^ reverse
        check = wake
        if target:
            check = mask
        elif left > span:
            check |= enter[src + step] | (enter[dst] ^ move) | cover[dst]
            # Only a two-cell car can cross two squares. Occupancy
            # of the second matches both bits of the blocking car.
            if left == 3 * span:
                z = dst + step
                check |= mask if z in (14, 15, 20, 21) else enter[z] | (3 * cover[z])
        elif left:
            check |= enter[src + step]
            if left > abs(step):
                check |= enter[src + 2 * step]
        table[move.bit_length()] = (check, move, change, mask ^ (enter[dst] | pair),
                                    wake, more if left else 0, cover[dst + step] if left else 0)

    # Each slide and its inverse occupy adjacent bits. Swap each pair
    # to turn moves entering the goal into moves that would clear it.
    entrants = enter[goal]
    even = mask // 3
    clearing = ((entrants << 1) & even) | ((entrants & even) >> 1)
    terminal = cover[goal]

    # FIFO search. A deferred move leaves todo but stays available
    # in sibling branches. An explored move sleeps in later branches
    # until its destination is occupied and becomes free again.
    layer = [(state, awake)]
    visited = {state}
    # Count the two finishing moves and the uncontested tail up front.
    # The opening check handled every case with at most two moves
    # to the shortened goal, so we test only newly reached states.
    depth = 2 + (17 - goal)
    while layer:
        depth += 1
        following = []
        for s, available in layer:
            todo = available
            while todo:
                check, move, change, keep, wake, forward, obstacle = table[todo.bit_length()]
                # The first destination is empty, and occupancy of a
                # second crossing sets two bits. A lone match is a
                # waiter or rival. Check its mask once as well.
                need = s & check
                if need and (need.bit_count() != 1 or s & table[need.bit_length()][0]):
                    if forward:
                        options = (available & keep) | (s & wake)
                        if not s & obstacle:
                            options |= forward
                    else:
                        options = (available & keep) | need
                    if options and (child := s ^ change) not in visited:
                        # Either clear the last square and advance A,
                        # or advance A twice through empty squares.
                        if child >= advance:
                            if child >= one_left:
                                if options & clearing:
                                    return depth
                            elif options >= advance and not child & terminal:
                                return depth
                        visited.add(child)
                        following.append((child, options))
                    available ^= move
                todo ^= move
        layer = following
    return -1


def solve(data):
    rows = data.split()
    cache = {}
    answers = []
    for i in range(1, 6 * int(rows[0]) + 1, 6):
        board = b"".join(rows[i:i + 6])
        if board not in cache:
            cache[board] = str(distance(board))
        answers.append(cache[board])
    return "\n".join(answers) + "\n"


if __name__ == "__main__":
    inputs = os.getenv("MAKEFUN_INPUT_DIR", "/input")
    if os.path.isdir(inputs):
        outputs = os.getenv("MAKEFUN_OUTPUT_DIR", "/output")
        for name in os.listdir(inputs):
            if name.endswith(".in"):
                with open(inputs + "/" + name, "rb") as src:
                    answer = solve(src.read())
                with open(outputs + "/" + name[:-3] + ".out", "wb") as dst:
                    dst.write(answer.encode())
    else:
        import sys
        sys.stdout.write(solve(sys.stdin.buffer.read()))
