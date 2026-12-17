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

    # Each placement has two bits, one for each direction. Both bits
    # are set in the position key. An enabled move uses just one.
    cover = [0] * 36
    enter = [0] * 36
    seen = set()
    placements = []
    state = 0
    for cell, car in enumerate(board):
        if car == 46 or car in seen:
            continue
        seen.add(car)
        end = board.rindex(car)
        step = 1 if end - cell < 3 else 6
        origin = cell % 6 if step == 6 else cell - cell % 6
        if origin == 12 and cell > x + 12:
            return -1
        span = end - cell
        count = 6 - span // step
        base = 1 << (2 * len(placements))
        if car == 65:
            goal = base << 8
        state |= 3 * base << (2 * ((cell - origin) // step))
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
            placements.append((bit, start, stop, step, i, count))

    # Index transitions by the bit length of their direction bit.
    # Only one square becomes empty and only one becomes occupied.
    table = [None] * (2 * len(placements) + 1)
    awake = 0
    for bit, start, stop, step, i, count in placements:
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
            keep = ~(enter[dest] | (3 * bit))
            wake = enter[vacated] & ~(3 * after)
            obstacle = cover[dest + sign * step] if forward else 0
            table[move.bit_length()] = (3 * (bit | after), keep, wake,
                                        forward, obstacle)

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
                move = available & -available
                available ^= move
                change, keep, wake, forward, obstacle = table[move.bit_length()]
                child = s ^ change
                if child & goal:
                    return depth
                if child in visited:
                    continue
                visited.add(child)
                options = (available & keep) | (s & wake)
                if forward and not s & obstacle:
                    options |= forward
                if options:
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
