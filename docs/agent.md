# llm-lang agent reference

Use Python indentation and top-level statements. Write `def f(n: int) -> int:`. Types include `int` (wrapping i64), `float`, `bool`, `str`, `list[T]`, and `dict[str, int]`. Annotate empty collections. Assignments infer a fixed type. Collections copy on assignment and calls.

Use Boolean conditions, `if`/`elif`/`else`, `while`, `for x in xs`, `range(start, stop)`, `break`, `continue`, and `return`. Use `+=`, integer `//` and `%`, and float `/`. Lists support `xs[i]` and `xs.append(x)`. Dictionary lookup uses `d[k]` or `get(d, k, default)`. `keys(d)` sorts keys.

Built-ins include `read()` (stdin), `lines(s)`, `split(s, sep)`, `strip(s)`, `lower(s)`, `starts(s, prefix)`, `contains(s, part)`, `len(x)`, `int(s)`, `str(x)`, and scalar `print(x)`.

`./llm check FILE --json` gives source diagnostics. `./llm outline FILE` gives function signatures and line ranges. `./llm run FILE` compiles and executes.
