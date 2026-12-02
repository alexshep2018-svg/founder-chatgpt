#!/usr/bin/env python3
"""Persist reviewed, redacted lessons locally; never change skill instructions."""
import argparse
import json
from pathlib import Path
import sys
from deliberation import digest, present, MAX_ITEMS
from report_io import write_json

FIELDS = ('id','symptom','root_cause','prevention','regression')


def load_journal(directory):
    root = Path(directory).resolve()
    path = root / 'lessons.json'
    if path.is_symlink():
        raise ValueError('lesson journal must not be a symlink')
    try:
        data = json.loads(path.read_text(encoding='utf-8-sig'))
    except FileNotFoundError:
        return {'schema':1,'lessons':[]}
    if not isinstance(data, dict) or type(data.get('schema')) is not int or data['schema'] != 1 or not isinstance(data.get('lessons'), list) or len(data['lessons']) > MAX_ITEMS:
        raise ValueError('invalid lesson journal')
    seen=set()
    for row in data['lessons']:
        if not isinstance(row, dict) or set(row) != set(FIELDS) or not all(present(row.get(k)) for k in FIELDS) or row['id'] in seen:
            raise ValueError('invalid or duplicate lesson record')
        seen.add(row['id'])
    return data


def validate_history(directory, packet):
    history = load_journal(directory)['lessons']
    debate = packet.get('deliberation')
    return isinstance(debate,dict) and debate.get('prior_lessons') == history and debate.get('journal_digest') == digest(history)


def save(directory, packet):
    from audit_gate import evaluate
    from compile import SECTIONS, _read
    from deliberation import report_digest, report_snapshot
    root = Path(directory).resolve()
    if not root.is_dir(): raise ValueError('project folder does not exist')
    if evaluate(packet)['status'] != 'CONDITIONAL_ONLY':
        raise ValueError('blocked audit: preserve findings separately; do not promote lessons as verified')
    numbers = _read(root, 'numbers.json')
    demand = _read(root, 'demand-evidence.json')
    if packet.get('numbers') != (json.loads(numbers) if numbers is not None else None) or packet.get('demand_evidence', {}) != (json.loads(demand) if demand is not None else {}):
        raise ValueError('financial or demand data differs from packet')
    if packet.get('report_digest') != report_digest(report_snapshot(root,SECTIONS)):
        raise ValueError('source report changed or was not bound')
    # Exclusive lock prevents lost updates by concurrent cooperating writers.
    lock = root / '.lessons.lock'
    with lock.open('x'):
        try:
            if not validate_history(root,packet): raise ValueError('journal changed or not replayed')
            previous = load_journal(root)['lessons']
            new = [{k: row[k] for k in FIELDS} for row in packet['deliberation']['new_lessons']]
            combined = previous + new
            if len(combined)>MAX_ITEMS: raise ValueError('journal limit reached; archive and curate explicitly')
            if len({r['id'] for r in combined})!=len(combined): raise ValueError('duplicate lesson')
            write_json(root/'lessons.json',{'schema':1,'lessons':combined})
            return len(new)
        finally:
            lock.unlink()


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--dir',required=True); p.add_argument('--save',action='store_true'); a=p.parse_args(argv)
    try:
        if a.save:
            path=Path(a.dir)/'audit-packet.json'
            if path.is_symlink(): raise ValueError('audit packet must not be a symlink')
            print('Saved new lessons:',save(a.dir,json.loads(path.read_text(encoding='utf-8-sig'))))
        else:
            data=load_journal(a.dir); print(json.dumps(dict(data,journal_digest=digest(data['lessons'])),ensure_ascii=False,indent=2))
        return 0
    except (ValueError,OSError,TypeError,KeyError) as e:
        print(f'error: {e}',file=sys.stderr); return 2
if __name__=='__main__': sys.exit(main())
