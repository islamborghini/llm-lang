import sys
from collections import defaultdict

quantities = defaultdict(int)
ever_negative = set()
for line in sys.stdin:
    product, change = line.split(",")
    quantities[product] += int(change)
    if quantities[product] < 0:
        ever_negative.add(product)

print(sum(quantity < 0 for quantity in quantities.values()))
print(len(ever_negative))
