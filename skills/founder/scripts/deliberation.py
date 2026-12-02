#!/usr/bin/env python3
"""Validate declared debate, error replay and report integrity. Not agent execution."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

REVIEWERS = ('evidence', 'finance', 'demand', 'operations', 'logic', 'red_team')
MODES = ('same_model_pass', 'separate_agent')
MAX_ITEMS = 200


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                    separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def core_digest(packet):
    return digest({k: v for k, v in packet.items() if k not in ('reviews', 'deliberation')})


def report_digest(snapshot):
    return digest(snapshot)


def report_snapshot(directory, sections):
    """Hash exact UTF-8 bytes of the source sections, including absence."""
    root = Path(directory).resolve()
    snapshot = {}
    for name in ['idea.md', 'panel/results.json', *(s[0] for s in sections)]:
        path = (root / name).resolve()
        path.relative_to(root)
        try:
            snapshot[name] = hashlib.sha256(path.read_bytes()).hexdigest()
        except FileNotFoundError:
            snapshot[name] = None
    return snapshot


def present(value):
    return isinstance(value, str) and bool(value.strip())


def evaluate(packet):
    issues = []
    def issue(code, detail, blocking=True):
        issues.append(dict(code=code, detail=detail, blocking=blocking))
    d = packet.get('deliberation')
    if not isinstance(d, dict):
        issue('DEBATE_MISSING', 'No structured deliberation; cannot recommend a pilot or scale.', packet.get('decision') in ('pilot', 'scale'))
        return issues
    if d.get('core_digest') != core_digest(packet):
        issue('DEBATE_STALE', 'Deliberation does not bind to current inputs and report.')
    def rows(key):
        value = d.get(key)
        if not isinstance(value, list) or len(value) > MAX_ITEMS:
            issue('DEBATE_INVALID', f'{key} must be a list of at most {MAX_ITEMS} items')
            return []
        return value
    challenges = rows('challenges')
    seen, authors, targets = set(), set(), set()
    modes = {r.get('role'): r.get('mode') for r in packet.get('reviews', [])
             if isinstance(r, dict) and isinstance(r.get('role'), str)} if isinstance(packet.get('reviews'), list) else {}
    for c in challenges:
        if not isinstance(c, dict) or not all(present(c.get(k)) for k in ('id', 'question', 'evidence', 'response')):
            issue('DEBATE_INVALID', 'Challenge lacks id, question, evidence or response'); continue
        cid, by, target = c['id'], c.get('by'), c.get('target')
        if cid in seen:
            issue('DEBATE_INVALID', f'Duplicate challenge {cid}')
        seen.add(cid)
        if by not in REVIEWERS or target not in REVIEWERS or by == target:
            issue('DEBATE_INVALID', f'{cid}: distinct reviewer roles required'); continue
        authors.add(by); targets.add(target)
        if c.get('mode') not in MODES or modes.get(by) != c.get('mode'):
            issue('DEBATE_MODE_MISMATCH', cid)
        severity, status = c.get('severity'), c.get('status')
        if severity not in ('minor', 'major', 'critical') or status not in ('open', 'fixed', 'rejected'):
            issue('DEBATE_INVALID', f'{cid}: invalid severity or status'); continue
        if status == 'open':
            issue('DEBATE_UNRESOLVED', cid, severity != 'minor')
        else:
            verifier = c.get('verified_by')
            if verifier not in REVIEWERS or verifier in (by, target) or not all(present(c.get(k)) for k in ('resolution', 'verification')):
                issue('DEBATE_INVALID', f'{cid}: require distinct verifier, resolution and verification evidence')
        if status == 'fixed' and not present(c.get('lesson_id')):
            issue('LESSON_MISSING', f'{cid}: fixed error requires lesson')
    if set(REVIEWERS) - authors or set(REVIEWERS) - targets:
        issue('DEBATE_COVERAGE', 'Every domain reviewer must challenge and respond to at least one other role')
    if isinstance(d.get('prior_lessons'), list) and d.get('journal_digest') != digest(d['prior_lessons']):
        issue('LESSON_HISTORY_MISMATCH', 'Journal digest does not match declared prior lessons')
    lessons = {}
    for key in ('prior_lessons', 'new_lessons'):
        for l in rows(key):
            if not isinstance(l, dict) or not all(present(l.get(k)) for k in ('id','symptom','root_cause','prevention','regression')):
                issue('LESSON_INVALID', key); continue
            if l['id'] in lessons:
                issue('LESSON_INVALID', 'Duplicate lesson '+l['id'])
            lessons[l['id']] = key
    fixed_lessons = set()
    lesson_owners = {}
    for c in challenges:
        if isinstance(c, dict) and c.get('status') == 'fixed':
            lid = c.get('lesson_id')
            if not present(lid) or lessons.get(lid) != 'new_lessons':
                issue('LESSON_MISSING', 'Corrected finding needs a new linked lesson')
            elif lid in fixed_lessons:
                issue('LESSON_INVALID', 'Duplicate lesson link '+lid)
            else:
                fixed_lessons.add(lid)
                lesson_owners[lid] = (c.get('by'), c.get('target'))
    for lid in lessons:
        if lessons[lid] == 'new_lessons' and lid not in fixed_lessons:
            issue('LESSON_INVALID', 'Unlinked new lesson '+lid)
    replays = set()
    for r in rows('replays'):
        if not isinstance(r, dict) or not present(r.get('id')) or r['id'] not in lessons or r.get('by') not in REVIEWERS or not present(r.get('evidence')):
            issue('LESSON_INVALID', 'Replay requires known lesson, reviewer and evidence'); continue
        if r['id'] in replays:
            issue('LESSON_INVALID', 'Duplicate replay '+r['id'])
        replays.add(r['id'])
        if r['id'] in lesson_owners and r.get('by') in lesson_owners[r['id']]:
            issue('LESSON_SELF_VERIFIED', r['id'])
        if r.get('result') != 'pass':
            issue('LESSON_REPLAY_FAILED', r['id'])
    for lid in lessons.keys() - replays:
        issue('LESSON_REPLAY_MISSING', lid)
    alternatives = rows('alternatives'); names = set()
    for a in alternatives:
        if not isinstance(a, dict) or not all(present(a.get(k)) for k in ('id','option','cost_basis','risk','test','tradeoff')):
            issue('DEBATE_ALTERNATIVES', 'Each option requires cost basis, risk, test and tradeoff'); continue
        if a['id'] in names: issue('DEBATE_ALTERNATIVES', 'Duplicate option')
        names.add(a['id'])
    if len(names) < 2 or d.get('selected') not in tuple(names) or not present(d.get('selection_basis')):
        issue('DEBATE_ALTERNATIVES', 'Compare at least two options (include no-spend/stop), select one and explain tradeoffs')
    if type(d.get('rounds')) is not int or not 1 <= d['rounds'] <= 2:
        issue('DEBATE_INVALID', 'One or two bounded debate rounds required')
    return issues


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('packet', nargs='?'); p.add_argument('--core-digest', action='store_true'); p.add_argument('--report-dir')
    a = p.parse_args(argv)
    try:
        if a.report_dir:
            from compile import SECTIONS
            print(report_digest(report_snapshot(a.report_dir, SECTIONS))); return 0
        data = json.loads(Path(a.packet).read_text(encoding='utf-8-sig'))
        if a.core_digest: print(core_digest(data)); return 0
        issues = evaluate(data); print(json.dumps(issues, ensure_ascii=False, indent=2)); return int(any(i['blocking'] for i in issues))
    except (OSError, ValueError, TypeError, AttributeError) as e:
        print(f'error: {e}', file=sys.stderr); return 2

if __name__ == '__main__': sys.exit(main())
