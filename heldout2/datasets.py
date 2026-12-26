"""Deterministic second held-out fixtures and independent expected outputs."""

from collections import Counter
from dataclasses import dataclass
from random import Random
import re

SEED = 20261226


@dataclass(frozen=True)
class Case:
    stdin: bytes
    initial: bytes
    edited: bytes


def lines(rows):
    return "".join(f"{row}\n" for row in rows).encode()


def case(data, initial, extra):
    return Case(data, lines(initial), lines((*initial, extra)))


def production_plan(batches, seed):
    rng = Random(seed)
    cost = 21
    prices = [(rng.randrange(140), rng.randrange(140)) for _ in range(batches)]

    # Work backward and encode the two objectives in a single integer.
    base = batches + 1
    suffix_a = suffix_b = 0
    for price_a, price_b in reversed(prices):
        stay_a = price_a * base + suffix_a
        stay_b = price_b * base + suffix_b
        cross = cost * base + 1
        suffix_a, suffix_b = min(stay_a, stay_b + cross), min(stay_b, stay_a + cross)
    optimum, switches = divmod(min(suffix_a, suffix_b), base)
    return case(lines([cost, *(f"{a} {b}" for a, b in prices)]), (optimum,), switches)


def parcel_prefix(rule_count, addresses, seed):
    rng = Random(seed)
    rules = {}
    while len(rules) < rule_count:
        width = rng.randrange(1, 11)
        prefix = f"{rng.randrange(10 ** width):0{width}d}"
        if prefix[0] not in "89":
            rules.setdefault(prefix, rng.randrange(500_000))
    prefixes = list(rules)
    data = [str(rule_count), *(f"{prefix} {rate}" for prefix, rate in rules.items())]
    matched = total = exact = 0
    for i in range(addresses):
        prefix = rng.choice(prefixes)
        if i % 7 == 0:
            address = prefix
        elif i % 3 == 0:
            remaining = rng.randrange(1, 13 - len(prefix))
            address = prefix + f"{rng.randrange(10 ** remaining):0{remaining}d}"
        else:
            width = rng.randrange(1, 13)
            address = f"{rng.randrange(10 ** width):0{width}d}"
        exact += address in rules
        for end in range(len(address), 0, -1):
            candidate = address[:end]
            if candidate in rules:
                matched += 1
                total += rules[candidate]
                break
        data.append(address)
    return case(lines(data), (total, matched), exact)


def template_expansion(definitions, templates, seed):
    rng = Random(seed)
    literals = ("a", "sentence ", "", "é", "船", "𐌰", "🗂", "e\u0301", "   ", "label №123")
    values = {
        f"name{i}": "".join(rng.choices(literals, k=rng.randrange(0, 25))) for i in range(definitions)
    }
    names = [*values, "unknown", "NAME0", "unknown", "MISSING"]
    rows = [str(definitions), *(f"{name} {value}" for name, value in values.items())]
    pattern = re.compile(r"\|([A-Za-z0-9_]+)\|")
    written = undefined = long = 0

    def substitute(reference):
        nonlocal undefined
        name = reference[1]
        if name not in values:
            undefined += 1
        return values.get(name, "")

    for _ in range(templates):
        row = "".join(f"{rng.choice(literals)}|{rng.choice(names)}|" for _ in range(rng.randrange(0, 9)))
        row += rng.choice(literals)
        rows.append(row)
        expanded = pattern.sub(substitute, row)
        written += len(expanded)
        long += len(expanded) > 80
    return case(lines(rows), (written, undefined), long)


def sparse_rank(features, candidates, seed):
    rng = Random(seed)
    weights = [rng.randrange(-2000, 2001) for _ in range(features)]
    cutoff = -10_000
    rows = [f"{features} {cutoff}", " ".join(map(str, weights))]
    histogram = Counter()
    for _ in range(candidates):
        indices = rng.sample(range(features), rng.randrange(1, min(16, features) + 1))
        values = [rng.randrange(-75, 76) for _ in indices]
        histogram[sum(a * b for a, b in zip(map(weights.__getitem__, indices), values))] += 1
        rows.append(" ".join(f"{index} {value}" for index, value in zip(indices, values)))
    ranked = sum(count for score, count in histogram.items() if score >= cutoff)
    best = max(histogram)
    return case(lines(rows), (ranked, best), histogram[best])


def datasets():
    yield "production_plan", {
        "empty": case(b"11\n", (0,), 0),
        "tie": case(b"2\n1 3\n3 1", (4,), 0),
        "free-switching": case(b"0\n0 4\n1 1\n4 0", (1,), 1),
        "large-costs": case(b"6000000000\n1 9000000000\n9000000000 1\n", (6_000_000_002,), 1),
        "small": production_plan(2_000, SEED),
        "large": production_plan(1_100_000, SEED + 1),
    }
    yield "parcel_prefix", {
        "empty": case(b"0\n", (0, 0), 0),
        "unmatched": case(b"0\n000000000001\n30", (0, 0), 0),
        "overlap-and-leading-zero": case(
            b"5\n1 11\n01 0\n012 25\n0123 37\n012345678901 739\n01\n012\n01239\n123\n21\n012345678901\n012345678900",
            (849, 6), 3,
        ),
        "ancestor-only": case(b"2\n012 12\n012777 77\n01277\n0128\n012777\n", (101, 3), 1),
        "small": parcel_prefix(120, 3_000, SEED + 2),
        "large": parcel_prefix(18_000, 650_000, SEED + 3),
    }
    yield "template_expansion", {
        "empty": case(b"0\n", (0, 0), 0),
        "missing-or-empty": case(b"2\nword \nWord X\n|word||Word||none|\n|WORD|", (1, 2), 0),
        "utf8-not-recursive": case(
            "2\na  𝄞|b|\nb 船\n é|a|e\u0301|b|".encode(), (10, 0), 0,
        ),
        "eighty-code-points": case(("1\nvar " + "é" * 80 + "\n|var|\n|var|🐈").encode(), (161, 0), 1),
        "small": template_expansion(110, 1_600, SEED + 4),
        "large": template_expansion(4_000, 340_000, SEED + 5),
    }
    yield "sparse_rank", {
        "empty": case(b"2 -1\n1 4\n", (0, 0), 0),
        "negative-tie": case(b"3 -3\n2 3 -4\n1 -1\n0 -2\n2 1 0 1\n0 -4 1 2", (3, -2), 2),
        "all-zero": case(b"2 0\n0 0\n1 4000000000\n0 -1\n0 0 1 0", (3, 0), 3),
        "wide-integer-tie": case(
            b"3 4000000000\n-2000000000 2000000000 1\n0 -3 1 -1\n1 2\n2 3999999999\n1 4 0 2",
            (3, 4_000_000_000), 3,
        ),
        "small": sparse_rank(50, 1_500, SEED + 6),
        "large": sparse_rank(4_000, 310_000, SEED + 7),
    }
