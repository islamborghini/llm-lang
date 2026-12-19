import sys

open_tickets = set()
for line in sys.stdin:
    ticket, event = line.rstrip("\n").split(",")
    if event == "open":
        open_tickets.add(ticket)
    else:
        open_tickets.discard(ticket)

print(len(open_tickets))
