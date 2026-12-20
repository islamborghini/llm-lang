from bisect import bisect_right
import sys


def main():
    rows = iter(sys.stdin.read().splitlines())
    count = int(next(rows))
    thresholds, fees = zip(*(map(int, next(rows).split()) for _ in range(count)))
    total = sum(fees[bisect_right(thresholds, int(row)) - 1] for row in rows)
    print(total)


main()
