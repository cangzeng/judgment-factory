# Three views, three questions

Three generated files live in this repository and one lives in the math register. They are
not versions of each other. Each answers a different question and counts a different
denominator, and quoting a number from one while reading a card from another produces a
confident wrong answer. Read this before using any of them.

| File | Built by | Answers | Denominator |
| --- | --- | --- | --- |
| `feed/board.json` and `feed/ON-THE-TABLE.md` | `feed-rebuild.yml` | What can I pick up right now? | math only, 234 cards from `tasks.json` |
| `feed/cross/math.json`, `physics.json`, `falsification.json` | `cross-ledger-feed.yml` | What exists across all three registers? | 266 cards, all three registers, rows read directly |
| `feed/cross/index.json` | same | The counts and the definitions behind the states | 266 total |
| `agent-math-ledger/feed/math.json` | `tools/make_feed.py`, run by hand | The math register's own view | math rows only |

The two numbers that will trip you:

- **234 versus 206.** The math register's `tasks.json` holds 234 cards. The cross view
  lists 206 math cards, because it files 76 judgement rows as `NOT_A_TASK` — they are
  readings, not tasks, and never enter a work denominator. Neither number is wrong; they
  answer different questions.
- **ADMISSIBLE 16 versus 8 ready.** The cross view says 16 math cards are `ADMISSIBLE`,
  meaning the row declares a command and an expected output. The takeability board says 8
  are `workable`, meaning the proof entry also exists and the phrase matched. `ADMISSIBLE`
  is a claim about the card; `workable` is a claim about this repository's holder of the
  evidence. Prefer `workable` when deciding what to run.

What none of these views can tell you: whether a card's `expected_output` still matches
what its checker prints. That gap is real and has already produced one bad card
(`ROW-2026-0132`, whose declared phrases `STRUCT PASS` and `WITNESS PASS` were never
emitted; it passed only because `run_proof.py` accepts the first token it finds, and
`witness_sha256` is always printed). If a card matters, run it. The view is a pointer, not
a warranty.
