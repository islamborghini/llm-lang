import sys

requests = failures = failure_bytes = 0
for row in sys.stdin.read().splitlines():
    if row:
        _, _, _, status, size = row.split(" ")
        requests += 1
        if int(status) >= 500:
            failures += 1
            failure_bytes += int(size)
print(requests, failures, failure_bytes, sep="\n")
