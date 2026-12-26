import sys


def main():
    rows = iter(sys.stdin.read().splitlines())
    _, cutoff = map(int, next(rows).split())
    weights = list(map(int, next(rows).split()))
    ranked = 0
    best = None
    ties = 0
    for row in rows:
        fields = map(int, row.split())
        score = sum(weights[index] * value for index, value in zip(fields, fields))
        ranked += score >= cutoff
        if best is None or score > best:
            best = score
            ties = 1
        elif score == best:
            ties += 1
    print(ranked, best or 0, ties, sep="\n")


main()
