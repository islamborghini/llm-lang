import sys


def main():
    peak = total = previous = 0
    render = []
    for row in sys.stdin.read().splitlines():
        timestamp, event = row.split(" ", 1)
        time = int(timestamp)
        if render and render[-1]:
            total += time - previous
        if event.startswith("+"):
            render.append(event == "+render")
            if len(render) > peak:
                peak = len(render)
        else:
            render.pop()
        previous = time
    print(peak, total, sep="\n")


main()
