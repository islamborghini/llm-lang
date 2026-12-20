import sys


def main():
    occupied = blocks = end = longest = 0
    for row in sys.stdin.read().splitlines():
        start, stop = map(int, row.split())
        if blocks == 0 or start > end:
            if blocks:
                longest = max(longest, start - end)
            blocks += 1
            occupied += stop - start
            end = stop
        elif stop > end:
            occupied += stop - end
            end = stop
    print(occupied, blocks, longest, sep="\n")


main()
