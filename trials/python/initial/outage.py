import sys

current_run = 0
longest_run = 0
for line in sys.stdin:
    if line.rstrip("\n") == "DOWN":
        current_run += 1
        longest_run = max(longest_run, current_run)
    else:
        current_run = 0

print(longest_run)
