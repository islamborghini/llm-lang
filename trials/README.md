# Authoring and editing trial

Each language had the same three input/output tasks and the same follow-up change for every task. One fresh isolated GPT-6.2 Sol agent per language, with medium reasoning effort, made one blind generation per stage. The agents received the task prompts and their language, file extension, and output location. The llm-lang agent also received the [quick reference](../docs/guide.md), which measured 795 `o200k_base` tokens separately from the source. The agents worked without executing their programs or seeing the fixtures, other submissions, or execution results.

1. Give the agent [stage1.md](stage1.md) and archive the three initial sources.
2. Keep that agent's context, give it [stage2.md](stage2.md), and archive the edited sources alongside the originals.
3. Grade all archived sources with the shared [fixtures](fixtures.json).

The archive uses `trials/{python,rust,llm}/{initial,edited}/{stock,tickets,outage}.{py,rs,llm}` with the extension for each language. The [raw results](results.json) come from a clean temporary clone at `83ea6ea8ff1309939f3d54e41678053333c0dd2d`, using Python with `tiktoken==0.12.0` and Rust available. The grading command ran from that checkout's root.

```sh
python trials/check.py > results.json
```

| Language | Initial source tokens | Edited source tokens | Edit tokens (added + removed) | Cases passed |
| --- | ---: | ---: | ---: | ---: |
| Python | 176 | 308 | 156 (144 + 12) | 30/30 |
| Rust | 358 | 513 | 175 (165 + 10) | 30/30 |
| llm-lang | 229 | 395 | 216 (191 + 25) | 30/30 |

The checker runs each case in a fresh process, compares stdout exactly, and records the input, expected output, process result, and status. Source counts use complete UTF-8 files and the `o200k_base` encoding. Edit counts come from Python's `SequenceMatcher` over each pair of complete token sequences, with its automatic junk heuristic disabled. These figures describe the files and edits in one trial with three tasks and one submission per language. Model API usage also includes prompts, reasoning, and output.

## Compact-reference follow-up

The follow-up graded llm-lang alone. One fresh session with GPT-6.2 Sol and medium reasoning effort used the same two stages, with one blind generation per stage. It received the [280-token agent reference](../docs/agent.md) in place of the 795-token guide. All 30 fixture cases passed. The initial sources totaled 240 tokens, the edited sources totaled 419 tokens, and the edits added 201 tokens and removed 22 for a total of 223. The follow-up has one session, so differences from the original result may reflect variation between sessions.

The submissions were archived at `1014a76` and graded from a clean clone at `9ca335b` with the same fixtures and tokenizer. [Follow-up raw results](compact/results.json).

```sh
python trials/check.py --compact > compact-results.json
```
