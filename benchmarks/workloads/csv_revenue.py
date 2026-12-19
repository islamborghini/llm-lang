import sys

paid = units = net_cents = 0
for row in sys.stdin.read().splitlines():
    if not row or row.startswith("region,"):
        continue
    _, state, quantity, unit_cents, refund_cents = row.split(",")
    if state == "paid":
        quantity = int(quantity)
        paid += 1
        units += quantity
        net_cents += quantity * int(unit_cents) - int(refund_cents)
print(paid, units, net_cents, sep="\n")
