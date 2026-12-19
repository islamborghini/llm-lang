# Initial implementations

Implement each task as its own command-line program in the assigned language. Use the specified source stem with the extension for that language. Each program reads all input from standard input and writes its result to standard output, one value per line, with no labels. Input is valid, uses UTF-8 and LF, and ends at EOF. A final newline is optional. Integers and totals fit in a signed 64-bit integer. Keep all three programs self-contained and use standard-library facilities only.

## `stock`

Each input line contains a product code and a signed quantity change, separated by a comma. Product codes consist of lowercase ASCII letters. All products start at zero. Add the changes for each product and print the number of products whose final quantity is below zero. Empty input gives `0`.

## `tickets`

Each input line contains a ticket ID and an event, separated by a comma. IDs are nonempty strings of lowercase ASCII letters and digits. Events are `open` and `close`. Tickets are initially closed. Applying an event sets the ticket's state. Opening an open ticket or closing a closed ticket has no effect. Print the number of tickets open after the last event. Empty input gives `0`.

## `outage`

Each input line contains one reading, either `DOWN` or `UP`. Print the length of the longest consecutive run of `DOWN` readings. Empty input or a sequence with no `DOWN` gives `0`.
