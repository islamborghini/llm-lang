import sys
from collections import defaultdict

quantities = defaultdict(int)
for line in sys.stdin:
    product, change = line.split(",")
    quantities[product] += int(change)

print(sum(quantity < 0 for quantity in quantities.values()))
