import sys

current_run = 0
current_start = 0
longest_run = 0
longest_start = 0
for line_number, line in enumerate(sys.stdin, start=1):
    reading = line.rstrip("\n")
    if reading == "DOWN":
        if current_run == 0:
            current_start = line_number
        current_run += 1
        if current_run > longest_run:
            longest_run = current_run
            longest_start = current_start
    elif reading == "UP":
        current_run = 0

print(longest_run)
print(longest_start)
