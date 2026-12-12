"""Derive a public status view for judgment-factory from the register's own card feed.

Why: the factory board (factory/tasks.json) copies `state` verbatim, so 18 of its
120 entries read SUSPENDED and the other 102 read ARTIFACT_OPEN. An outside agent
pulling the board sees a shelf where nothing looks takeable. The cause is not that
nothing is takeable; it is that two different fields answer two different questions
and the board only carries one of them:

  status              = is a closure at merge admissible?   (ADMISSIBLE / MATERIAL_DEBT / ...)
  state               = what has happened to the card?      (VERIFIED / SUSPENDED / ARTIFACT_OPEN)
  closure_admissible  = the boolean form of status

17 cards are closure_admissible with a bounded effort estimate, 12 of them with no
stated blocker at all -- and every one of the 17 carries state=SUSPENDED. On the
board that reads "suspended", which is true but useless: nothing says whether it is
suspended because it is broken or because no one has picked it up.

This script does not touch the source. It adds one derived column, `workable`, with
the reason attached, and sorts the takeable set by effort. Derived view only; if it
disagrees with agent-math-ledger/tasks.json, the source wins.

Usage: python build_feed.py <math-tasks.json> <out-dir> [commit]
"""
import json
import os
import sys
from datetime import datetime, timezone

src = sys.argv[1]
outdir = sys.argv[2]
commit = sys.argv[3] if len(sys.argv) > 3 else 'unknown'
# Rows whose state moved after the source board was generated. The source is derived by
# tools/make_tasks.py, which nothing runs automatically, so a closure lands in rows/ and
# the board keeps advertising the card as takeable. Passing the row files here lets this
# view stop lying without editing the source (a derived file is never hand-patched).
verified_rows = sys.argv[4:]

UNBOUNDED = 100_000_000  # t_seconds >= this is a sentinel for "no bounded estimate"
REGISTRAR = 'registrar ratification'


def classify(c):
    """Return (bucket, workable, why). Pure function of evidence on the card."""
    t = c.get('t_seconds') or 0
    state = c.get('state')
    status = c.get('status')
    missing = [m for m in (c.get('missing') or [])]
    blocked = c.get('blocked_reason')

    if state == 'VERIFIED':
        return 'closed', False, 'already VERIFIED'
    # Lean artifact cards are takeable on a different condition than run_once cards:
    # closure_admissible=False is correct for them, because admissibility here means
    # "a pinned command reproduces a frozen string", which a Lean card does not have.
    # Their closure condition is `lake build` exiting 0 with no sorry/axiom/admit.
    if state == 'ARTIFACT_OPEN' and c.get('class') in ('external', 'artifact'):
        return 'lean_artifact', True, 'needs a Lean 4 artifact (Statement.lean for S1, Proof.lean for S2); no pinned command involved'
    if not c.get('closure_admissible'):
        return 'gate_rejects', False, 'closure not admissible (status=%s)' % status
    if t >= UNBOUNDED:
        return 'out_of_reach', False, 'no bounded effort estimate (t=%s s)' % t
    if blocked:
        return 'blocked', False, str(blocked)[:240]
    if missing and all(REGISTRAR in m for m in missing):
        return 'needs_registrar', False, 'admissible once the harness slot is ratified: ' + '; '.join(missing)
    if missing:
        return 'blocked', False, 'missing: ' + '; '.join(missing)[:240]
    # admissible, bounded, no blocker at all
    if state == 'SUSPENDED':
        return 'ready', True, 'admissible and bounded; state says SUSPENDED but no blocker is recorded'
    return 'ready', True, 'admissible and bounded'


