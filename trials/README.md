# Authoring and editing trial

Each language has the same three input/output tasks and the same follow-up change for every task. Use a fresh isolated agent for each language with the same model and reasoning effort. The trial uses GPT-6.2 Sol. Give each agent the initial prompt, the language and file extension, and the output location. For llm-lang, also supply the quick reference at `docs/guide.md`. Allow one generation per stage. Keep the tests, other submissions, and execution results out of the agent's context and ask the agent to work without executing the programs or a compiler.

1. Give the agent [stage1.md](stage1.md) and archive the three initial sources.
2. Keep that agent's context, give it [stage2.md](stage2.md), and archive the edited sources alongside the originals.
3. Grade all archived sources with the shared [fixtures](fixtures.json).

Use `trials/{python,rust,llm}/{initial,edited}/{stock,tickets,outage}.{py,rs,llm}` with the extension for each language. Run from the repository root with Python 3 and Rust available.

```sh
python3 trials/check.py > trial-results.json
```

The checker preserves each case's input, expected output, process result, and status in the JSON. It compares stdout exactly, uses a fresh process per case, and exits successfully when all cases pass. With `tiktoken` and the `o200k_base` encoding available, the report includes complete source token counts and the guide's size. The edit counts are token removals and insertions reported by Python's `SequenceMatcher` over the two complete token sequences, with its automatic junk heuristic disabled. These figures describe the submitted files and their edits. A single submission per language and a three-task fixture set give limited evidence about other tasks or models.
