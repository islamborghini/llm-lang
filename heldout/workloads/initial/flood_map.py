import sys


def main():
    rows = iter(sys.stdin.read().splitlines())
    pitch = int(next(rows)) + 2
    grid = [0] * pitch
    for row in rows:
        grid.append(0)
        grid.extend(map(int, row.split()))
        grid.append(0)
    grid.extend([0] * pitch)
    steps = (-pitch, -1, 1, pitch)

    regions = largest = 0
    for start in range(pitch, len(grid) - pitch):
        if grid[start] != 1:
            continue
        regions += 1
        grid[start] = 2
        queue = [start]
        for cell in queue:
            for step in steps:
                neighbor = cell + step
                if grid[neighbor] == 1:
                    grid[neighbor] = 2
                    queue.append(neighbor)
        largest = max(largest, len(queue))
    print(regions, largest, sep="\n")


main()
