import random
from dataclasses import dataclass
from itertools import groupby

SEED = 20261219


@dataclass(frozen=True)
class Case:
    stdin: bytes
    expected: bytes


def case(data, *expected):
    return Case(data.encode("ascii"), ("\n".join(map(str, expected)) + "\n").encode("ascii"))


def http_logs(size):
    rng = random.Random(SEED)
    entries = [
        (
            rng.randrange(1, 255),
            rng.choice(("GET", "GET", "POST", "DELETE")),
            rng.choice(("/assets/logo.png", "/api/cart", "/api/orders", "/health")),
            rng.choice((200, 200, 200, 201, 204, 404, 429, 500, 503)),
            rng.randrange(16384),
        )
        for _ in range(size)
    ]
    data = "".join(
        f"192.0.2.{host} {method} {path} {status} {size}\n"
        for host, method, path, status, size in entries
    )
    failed_sizes = [size for _, _, _, status, size in entries if status // 100 == 5]
    return case(data, len(entries), len(failed_sizes), sum(failed_sizes))


CSV_HEADER = "region,status,quantity,unit_cents,refund_cents\n"


def csv_revenue(size):
    rng = random.Random(SEED)
    entries = [
        (
            rng.choice(("north", "south", "east", "west")),
            rng.choice(("paid", "paid", "paid", "pending", "cancelled")),
            rng.randrange(1, 20),
            rng.randrange(500, 40000),
            rng.choice((0, 0, 0, 199, 499)),
        )
        for _ in range(size)
    ]
    data = CSV_HEADER + "".join(",".join(map(str, row)) + "\n" for row in entries)
    paid = [row[2:] for row in entries if row[1] == "paid"]
    units, prices, refunds = zip(*paid)
    return case(data, len(paid), sum(units), sum(qty * price for qty, price in zip(units, prices)) - sum(refunds))


def word_frequency(size):
    rng = random.Random(SEED)
    phrases = (
        "Cache refreshed for west warehouse route",
        "Recent orders ready for courier pickup",
        "Outbound inventory reconciled against warehouse records",
        "Customer requested status update for order",
        "Courier route amended following late delivery",
        "Inventory unchanged after routine overnight audit",
        "Return scanned at outbound sorting station",
        "Packing station ready for next order",
    )
    rows = [f"{rng.choice(phrases)} device{rng.randrange(4096):04d}" for _ in range(size)]
    words = sorted(word.lower() for row in rows for word in row.split())
    frequencies = [(sum(1 for _ in matches), word) for word, matches in groupby(words)]
    top_count, top_word = max(frequencies, key=lambda entry: entry[0])
    return case("\n".join(rows) + "\n", len(words), len(frequencies), top_word, top_count)


def sensor_windows(size):
    rng = random.Random(SEED)
    readings = [i % 180 - 70 + rng.randint(-15, 15) for i in range(size)]
    averages = [sum(readings[i : i + 32]) // 32 for i in range(size - 31)]
    return case(
        "\n".join(map(str, readings)) + "\n",
        len(averages),
        sum(average >= 50 for average in averages),
        max(averages),
    )


def datasets():
    return {
        "http_logs": {
            "empty": case("", 0, 0, 0),
            "edge": case(
                "\n192.0.2.1 GET /welcome 499 72\n"
                "192.0.2.2 POST /api/cart 500 0\n"
                "192.0.2.3 DELETE /api/cart 503 83",
                3, 2, 83,
            ),
            "small": http_logs(2_000),
            "large": http_logs(300_000),
        },
        "csv_revenue": {
            "empty": case("", 0, 0, 0),
            "edge": case(
                CSV_HEADER + "north,paid,2,100,30\nsouth,pending,99,99,0\n\n"
                "east,paid,1,50,50\nwest,paid,0,0,90",
                3, 3, 80,
            ),
            "small": csv_revenue(2_000),
            "large": csv_revenue(300_000),
        },
        "word_frequency": {
            "empty": case("", 0, 0, "", 0),
            "edge": case("  BANANA apple\n\nbanana  APPLE Kiwi", 5, 3, "apple", 2),
            "small": word_frequency(800),
            "large": word_frequency(200_000),
        },
        "sensor_windows": {
            "empty": case("", 0, 0, 0),
            "incomplete": case("51\n" * 31, 0, 0, 0),
            "negative": case("-1\n" * 31 + "-2", 1, 0, -2),
            "edge": case("49\n" * 31 + "\n81\n17", 2, 1, 50),
            "small": sensor_windows(2_000),
            "large": sensor_windows(300_000),
        },
    }
