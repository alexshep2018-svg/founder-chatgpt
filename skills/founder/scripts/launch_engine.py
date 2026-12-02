#!/usr/bin/env python3
"""Conditional target profit, conservative delayed receipts and pilot funnel.
All money is in one declared currency. No source verification or launch approval.
"""
import argparse
from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_CEILING, ROUND_HALF_UP, localcontext
import json
from pathlib import Path
import re
import sys

LIMIT = Decimal('1000000000000')
CENT = Decimal('0.01')


def obj(x):
    if not isinstance(x, dict):
        raise ValueError('expected an object')
    return x


def dec(x, name, minimum=0, maximum=LIMIT):
    if isinstance(x, bool) or not isinstance(x, (int, float, str, Decimal)):
        raise ValueError(f'{name}: expected a decimal number')
    try:
        d = Decimal(str(x))
    except (InvalidOperation, ValueError) as exc:
        raise ValueError(f'{name}: invalid decimal') from exc
    if not d.is_finite() or not Decimal(minimum) <= d <= Decimal(maximum):
        raise ValueError(f'{name}: out of range')
    if d != 0 and d.as_tuple().exponent < -6:
        raise ValueError(f'{name}: at most six decimal places')
    return d


def money(x):
    # Display rounding only; decisions use exact values.
    return format(x.quantize(CENT, rounding=ROUND_HALF_UP), 'f')


def count(x, name, maximum=10**12):
    if type(x) is not int or not 0 <= x <= maximum:
        raise ValueError(f'{name}: expected a nonnegative integer <= {maximum}')
    return x


def target(s):
    s = obj(s)
    with localcontext() as ctx:
        ctx.prec = 70
        p = dec(s.get('price'), 'price')
        if p <= 0:
            raise ValueError('price must be positive')
        v = dec(s.get('variable_cost'), 'variable_cost')
        r = dec(s.get('fee_rate'), 'fee_rate', maximum=1)
        f = dec(s.get('fixed'), 'fixed')
        g = dec(s.get('target_profit'), 'target_profit')
        if 'capacity' not in s:
            raise ValueError('capacity must be supplied, or null if unknown')
        cap = None if s['capacity'] is None else count(s['capacity'], 'capacity')
        c = p * (1-r)-v
        q = int(((g+f)/c).to_integral_value(rounding=ROUND_CEILING)) if c>0 else None
        if g == f == 0:
            q = 0
        status = ('NONPOSITIVE_CONTRIBUTION' if c <= 0 else 'CAPACITY_UNKNOWN' if cap is None else
                  'CAPACITY_SHORTFALL' if q > cap else 'WITHIN_CAPACITY')
        return {'status':status,'required_orders':q,'contribution':money(c),
                'contribution_exact':str(c), 'profit_at_required':None if q is None else money(q*c-f),
                'profit_at_capacity':None if cap is None else money(cap*c-f),
                'break_even_orders':(0 if f == 0 else None) if c <= 0 else int((f/c).to_integral_value(rounding=ROUND_CEILING)),
                'limitation':'Conditional model, not demand evidence. Variable costs must exclude the separately specified revenue fee. Amounts rounded for display only.'}


def cash_calendar(s):
    s=obj(s)
    with localcontext() as ctx:
        ctx.prec=70
        opening=dec(s.get('opening_cash'),'opening_cash')
        startup=dec(s.get('startup'),'startup')
        delay=count(s.get('receipt_delay'),'receipt_delay',12)
        raw=s.get('months')
        if not isinstance(raw,list) or not 1<=len(raw)<=36:
            raise ValueError('months: provide 1 to 36 monthly rows')
        rows=[(dec(obj(row).get('sales'),'sales'),dec(row.get('costs'),'costs')) for row in raw]
        balance=opening-startup
        low=min(opening,balance)
        periods=[]
        for i in range(len(rows)+delay):
            costs=rows[i][1] if i<len(rows) else Decimal(0)
            receipts=rows[i-delay][0] if 0<=i-delay<len(rows) else Decimal(0)
            balance-=costs
            low=min(low,balance)
            before=balance
            balance+=receipts
            periods.append(dict(month=i+1,costs=money(costs),receipts=money(receipts),before_receipts=money(before),closing_cash=money(balance),collection_tail=i>=len(rows)))
        return dict(additional_cash_required=format(max(Decimal(0),-low).quantize(CENT, rounding=ROUND_CEILING), 'f'),lowest_cash=money(low),ending_cash_including_tail=money(balance),periods=periods,
                    limitation='Conditional uniform whole-month receipt delay; costs before receipts; collection-tail rows have zero new operating costs. No unmodeled obligations, defaults or financing. Audit gate still requires separate verified cash timing.')


def funnel(s):
    s=obj(s)
    with localcontext() as ctx:
        ctx.prec=70
        contacts,replies,orders,refunds=(count(s.get(k),k) for k in ('contacts','replies','orders','refunds'))
        if not refunds<=orders<=replies<=contacts:
            raise ValueError('expected refunds <= orders <= replies <= unique contacts')
        acq=dec(s.get('acquisition_cost'),'acquisition_cost')
        c=dec(s.get('contribution_per_retained_order'),'contribution_per_retained_order',minimum=-LIMIT)
        loss=dec(s.get('refund_loss'),'refund_loss')
        source=s.get('source_type')
        if source not in ('observed','assumption','simulated'):
            raise ValueError('source_type must be observed, assumption or simulated')
        if source=='observed':
            if not isinstance(s.get('source_ref'),str) or not s['source_ref'].strip():
                raise ValueError('observed data requires source_ref')
            try:
                observed=date.fromisoformat(s.get('observed_on',''))
            except (ValueError,TypeError) as exc:
                raise ValueError('observed data requires ISO date') from exc
            if observed>date.today(): raise ValueError('observation cannot be in future')
        net=orders-refunds
        return dict(status=('PAID_PILOT_REPORTED' if net else 'NO_RETAINED_PAID_ORDER') if source=='observed' else 'UNVALIDATED',
                    net_orders=net,net_conversion=None if not contacts else str(Decimal(net)/contacts),
                    cac=None if not net else money(acq/net),net_contribution_after_acquisition=money(net*c-loss-acq),
                    limitation='Counts and source declarations are not authenticated. One cohort is not scalable demand. Contribution excludes acquisition and refund losses already entered separately. Use evidence_gate for cohort intervals.')


def evaluate(s):
    s=obj(s)
    currency=s.get('currency')
    if not isinstance(currency,str) or not re.fullmatch('[A-Za-z]{3}',currency):
        raise ValueError('currency must be a three-letter code')
    mode=s.get('mode')
    if mode=='target': result=target(s)
    elif mode=='cash': result=cash_calendar(s)
    elif mode=='funnel': result=funnel(s)
    else: raise ValueError('mode must be target, cash or funnel')
    return dict(currency=currency.upper(),mode=mode,**result)


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('input')
    a=p.parse_args(argv)
    try:
        data=json.loads(Path(a.input).read_text(encoding='utf-8-sig'),parse_float=Decimal)
        print(json.dumps(evaluate(data),ensure_ascii=False,indent=2,allow_nan=False))
    except (ValueError,OSError,ArithmeticError) as exc:
        print(f'error: {exc}',file=sys.stderr)
        return 2
    return 0

if __name__=='__main__': sys.exit(main())
