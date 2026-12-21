"""Phase 5C. Require sustained turnover before adding a short-window proposal."""
from collections import defaultdict, deque
from dataclasses import replace
from itertools import groupby

from .advanced import Signal, prepare as strict
from .stable import order_key


def prepare(apps):
    snapshots, history, groups, proposals, lookup = strict(apps)
    phones = defaultdict(lambda: deque(maxlen=12))
    for _, batch in groupby(sorted(apps,key=order_key),key=lambda a:a.ts):
        rows=list(batch)
        for a in rows:
            seen=phones[a.device_id]
            if not 3 <= len(seen) < 12:
                continue
            # A previously quiet interval separates sessions. A long desk
            # session should not qualify on one short interval inside it.
            session=[b for b in seen if (a.ts-b.ts).total_seconds()<=75*60]+[a]
            if len(session)<4 or (a.ts-session[0].ts).total_seconds()>15*60:
                continue
            if any((y.ts-x.ts).total_seconds()>300 for x,y in zip(session,session[1:])):
                continue
            if any(len({getattr(b,k) for b in session})!=len(session)
                   for k in ('identity','sim_hash','payout_account_hash')):
                continue
            if len({b.channel for b in session})<2 and len({b.amount for b in session})==len(session):
                continue
            signal=Signal(.53,'sustained_turnover',tuple(b.application_id for b in session[:-1]))
            snapshots[a.application_id]=replace(snapshots[a.application_id],burst=signal)
        for a in rows:
            phones[a.device_id].append(a)
    return snapshots,history,groups,proposals,lookup
