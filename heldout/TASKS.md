# Held-out task prompts

Each program reads valid UTF-8 from stdin and prints one base-10 integer per line. Input uses LF, with an optional final LF. Numbers and intermediate results fit in signed 64-bit integers. Programs use the language’s standard library. Each follow-up preserves all existing output and appends one line.

## `maintenance`

Each row has a start and end tick separated by one space. Ticks can be negative. Intervals are half-open, nonempty, and sorted by start tick. Compute total occupied ticks and the number of continuous occupied blocks. Adjacent intervals are part of the same block. An empty schedule yields two zeros.

Follow-up. Append the longest idle gap between consecutive occupied blocks, or zero when no gap exists.

## `flood_map`

The first line gives a positive grid width. Every remaining row has exactly that many single-digit cells separated by one space. A cell is either 0 (dry) or 1 (flooded). Treat flooded cells as connected through shared edges. Print the number of connected flooded regions and the area of the largest region. With no flooded cells, print two zeros.

Follow-up. Append the largest perimeter of any single flooded region. Each side touching dry land or the grid boundary contributes one. Print zero when there are no regions.

## `trace_spans`

Each line contains a nondecreasing timestamp and a span label separated by one space. A label is a nonempty case-sensitive string without spaces or commas. A label prefixed with `+` opens a span, and one prefixed with `-` closes it. Spans are properly balanced and nested in stack order, and the same label can recur at multiple depths. Print the greatest nesting depth and the total **exclusive** time spent in spans named exactly `render`. Time belongs to the innermost open span. Adjacent events can share a timestamp, and the first timestamp can be negative. Empty input yields two zeros.

Follow-up. Append the longest exclusive duration of an individual span named exactly `render`, or zero when there are none. A parent’s exclusive duration excludes the full time covered by its children, including children also named `render`.

## `tariffs`

The first line gives a positive number of tariffs. Each of the next lines up to this count contains a shipment weight threshold and a fee in cents, separated by one space. Thresholds are nonnegative and strictly increasing, with the first threshold zero. The remaining lines each contain one nonnegative shipment weight. Each shipment is charged the fee from the greatest threshold less than or equal to its weight. Print the sum of all fees.

Follow-up. Append the number of shipments charged under the highest threshold, even if its fee equals another tariff’s fee.
