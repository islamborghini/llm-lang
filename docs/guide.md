# llm-lang quick reference

Write `.llm` files with Python-style indentation. Start with executable statements at the top level and use `def` for reusable functions. The compiler checks types and generates a native executable through Rust.

```sh
./llm check program.llm
./llm check program.llm --json
./llm run program.llm < input.txt
./llm build program.llm -o program
./llm emit program.llm
```

```python
def tally(input: str, minimum: int) -> int:
    total = 0
    for line in lines(input):
        value = int(strip(line))
        if value >= minimum:
            total = total + value
    return total

print(tally(read(), 10))
```

## Types and statements

- Scalars are `int` (signed 64-bit), `float` (64-bit), `bool` (`True` or `False`), and `str`.
- Write `list[T]` for a list and `dict[str, int]` for a string-to-integer dictionary. Name the type when starting with an empty collection.

  ```python
  scores: list[int] = []
  scores.append(12)
  scores[0] = scores[0] + 3
  counts: dict[str, int] = {}
  counts["red"] = get(counts, "red", 0) + 1
  ```

- Annotate function parameters and results. Omit the result annotation for a function that returns no value. Locals infer their type from their first assignment, and later assignments keep that type. Initialize locals on every continuing path before reading them. Functions use their own locals, their parameters, and named functions and built-ins.
- Use `if`/`elif`/`else`, `while`, `break`, `continue`, `return`, and `for item in items`. Use `for i in range(stop)` or `for i in range(start, stop)` for integers up to, excluding, `stop`.
- Conditions are boolean. Use `==`, `!=`, `<`, `<=`, `>`, `>=`, `and`, `or`, and `not`. Use `+`, `-`, and `*` with two numbers of the same type, `/` with floats, and `//` and `%` with integers. `+` also joins strings. Write updates as `n = n + 1`.
- String and collection assignments and function calls copy values. Negative list and string indices count from the end. String lengths and indices use Unicode code points.

## Built-ins

| Name | Result |
| --- | --- |
| `read()` | The complete UTF-8 input from standard input as `str`. |
| `lines(s)` | Lines as `list[str]`, with LF or CRLF endings removed. |
| `split(s, separator)` | A `list[str]` split at a literal, nonempty separator. |
| `strip(s)`, `lower(s)` | A string with outer whitespace removed or letters lowercased. |
| `starts(s, prefix)`, `contains(s, part)` | A boolean prefix or substring test. |
| `int(s)` | A signed 64-bit integer from a trimmed decimal string. |
| `get(d, key, default)` | The dictionary value, or `default` when the key is absent. |
| `keys(d)` | The dictionary's keys in ascending lexical order as `list[str]`. |
| `len(x)` | The length of a string, list, or dictionary as `int`. |
| `str(x)` | A scalar formatted as a string. |
| `print(x)` | Write one scalar followed by a newline. Booleans print as `true` or `false`. |
