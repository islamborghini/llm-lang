# Function outlines

Run `./llm outline FILE` to find the signatures and source ranges of top-level functions before opening their bodies. It needs Python and reads the same syntax and function signatures as `./llm check`.

```json
{"functions":[{"name":"total","parameters":[{"name":"values","type":"list[int]"}],"return_type":"int","start_line":1,"end_line":5}]}
```

Functions appear in source order. Line numbers start at 1 and include both endpoints. A procedure with an omitted return annotation has return type `None`. Use `./llm check FILE --json` to verify expressions and statements after edits.
