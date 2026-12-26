import sys


def main():
    rows = iter(sys.stdin.read().splitlines())
    switch = int(next(rows))
    cost_a = cost_b = 0
    for row in rows:
        batch_a, batch_b = map(int, row.split())
        cost_a, cost_b = min(cost_a, cost_b + switch) + batch_a, min(cost_b, cost_a + switch) + batch_b
    print(min(cost_a, cost_b))


main()
