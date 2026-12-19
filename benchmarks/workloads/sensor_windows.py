import sys

ring = [0] * 32
samples = rolling = windows = alerts = peak = 0
for row in sys.stdin.read().splitlines():
    if not row:
        continue
    sample = int(row)
    pos = samples % 32
    rolling += sample - ring[pos]
    ring[pos] = sample
    samples += 1
    if samples >= 32:
        windows += 1
        average = rolling // 32
        if average >= 50:
            alerts += 1
        if windows == 1 or average > peak:
            peak = average
print(windows, alerts, peak, sep="\n")
