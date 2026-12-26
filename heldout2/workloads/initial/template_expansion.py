import sys


def main():
    rows = iter(sys.stdin.read().split("\n"))
    lengths = {}
    for _ in range(int(next(rows))):
        name, value = next(rows).split(" ", 1)
        lengths[name] = len(value)

    written = undefined = 0
    for row in rows:
        parts = row.split("|")
        length = sum(map(len, parts[::2]))
        for name in parts[1::2]:
            value = lengths.get(name, -1)
            if value < 0:
                undefined += 1
            else:
                length += value
        written += length
    print(written, undefined, sep="\n")


main()
