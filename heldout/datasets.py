"""Deterministic inputs with hand-calculated and independent reference answers."""

from dataclasses import dataclass
from itertools import groupby
from random import Random

SEED = 20261219


@dataclass(frozen=True)
class Case:
    stdin: bytes
    initial: bytes
    edited: bytes


def lines(rows):
    return "".join(f"{row}\n" for row in rows).encode()


def case(data, initial, extra):
    return Case(data, lines(initial), lines((*initial, extra)))


def maintenance(size, seed):
    rng = Random(seed)
    intervals = []
    start = -size // 3
    for _ in range(size):
        start += rng.randrange(0, 21)
        intervals.append((start, start + rng.randrange(1, 24)))
    events = [(start, 1) for start, _ in intervals] + [(end, -1) for _, end in intervals]
    occupancy = blocks = occupied = longest = 0
    previous = events[0][0]
    for tick, same_tick in groupby(sorted(events), key=lambda event: event[0]):
        prior = occupancy
        occupancy += sum(delta for _, delta in same_tick)
        if prior == 0 and occupancy > 0:
            if blocks:
                longest = max(longest, tick - previous)
            previous = tick
            blocks += 1
        elif occupancy == 0 and prior > 0:
            occupied += tick - previous
            previous = tick
    return case(lines(f"{start} {end}" for start, end in intervals), (occupied, blocks), longest)


def flood_map(width, height, seed):
    rng = Random(seed)
    grid = [
        bytes((rng.randrange(100) < (60 if (y // 19 + x // 31) % 3 else 31)) for x in range(width))
        for y in range(height)
    ]
    parents = [-1] * (width * height)
    areas = [0] * len(parents)
    perimeters = [0] * len(parents)

    def root(cell):
        while parents[cell] != cell:
            parents[cell] = parents[parents[cell]]
            cell = parents[cell]
        return cell

    for y, row in enumerate(grid):
        for x, flooded in enumerate(row):
            if not flooded:
                continue
            cell = y * width + x
            parents[cell] = cell
            areas[cell] = 1
            perimeters[cell] = 4
            for neighbor in (cell - 1 if x else -1, cell - width if y else -1):
                if neighbor < 0 or parents[neighbor] < 0:
                    continue
                current, prior = root(cell), root(neighbor)
                if current != prior:
                    if areas[current] < areas[prior]:
                        current, prior = prior, current
                    parents[prior] = current
                    areas[current] += areas[prior]
                    perimeters[current] += perimeters[prior]
                perimeters[current] -= 2

    roots = [cell for cell, parent in enumerate(parents) if cell == parent]
    data = lines([width, *(" ".join(map(str, row)) for row in grid)])
    return case(data, (len(roots), max(areas[cell] for cell in roots)), max(perimeters[cell] for cell in roots))


def trace_spans(nodes, seed):
    rng = Random(seed)
    labels = ("render", "render", "render", "rènder", "Render", "ingest", "émettre", "索引", "save")
    time = -nodes
    peak = total = longest = 0
    rows = []

    def visit(remaining, depth):
        nonlocal time, peak, total, longest
        label = rng.choice(labels)
        begin = time
        rows.append(f"{begin} +{label}")
        peak = max(peak, depth)
        children = 0
        unused = remaining - 1
        for _ in range(rng.randrange(0, 5)):
            if not unused:
                break
            subtree = rng.randrange(1, min(unused, 10) + 1)
            time += rng.randrange(0, 4)
            children += visit(subtree, depth + 1)
            unused -= subtree
        time += rng.randrange(0, 8)
        rows.append(f"{time} -{label}")
        inclusive = time - begin
        if label == "render":
            exclusive = inclusive - children
            total += exclusive
            longest = max(longest, exclusive)
        return inclusive

    while len(rows) < nodes * 2:
        time += rng.randrange(0, 5)
        visit(min(nodes - len(rows) // 2, rng.randrange(1, 128)), 1)
    return case(lines(rows), (peak, total), longest)


def tariffs(tiers, shipments, seed):
    rng = Random(seed)
    thresholds = [0]
    for _ in range(tiers - 1):
        thresholds.append(thresholds[-1] + rng.randrange(1, 31))
    fees = [rng.randrange(-41, 100_001) for _ in thresholds]
    weights = [
        rng.choice(thresholds) if i % 11 == 0 else rng.randrange(thresholds[-1] + 1_000)
        for i in range(shipments)
    ]
    total = highest = tier = 0
    for weight in sorted(weights):
        while tier + 1 < tiers and thresholds[tier + 1] <= weight:
            tier += 1
        total += fees[tier]
        highest += tier == tiers - 1
    data = lines([tiers, *(f"{threshold} {fee}" for threshold, fee in zip(thresholds, fees)), *weights])
    return case(data, (total,), highest)


def datasets():
    yield "maintenance", {
        "empty": case(b"", (0, 0), 0),
        "overlap-touching-gap": case(b"-9 -4\n-9 -8\n-5 0\n0 4\n7 10\n8 9\n15 16", (17, 3), 5),
        "i64-ticks": case(b"-6000000000 -5000000000\n5000000000 7000000000\n", (3_000_000_000, 2), 10_000_000_000),
        "small": maintenance(1_000, SEED),
        "large": maintenance(900_000, SEED + 1),
    }
    yield "flood_map", {
        "empty": case(b"3\n", (0, 0), 0),
        "dry": case(b"3\n0 0 0\n0 0 0", (0, 0), 0),
        "diagonals": case(b"3\n1 0 1\n0 1 0\n1 0 1", (5, 1), 4),
        "hole-and-boundary": case(b"5\n1 1 1 0 1\n1 0 1 0 1\n1 1 1 0 0\n", (2, 8), 16),
        "area-and-perimeter-winners": case(
            b"8\n1 1 1 0 1 1 1 1\n1 1 1 0 0 0 0 1\n1 1 1 0 0 1 1 1", (2, 9), 18,
        ),
        "one-column": case(b"1\n1\n1\n0\n1", (2, 2), 6),
        "small": flood_map(31, 25, SEED + 2),
        "large": flood_map(1_173, 1_001, SEED + 3),
    }
    yield "trace_spans", {
        "empty": case(b"", (0, 0), 0),
        "nested-reentry": case(
            b"-5 +render\n0 +render\n3 -render\n3 +Render\n9 -Render\n11 -render\n12 +r\xc3\xa8nder\n20 -r\xc3\xa8nder",
            (2, 10), 7,
        ),
        "zero-duration": case(b"0 +render\n0 +save\n0 -save\n0 -render\n", (2, 0), 0),
        "sibling-render": case(
            b"1 +root\n1 +render\n6 -render\n9 +render\n11 -render\n20 -root", (2, 7), 5,
        ),
        "small": trace_spans(750, SEED + 4),
        "large": trace_spans(400_000, SEED + 5),
    }
    yield "tariffs", {
        "empty": case(b"1\n0 700\n", (0,), 0),
        "one-tier": case(b"1\n0 -4\n0\n4\n12", (-12,), 3),
        "boundaries-and-equal-fees": case(
            b"4\n0 200\n5 999\n13 -12\n19 999\n0\n4\n5\n6\n12\n13\n18\n19\n20", (5_371,), 2,
        ),
        "large-weights": case(b"2\n0 11\n5000000000 17\n4999999999\n5000000000\n", (28,), 1),
        "small": tariffs(16, 1_300, SEED + 6),
        "large": tariffs(8_192, 900_000, SEED + 7),
    }
