import sys


def main():
    rows = iter(sys.stdin.read().splitlines())
    switch = int(next(rows))
    cost_a = cost_b = changes_a = changes_b = 0
    for row in rows:
        batch_a, batch_b = map(int, row.split())
        next_a, next_changes_a = min((cost_a, changes_a), (cost_b + switch, changes_b + 1))
        next_b, next_changes_b = min((cost_b, changes_b), (cost_a + switch, changes_a + 1))
        cost_a, cost_b = next_a + batch_a, next_b + batch_b
        changes_a, changes_b = next_changes_a, next_changes_b
    print(*min((cost_a, changes_a), (cost_b, changes_b)), sep="\n")


main()
