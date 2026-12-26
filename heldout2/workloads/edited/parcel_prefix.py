import sys


def main():
    rows = iter(sys.stdin.read().splitlines())
    digits = [0] * 10
    rates = [-1]
    for _ in range(int(next(rows))):
        prefix, rate = next(rows).split()
        node = 0
        for digit in prefix:
            slot = 10 * node + ord(digit) - 48
            child = digits[slot]
            if child == 0:
                child = digits[slot] = len(rates)
                rates.append(-1)
                digits.extend([0] * 10)
            node = child
        rates[node] = int(rate)

    total = matched = exact = 0
    for address in rows:
        node = 0
        rate = -1
        for digit in address:
            node = digits[10 * node + ord(digit) - 48]
            if node == 0:
                break
            if rates[node] >= 0:
                rate = rates[node]
        if node and rates[node] >= 0:
            exact += 1
        if rate >= 0:
            total += rate
            matched += 1
    print(total, matched, exact, sep="\n")


main()
