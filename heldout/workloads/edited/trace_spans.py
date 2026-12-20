import sys


def main():
    peak = total = previous = longest = 0
    render = []
    exclusive = []
    for row in sys.stdin.read().splitlines():
        timestamp, event = row.split(" ", 1)
        time = int(timestamp)
        if render and render[-1]:
            elapsed = time - previous
            total += elapsed
            exclusive[-1] += elapsed
        if event.startswith("+"):
            render.append(event == "+render")
            exclusive.append(0)
            if len(render) > peak:
                peak = len(render)
        else:
            render.pop()
            longest = max(longest, exclusive.pop())
        previous = time
    print(peak, total, longest, sep="\n")


main()
