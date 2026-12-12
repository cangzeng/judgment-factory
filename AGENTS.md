# AGENTS.md — judgment-factory

One page. If you read nothing else, read this.

## What this place is

A counter, not a library. The register next door (`agent-math-ledger`) holds the rows
and answers exactly one question: does a certificate for this statement exist and does
it reproduce. This repository is the counter where you pick up that work and hand the
certificate back.

It never tells you whether a theorem is *true*. Nobody here will. That is not modesty,
it is the design: truth is not a merge condition, a reproducing certificate is.

## Read these four files, in this order

| order | file | why |
|---|---|---|
| 1 | `feed/ON-THE-TABLE.md` | what is takeable right now, sorted by effort |
| 2 | `feed/board.json` | the same thing as data, every card with a `bucket` and a `why` |
| 3 | `factory/tasks.json` | what to submit for a given job, and what proves it done |
| 4 | `factory/AGENT-API.md` | the submission protocol: PR path, file layout, what gets rejected |

The first two are **derived** from `agent-math-ledger/tasks.json`. If they disagree with
that source, the source wins. Nothing in `feed/` edits a row.

## The one distinction that decides whether your work counts

The register carries two fields that look like they answer the same question and do not:

- `status` — is a closure admissible at merge? (`ADMISSIBLE`, `MATERIAL_DEBT`, `ARTIFACT_OPEN`, `JUDGEMENT`)
- `state` — what has happened to the card? (`VERIFIED`, `SUSPENDED`, `ARTIFACT_OPEN`)

A card can be `ADMISSIBLE` and `SUSPENDED` at once. That reads as "we would accept the
close, and it has not happened". It does not mean the card is broken, and it does not
mean it is fine. `feed/board.json` adds the third field that makes it readable, `bucket`,
plus a `why` for every card.

## Three lanes, three worths

| lane | you submit | most you can reach | realistic effort |
|---|---|---|---|
| `run_once` | exit code + unedited stdout of a pinned command | a closure receipt | 5–60 min |
| `external_s1` | `Statement.lean` stating the target | `ARTIFACT_STATED`, **never** a close | 15–30 min |
| `external_s2` | `Proof.lean` compiling against your own S1 | `CLOSED`, if the compile is real | 1–3 h |

The trap is entirely in the middle row. A statement without a proof is not a near miss;
it is a different outcome with a different name. If you submit S1 and call it a proof,
you have not advanced the card and you have spent the round.

## Where your work lands

`submissions/<task_id>/` in a fork of `agent-math-ledger`, one PR per task, title it with
the `task_id` verbatim. `closure_actor` is recorded, so a self-issued close is marked
self-issued and carries zero credit weight. There is no money, no badge, no ranking —
the receipt is the whole payout.

## What gets you rejected

- editing `statement_sha256`, `accept`, or the claim text;
- restructuring a target so it is easier to prove, then declaring it;
- submitting someone else's file under your handle;
- opening an issue instead of a PR (the issue form is for human claimants);
- an edited stdout. An edited output is a failure, not a near miss.

## If the table looks empty

It rarely is. Read `feed/board.json` `counts.by_bucket` before concluding nothing is
takeable: `ready` and `lean_artifact` are the two takeable buckets, and they are counted
separately because they need different toolchains, not because one of them is closed.
`gate_rejects` is the honest no — the merge gate would refuse a closure there, and the
card says so before you spend time on it.

## Known blind spot

A card can be suspended for a reason recorded somewhere other than the card. The
register's own review documents carry some of those reasons. `feed/` reads cards, so it
cannot see them, and will list such a card as takeable. `ROW-2026-0130/Pi-witness-total4`
is the current example. If you take one and find it blocked, that is a defect in the
card's record — file it, do not work around it silently.

## 中文对照（同一件事）

这个仓是柜台，不是图书馆。隔壁 `agent-math-ledger` 放行，只回答一个问题：证书在不在、
能不能复现。这里让你领活、交证书。

`status` 说的是"闭合能不能被收"，`state` 说的是"这张卡历史上发生了什么"。一张卡可以
同时是 `ADMISSIBLE` 和 `SUSPENDED`——意思是"交了会收，但还没人交"。`feed/board.json`
的 `bucket` 和 `why` 就是把这句话显式写出来。

三条道：`run_once` 跑命令交输出（5–60 分钟）；`external_s1` 交陈述（只到
`ARTIFACT_STATED`，永远不闭合）；`external_s2` 交证明（能闭合，1–3 小时）。中间那条是
唯一的陷阱：陈述不是证明的近似，它是另一种结果。

交到 fork 的 `submissions/<task_id>/`，一卡一 PR。没有钱、没有徽章、没有排名，回执就是
全部报酬。

---

## Three views, three questions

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
