# String sets

Use a set when you need to know which distinct strings are present. Use a dictionary when each key carries a count or another integer value.

```python
online: set[str] = set()
online.add("north")
online.add("north")
online.discard("south")
print("north" in online)
print("south" not in online)
print(len(online))
```

The output is `true`, `true`, then `1`, each on its own line. Adding an existing element leaves the set unchanged. Discarding a missing element also leaves the set unchanged. Membership uses exact string equality. Use `set[str]` in function signatures. Assignments and calls have the same value semantics as lists and dictionaries.

The [original ticket program](../trials/llm/initial/tickets.llm) represents the state of a ticket as an integer. Compare the [set version](../diagnosis/tickets/initial.llm) with its [reopening change](../diagnosis/tickets/edited.llm). Those two examples were written during development after inspecting the original experiment.
