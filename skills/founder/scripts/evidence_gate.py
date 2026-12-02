#!/usr/bin/env python3
"""Validate declared observations, never certify their truth or predict demand."""
import argparse
from datetime import date
import json
import math
from pathlib import Path
import sys


def wilson_interval(successes, trials):
    """95% binomial interval. The caller must supply validated cohort counts."""
    if not trials:
        return None
    rate = successes / trials
    inverse_n = 1 / trials
    z = 1.959963984540054
    correction = z * z * inverse_n
    center = (rate + correction / 2) / (1 + correction)
    radius = z * math.sqrt((rate * (1 - rate) + correction / 4) * inverse_n) / (1 + correction)
    return {
        "method": "wilson",
        "confidence": 0.95,
        "lower": 0.0 if successes == 0 else max(0.0, center - radius),
        "upper": 1.0 if successes == trials else min(1.0, center + radius),
    }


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
            'observed_cohort_interval': wilson_interval(net, contacts),
            'message': f'{net} retained first paid orders from {contacts} unique contacts, as reported. Source authenticity and representativeness are not verified by this calculator; The interval assumes independent, comparable outcomes within the reported cohort and does not correct selection, seasonality or channel bias.'}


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
