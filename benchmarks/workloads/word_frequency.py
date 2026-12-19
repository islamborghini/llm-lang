import sys
from collections import Counter

counts = Counter(sys.stdin.read().lower().split())
top_word = ""
top_count = 0
for word in sorted(counts):
    count = counts[word]
    if count > top_count:
        top_word, top_count = word, count
print(sum(counts.values()), len(counts), top_word, top_count, sep="\n")
