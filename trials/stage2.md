# Changes to the initial implementations

Edit the three existing programs in the assigned language. Keep their source names, standard input and output conventions, and all behavior that the changes below leave intact. Each number still goes on its own line.

## `stock`

Track which products ever have a negative quantity after an update. Print the existing final count first, then the number of distinct products that were negative at any point. A product that recovers still contributes to the second count, and a product that crosses below zero several times contributes once.

## `tickets`

Print the existing open-ticket count first, then the number of reopen events. A reopen is an `open` event for a currently closed ticket that was previously open. Count each such event, including multiple reopen events for the same ticket. A `close` before the ticket's first `open` leaves it closed and does not make its first `open` a reopen.

## `outage`

The input can now include `MAINT` readings. A `MAINT` reading does not interrupt an outage, but it adds nothing to the length. An `UP` still ends the outage. Print the largest number of `DOWN` readings in an outage first, then its starting line number, using the first `DOWN` to identify the start and counting all input lines from one. If two outages have the same length, report the earlier start. If there is no `DOWN`, print `0` for both values.
