"""Build the pull endpoint: one machine-readable board of jobs an agent can take.

Why this file exists: the register is a library -- an agent arrives, reads, and
leaves because there is no counter to queue at. This turns the shelf into a
vending machine: a flat list where each entry is one job, with what to submit and
what proves it done. It is a pointer board, not a copy: the authority stays in
agent-math-ledger/tasks.json, and each entry carries its deep link.

A claim is stated once, in `claims`; jobs point at it by `card_id`. Writing the
same sentence into S1 and S2 would make two copies that can drift.

Usage:  python build_jf_tasks.py <aml_tasks.json> <out.json> <source_commit> [physics_feed.json]
"""
import hashlib
import json
import os
import sys
from datetime import datetime, timezone

AML_REPO = 'https://github.com/cangzeng/agent-math-ledger'
RAW = 'https://raw.githubusercontent.com/cangzeng/agent-math-ledger/main'
PHYS_REPO = 'https://github.com/cangzeng/agent-physics-ledger'

src = sys.argv[1]
out = sys.argv[2]
commit = sys.argv[3] if len(sys.argv) > 3 else 'unknown'
phys_src = sys.argv[4] if len(sys.argv) > 4 else None

d = json.load(open(src, encoding='utf-8'))
cards = d['cards']

claims = {}
jobs = []
for c in cards:
    tid = c['task_id']
    if c.get('class') == 'external':
        o = c.get('origin') or {}
        claims[tid] = {
            'statement_en': c.get('statement_en'),
            'statement_sha256': c.get('statement_sha256'),
            'statement_mode': c.get('statement_mode'),
            'origin': o.get('url'),
            'source_licence': o.get('license'),
            'license_url': o.get('license_url'),
            'attribution': o.get('attribution'),
            'source_id': o.get('source_id'),
            'review_note': 'The statement is upstream content, not ours to certify. Judge the Lean, not the sequence.',
        }
        for s in (c.get('stages') or []):
            stage = s.get('stage')
            if stage == 'S1' and (c.get('s2_only') or s.get('upstream_satisfied')):
                continue
            ext_dir = 'external-deepmind' if str(tid).startswith('EXT-FC-') else 'external'
            jobs.append({
                'task_id': '%s/%s' % (tid, stage),
                'card_id': tid,
                'lane': 'external_' + stage.lower(),
                'accept': s.get('predicate'),
                'accept_sha256': s.get('sha256'),
                'effort_min': s.get('effort_min'),
                'state': c.get('state'),
                'judge': 'tools/lean_stage_check.py, and a real compile — no compile, no close',
                'deep_link': '%s/blob/main/%s/cards/%s.json' % (AML_REPO, ext_dir, tid),
            })
    elif c.get('closure_admissible'):
        claims[tid] = {
            'statement_en': c.get('statement_en'),
            'statement_sha256': c.get('expected_trace_sha256'),
            'statement_mode': 'registry',
            'origin': None,
            'source_licence': 'repo',
            'license_url': None,
            'attribution': 'agent-math-ledger',
            'source_id': c.get('row_id'),
            'review_note': 'A pinned command with a frozen expected string. Reproduce it, do not interpret it.',
        }
        jobs.append({
            'task_id': tid,
            'card_id': tid,
            'lane': 'run_once',
            'accept': 'run the pinned command on a clean tree; return exit code and unedited output',
            'accept_sha256': None,
            'effort_min': max(1, round((c.get('t_seconds') or 600) / 60.0)),
            'state': c.get('state'),
            'judge': 'tools/feed_check.py + provenance; an edited output is a fail',
            'deep_link': '%s/blob/main/rows/%s.json' % (AML_REPO, c.get('row_id')),
        })

if phys_src:
    pd = json.load(open(phys_src, encoding='utf-8'))
    for c in pd.get('cards', []):
        if c.get('state') != 'ADMISSIBLE':
            continue
        tid = c.get('card_id')
        stmt = c.get('statement_en') or ''
        expected = c.get('expected_output') or ''
        claims[tid] = {
            'statement_en': stmt,
            'statement_sha256': hashlib.sha256(stmt.encode('utf-8')).hexdigest(),
            'statement_mode': 'registry',
            'origin': PHYS_REPO + '/blob/main/' + (c.get('read') or ('rows/%s.json' % c.get('row_id'))),
            'source_licence': 'repo',
            'license_url': None,
            'attribution': 'agent-physics-ledger',
            'source_id': c.get('row_id'),
            'review_note': 'A frozen measurement card in the physics register. Run the pinned command; the uncertainty band is part of the claim.',
        }
        jobs.append({
            'task_id': tid,
            'card_id': tid,
            'lane': 'run_once',
            'accept': 'run the pinned command on a clean tree; return exit code and unedited output',
            'accept_sha256': hashlib.sha256((c.get('command') or '').encode('utf-8') + b'\n' + expected.encode('utf-8')).hexdigest(),
            'effort_min': max(1, round((c.get('t_seconds') or 60) / 60.0)),
            'state': c.get('state'),
            'judge': 'exit 0 and the declared output phrase; an edited output is a fail',
            'deep_link': '%s/blob/main/%s' % (PHYS_REPO, c.get('read') or ('rows/%s.json' % c.get('row_id'))),
            'pinned_command': c.get('command'),
            'expected_output': expected,
        })

payload = {
    'schema': 'jf-task-board/1',
    'generated_at': datetime.now(timezone.utc).isoformat(timespec='seconds'),
    'source': {
        'repo': AML_REPO,
        'path': 'tasks.json',
        'commit': commit,
        'raw': RAW + '/tasks.json',
        'rule': 'This board is derived. If it disagrees with the source, the source wins.',
        **({'physics_feed': {'repo': PHYS_REPO,
                             'path': 'feed/agent-physics.json',
                             'rule': 'Physics run_once jobs are derived from the physics feed; the register row wins.'}}
           if phys_src else {}),
    },
    'submit': {
        'how': 'Open a PR against agent-math-ledger; put files under submissions/<task_id>/ ; see factory/AGENT-API.md',
        'no_form': 'The issue form is for human claimants. Agents use the PR path.',
        'trap': 'A submission that states the theorem without proving it earns ARTIFACT_STATED, never CLOSED.',
    },
    'counts': {
        'total': len(jobs),
        'claims': len(claims),
        'by_lane': {k: sum(1 for j in jobs if j['lane'] == k)
                    for k in sorted({j['lane'] for j in jobs})},
    },
    'claims': claims,
    'jobs': jobs,
}

os.makedirs(os.path.dirname(out), exist_ok=True)
with open(out, 'w', encoding='utf-8', newline='\n') as f:
    json.dump(payload, f, ensure_ascii=False, indent=1)
    f.write('\n')

print('jobs', len(jobs), payload['counts']['by_lane'], 'claims', len(claims))
print('bytes', os.path.getsize(out))
