#!/usr/bin/env python3
"""Validate declared observations, never certify their truth or predict demand."""
import argparse
from datetime import date
import json
from pathlib import Path
import sys


def evaluate(record):
    if not isinstance(record, dict):
        raise ValueError('demand evidence must be an object')
    source_type = record.get('source_type')
    if source_type not in (None, 'simulated', 'assumption', 'observed'):
        raise ValueError('unknown source_type')
    if source_type != 'observed':
        return {'status': 'UNVALIDATED', 'message': 'No observed outreach or paid pilot supplied. Simulations and assumptions are not demand evidence.'}
    for key in ('source_ref', 'observed_on'):
        if not isinstance(record.get(key), str) or not record[key].strip():
            raise ValueError(f'{key} is required for observed evidence')
    try:
        day = date.fromisoformat(record['observed_on'])
    except ValueError as exc:
        raise ValueError('observed_on must be a valid ISO date') from exc
    if day > date.today():
        raise ValueError('observation date cannot be in the future')
    keys = ('contacts','qualified_replies','paid_orders','refunds')
    for key in keys:
        if type(record.get(key)) is not int or record[key] < 0:
            raise ValueError(f'{key} must be a nonnegative integer')
    contacts, replies, paid, refunds = (record[k] for k in keys)
    if not refunds <= paid <= replies <= contacts:
        raise ValueError('expected refunds <= paid first orders <= qualified replies <= unique contacts in one cohort')
    net = paid - refunds
    return {'status': 'PAID_PILOT_REPORTED' if net else 'NO_RETAINED_PAID_ORDER',
            'contacts': contacts, 'qualified_replies': replies, 'net_paid_orders': net,
            'observed_cohort_rate': net / contacts if contacts else None,
            'message': f'{net} retained first paid orders from {contacts} unique contacts, as reported. Source authenticity and representativeness are not verified by this calculator; one pilot does not establish scalable demand.'}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('evidence')
    a = p.parse_args(argv)
    try:
        print(json.dumps(evaluate(json.loads(Path(a.evidence).read_text(encoding='utf-8-sig'))), indent=2, allow_nan=False))
    except (OSError, ValueError) as exc:
        print(f'error: {exc}', file=sys.stderr)
        return 2
    return 0

if __name__ == '__main__':
    sys.exit(main())
