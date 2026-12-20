from bisect import bisect_right
import sys


def main():
    rows = iter(sys.stdin.read().splitlines())
    count = int(next(rows))
    thresholds, fees = zip(*(map(int, next(rows).split()) for _ in range(count)))
    total = highest = 0
    for row in rows:
        index = bisect_right(thresholds, int(row))
        total += fees[index - 1]
        highest += index == count
    print(total, highest, sep="\n")


main()