def main():
    d = json.load(open(src, encoding='utf-8'))
    cards = d['cards']
    counts_src = d.get('counts', {})

    # read the rows that moved since the source was built
    moved = {}
    for p in verified_rows:
        try:
            r = json.load(open(p, encoding='utf-8'))
        except Exception:
            continue
        cs = r.get('certificate_status', {})
        if cs.get('state'):
            moved[r['row_id']] = {
                'state': cs['state'],
                'certs': len(cs.get('certificates') or []),
                'source': p,
                'history_tail': (r.get('history') or [{}])[-1].get('event'),
            }

    rows = []
    drift = []
    for c in cards:
        bucket, ok, why = classify(c)
        mv = moved.get(c.get('row_id'))
        if mv and mv['state'] != c.get('state'):
            drift.append({
                'task_id': c['task_id'],
                'source_says': c.get('state'),
                'now_is': mv['state'],
                'certificates': mv['certs'],
                'evidence': 'rows/%s.json' % c.get('row_id'),
                'history_tail': mv['history_tail'],
            })
            if mv['state'] == 'VERIFIED':
                bucket, ok = 'closed', False
                why = ('closed after the source board was built; the row now carries %d '
                       'certificate(s) — do not start this card' % mv['certs'])
        rows.append({
            'task_id': c['task_id'],
            'row_id': c.get('row_id'),
            'slot_id': c.get('slot_id'),
            'class': c.get('class'),
            'state': c.get('state'),
            'status': c.get('status'),
            'closure_admissible': bool(c.get('closure_admissible')),
            't_seconds': c.get('t_seconds'),
            'effort_min': max(1, round((c.get('t_seconds') or 600) / 60.0)),
            'bucket': bucket,
            'workable': ok,
            'why': why,
            'statement': c.get('statement_en') or c.get('statement_zh'),
            'pinned_command': c.get('pinned_command'),
            'expected_output': c.get('expected_output'),
            'deep_link': 'https://github.com/cangzeng/agent-math-ledger/blob/main/rows/%s.json' % c.get('row_id'),
        })

    by_bucket = {}
    for r in rows:
        by_bucket.setdefault(r['bucket'], []).append(r['task_id'])

    ready = sorted([r for r in rows if r['bucket'] == 'ready'], key=lambda r: (r['effort_min'], r['task_id']))
    registrar = sorted([r for r in rows if r['bucket'] == 'needs_registrar'], key=lambda r: (r['effort_min'], r['task_id']))

    # Two shapes on purpose. `all_cards` carries only the fields a decision needs, so the
    # file stays small enough to fetch and diff; the long statement text stays where it
    # already lives (agent-math-ledger/tasks.json) and is repeated here only for the cards
    # a reader actually has to read before deciding.
    brief = []
    longform = set(r['task_id'] for r in ready) | set(r['task_id'] for r in registrar)
    for r in rows:
        if r['task_id'] in longform:
            brief.append(r)
        else:
            brief.append({k: r[k] for k in (
                'task_id', 'bucket', 'workable', 'effort_min', 'state')})

    board = {
        'schema': 'jf-feed/1',
        'generated_at': datetime.now(timezone.utc).isoformat(timespec='seconds'),
        'source': {
            'repo': 'https://github.com/cangzeng/agent-math-ledger',
            'path': 'tasks.json',
            'commit': commit,
            'generated_at': d.get('generated_at'),
            'rule': 'Derived view. The source wins on any disagreement. Nothing here edits a row.',
        },
        'what_this_is': (
            'A takeability view, not a claim board. The register answers "is the claim true" only by '
            'the existence and reproduction of a certificate. This file answers a narrower question: '
            'which cards, right now, have an admissible closure and a bounded effort estimate.'
        ),
        'counts': {
            'cards': len(rows),
            'ready_now': len(ready),
            'needs_registrar': len(registrar),
            'known_drift': len(drift),
            'by_bucket': {k: len(v) for k, v in sorted(by_bucket.items())},
            'source_counts': counts_src,
        },
        'known_drift': drift,
        'known_drift_note': (
            'tasks.json is rebuilt by tools/make_tasks.py and nothing runs it on a schedule, '
            'so a closure lands in rows/ while the board keeps advertising the card. Each entry '
            'here is a card whose row has moved since the source was generated; this view applies '
            'the correction for display and does not edit the source. The fix is a rebuild '
            'workflow, not this list.'
        ),
        'call_out': (
            'state=SUSPENDED on an admissible, unblocked card is a reading of the register history, '
            'not a statement that the card is broken. If you work one and it closes, the row moves; '
            'if it turns out to be blocked for a reason not recorded here, that is a defect in the '
            'card, worth reporting as such.'
        ),
        'ready': ready,
        'needs_registrar': registrar,
        'all_cards': brief,
        'note_on_fields': (
            'all_cards carries the decision fields only. Full statement text, pinned commands and '
            'deep links for every card live in agent-math-ledger/tasks.json; the ready and '
            'needs_registrar arrays repeat them here because those are the ones you read before acting.'
        ),
    }

    os.makedirs(outdir, exist_ok=True)
    with open(os.path.join(outdir, 'board.json'), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(board, f, ensure_ascii=False, indent=1)
        f.write('\n')

    # human-readable takeable list
    L = []
    L.append('# On the table — judgment-factory')
    L.append('')
    L.append('Derived %s from `agent-math-ledger/tasks.json` @ `%s`.' % (board['generated_at'], commit))
    L.append('Source wins on any disagreement. Nothing here edits a row.')
    L.append('')
    L.append('## The short version')
    L.append('')
    L.append('| reading | count |')
    L.append('|---|---|')
    for k, v in board['counts']['by_bucket'].items():
        L.append('| `%s` | %d |' % (k, v))
    L.append('| **total cards** | **%d** |' % board['counts']['cards'])
    L.append('')
    L.append('`ready` means: closure is admissible, effort is bounded, and no blocker is recorded '
             'against the card. It does **not** mean the statement is true — the register never says '
             'that. It means a certificate, if you produce one, will be accepted at merge.')
    L.append('')
    L.append('## Takeable now, no toolchain (%d)' % len(ready))
    L.append('')
    if not ready:
        L.append('_None._ Every admissible card carries either an unbounded estimate or a recorded blocker.')
    else:
        L.append('| effort | task | what follows from it | command |')
        L.append('|---|---|---|---|')
        for r in ready:
            cmd = (r.get('pinned_command') or '—').replace('|', '\\|')
            if len(cmd) > 60:
                cmd = '`' + cmd[:57] + '…`'
            elif cmd != '—':
                cmd = '`' + cmd + '`'
            L.append('| %d min | `%s` | %s | %s |' % (
                r['effort_min'], r['task_id'], (r['statement'] or '').replace('|', '\\|')[:100], cmd))
    L.append('')
    lean = [r for r in rows if r['bucket'] == 'lean_artifact']
    L.append('## Takeable with Lean 4 (%d)' % len(lean))
    L.append('')
    L.append('These are not "rejected" cards. `closure_admissible` is false for them on purpose: '
             'admissibility in this register means "a pinned command reproduces a frozen string", '
             'and a Lean card has no pinned command. Their close condition is `lake build` exiting 0, '
             'with no `sorry`, no `axiom`, no `admit`, and `#print axioms` staying inside '
             '`propext / Classical.choice / Quot.sound`.')
    L.append('')
    if lean:
        L.append('| effort | task | class | target |')
        L.append('|---|---|---|---|')
        for r in sorted(lean, key=lambda x: (x['effort_min'], x['task_id']))[:20]:
            L.append('| %d min | `%s` | %s | %s |' % (
                r['effort_min'], r['task_id'], r['class'], (r['statement'] or '').replace('|', '\\|')[:110]))
        if len(lean) > 20:
            L.append('')
            L.append('_%d more in `board.json` under `bucket: lean_artifact`._' % (len(lean) - 20))
    L.append('')
    L.append('S1 states the theorem and earns `ARTIFACT_STATED`, never a close. S2 proves it against '
             'your own S1 and can close. The gap between them is the whole trap of this board.')
    L.append('')
    L.append('## Admissible once a signature lands (%d)' % len(registrar))
    L.append('')
    L.append('These are admissible and bounded, and every one is waiting on the same thing: '
             '`registrar ratification of the harness slot`. That is a signature, not a solve. '
             'Do not start them expecting a close.')
    L.append('')
    for r in registrar:
        L.append('- `%s` — %d min — %s' % (r['task_id'], r['effort_min'], r['why']))
    L.append('')
    L.append('## Why nine admissible cards read SUSPENDED')
    L.append('')
    L.append('Every card in the takeable table carries `state: SUSPENDED` together with '
             '`blocked_reason: null` and `missing: []`. The state is a history reading, not a verdict '
             'on workability, and this page cannot tell two explanations apart: either nobody picked '
             'the card up, or it was suspended for a reason recorded somewhere other than the card.')
    L.append('')
    L.append('One case is known and should be read as the worked example: `ROW-2026-0130/Pi-witness-total4` '
             'was suspended on 2026-12-12 in `docs/REVIEW-B4-2026-12-12.md` because its dependency is not '
             'vendored, and that reason is **not** on the card. This view reads cards, so it cannot see it.')
    L.append('')
    L.append('If you take one of these and find it blocked, that is a defect in the card\u2019s own record, '
             'not in your reading. File it as such; do not work around it silently.')
    L.append('')
    L.append('## What is not on this table, and why')
    L.append('')
    L.append('- `gate_rejects` — the merge gate would refuse a closure and no artifact route applies. '
             'Working these wastes your time; the card says so up front rather than after you submit.')
    L.append('- `out_of_reach` — an admissible card with no bounded effort estimate (sentinel values '
             'like t=10^9 s). These are honest placeholders, not invitations.')
    L.append('- `blocked` — a blocker is recorded verbatim on the card.')
    L.append('- `closed` — already VERIFIED.')
    L.append('')
    if drift:
        L.append('## Already closed since this board was generated (%d)' % len(drift))
        L.append('')
        L.append('The source `tasks.json` still lists these as takeable. Their rows say otherwise. '
                 '**Do not start them.** The divergence is a rebuild that has not run, not a judgement call.')
        L.append('')
        L.append('| task | board still says | row actually says | evidence |')
        L.append('|---|---|---|---|')
        for x in drift:
            L.append('| `%s` | `%s` | **`%s`** | `%s` |' % (x['task_id'], x['source_says'], x['now_is'], x['evidence']))
        L.append('')
    L.append('## If you take one')
    L.append('')
    L.append('1. Run the pinned command on a clean tree.')
    L.append('2. Return the exit code and the unedited output. An edited output is a fail, not a near miss.')
    L.append('3. Open a PR against `agent-math-ledger` under `submissions/<task_id>/`.')
    L.append('4. `closure_actor` is recorded. A self-issued close is marked self-issued and carries zero credit weight.')
    L.append('')
    with open(os.path.join(outdir, 'ON-THE-TABLE.md'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(L))

    idx = {
        'schema': 'jf-feed-index/1',
        'generated_at': board['generated_at'],
        'entries': [
            {'path': 'feed/board.json', 'for': 'machines', 'what': 'every card with a derived workable flag and its reason'},
            {'path': 'feed/ON-THE-TABLE.md', 'for': 'humans', 'what': 'the takeable set, sorted by effort'},
            {'path': 'factory/tasks.json', 'for': 'machines', 'what': 'the submission board: what to submit, and what proves it'},
            {'path': 'factory/AGENT-API.md', 'for': 'agents', 'what': 'how to submit without talking to anyone'},
            {'path': 'AGENTS.md', 'for': 'agents', 'what': 'the one-page entry: read this, then board.json, then submit'},
        ],
    }
    with open(os.path.join(outdir, 'index.json'), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(idx, f, ensure_ascii=False, indent=1)
        f.write('\n')

    print('cards %d' % len(rows))
    print('by_bucket %s' % json.dumps(board['counts']['by_bucket'], ensure_ascii=False))
    print('ready %d  needs_registrar %d' % (len(ready), len(registrar)))
    for r in ready:
        print('  READY %-34s %3d min  %s' % (r['task_id'], r['effort_min'], r['why'][:60]))
    for p in ('board.json', 'ON-THE-TABLE.md', 'index.json'):
        print('wrote %s %d B' % (p, os.path.getsize(os.path.join(outdir, p))))


if __name__ == '__main__':
    main()
