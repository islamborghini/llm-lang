import sys

open_tickets = set()
previously_opened = set()
reopens = 0
for line in sys.stdin:
    ticket, event = line.rstrip("\n").split(",")
    if event == "open":
        if ticket not in open_tickets and ticket in previously_opened:
            reopens += 1
        open_tickets.add(ticket)
        previously_opened.add(ticket)
    else:
        open_tickets.discard(ticket)

print(len(open_tickets))
print(reopens)
