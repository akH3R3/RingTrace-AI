"""Phase 5 causal evidence and independent retrospective grouping."""
from collections import Counter, defaultdict, deque
from dataclasses import dataclass
from difflib import SequenceMatcher
from itertools import groupby

from .detector import compact, HOUR
from .hybrid import features, sparse_review
from .stable import analyze as stable, order_key

CUTOFF = .54
MODES = ('phase4','aliases','burst','guards','phase5')


@dataclass(frozen=True)
class Signal:
    score: float
    reason: str
    prior: tuple = ()


@dataclass
class Snapshot:
    baseline: float
    guarded: Signal
    alias: Signal
    burst: Signal


def name_form(a):
    # Keep word boundaries for blocking initials. Handle surname-first inputs.
    return tuple(sorted(filter(None,(compact(t) for t in a.name.split()))))


def similar(x, y):
    if min(len(x),len(y)) < 2:
        return False
    a,b = sorted((''.join(x),''.join(y)))
    if min(len(a),len(b)) < 6 or max(len(a),len(b))>64 or abs(len(a)-len(b))>2:
        return False
    if a==b:
        return True
    return SequenceMatcher(None,a,b,autojunk=False).ratio() >= max(.76,1-2/min(len(a),len(b)))


def alias_signal(app, candidates, forms):
    matches = {}
    for other in candidates:
        if (app.ts-other.ts).total_seconds()>6*HOUR or app.identity==other.identity:
            continue
        if (app.device_id==other.device_id or app.sim_hash==other.sim_hash
                or app.payout_account_hash==other.payout_account_hash):
            continue
        if not similar(forms[app.application_id],forms[other.application_id]):
            continue
        matches.setdefault(other.identity,other)
    if not matches:
        return Signal(0,'no_alias')
    others = list(matches.values())
    votes = [a for a in others if a.amount==app.amount or a.channel==app.channel]
    distinct = all(len({getattr(x,k) for x in others})==len(others)
                   for k in ('device_id','sim_hash','payout_account_hash'))
    if len(others)>=2 and distinct and votes:
        return Signal(min(.83,.64+.04*(len(others)-2)), 'alias_group',
                      tuple(a.application_id for a in others))
    if votes:
        return Signal(.44,'alias_pair',(votes[0].application_id,))
    return Signal(0,'no_alias')


def burst_signal(a, previous):
    # Dense windows compete with ordinary assistance desks. A PIN is a
    # declared address, not current location. Never use geographic distance.
    if len(previous)>=12:
        return Signal(0,'frequent_device')
    recent = [b for b in previous if (a.ts-b.ts).total_seconds()<=75*60]
    for window in (15, 75):
        session = [b for b in recent if (a.ts-b.ts).total_seconds()<=window*60]+[a]
        n = len(session)
        if n < 3 or any(len({getattr(b,k) for b in session})!=n
                        for k in ('identity','sim_hash','payout_account_hash')):
            continue
        ticket = max(Counter(b.amount for b in session).values())
        varied = len({b.pin_code[:3] for b in session})>=3
        channels = len({b.channel for b in session})
        prior = tuple(b.application_id for b in session[:-1])
        if window==15 and n>=4 and ticket>=3 and channels==3:
            return Signal(.52,'rapid_ticket_run',prior)
        if varied and (ticket>=3 or channels==3):
            return Signal(.51,'diverse_device_run',prior)
    return Signal(0,'insufficient_burst')


def guard(a, event, lookup, forms, base):
    if not event.links:
        return Signal(base,'baseline')
    peers = [lookup[e.prior_id] for e in event.links]
    if all(a.entities == b.entities for b in peers) and all(
        abs((a.dob-b.dob).days)<=2 and
        (a.name==b.name or similar(forms[a.application_id],forms[b.application_id])) for b in peers):
        return Signal(0,'stable_retry')
    if len(peers)==1 and base <= .68:
        b = peers[0]
        if a.sim_hash==b.sim_hash and a.device_id!=b.device_id and a.payout_account_hash!=b.payout_account_hash:
            if (a.ts-b.ts).total_seconds() > 24*HOUR:
                return Signal(min(base,.48),'isolated_sim_transfer',(b.application_id,))
    if base <= .46 and event.reason=='device' and not any('similar_name_near_dob' in e.reasons for e in event.links):
        return Signal(min(base,.18),'device_only')
    return Signal(base,'baseline')


def prepare(apps):
    history, groups, proposals = stable(apps)
    lookup = {a.application_id:a for a in apps}
    forms = {i:name_form(a) for i,a in lookup.items()}
    devices = defaultdict(lambda:deque(maxlen=12))
    births = defaultdict(lambda:deque(maxlen=24))
    snapshots = {}
    for _,rows in groupby(sorted(apps,key=order_key), key=lambda a:a.ts):
        batch=list(rows)
        for a in batch:
            i = a.application_id
            event = history[i]
            base = max(event.fraud_score,.72 if features(event,history)[-1] else 0)
            matched = (b for delta in range(-2,3) for b in births.get(a.dob.toordinal()+delta,()))
            snapshots[i]=Snapshot(base,guard(a,event,lookup,forms,base),
                                  alias_signal(a,matched,forms),burst_signal(a,devices.get(a.device_id,())))
        for a in batch:
            devices[a.device_id].append(a)
            births[a.dob.toordinal()].append(a)
    return snapshots,history,groups,proposals,lookup


def solve(prepared, mode='phase5'):
    if mode not in MODES:
        raise ValueError('unknown mode')
    snapshots, history, assigned, proposals, lookup = prepared
    guarding = mode in ('guards','phase5')
    groups = dict(assigned)
    if guarding:
        # Remove provisional phone-only clusters. Keep multi-source evidence.
        dropped = set()
        for label in set(assigned.values()):
            seed = proposals[label[1:]]
            if seed.reason=='device' and not any('similar_name_near_dob' in e.reasons for e in seed.links):
                dropped.add(label)
        groups = {i:g for i,g in groups.items() if g not in dropped}
    groups.update(sparse_review(list(lookup.values()),groups))
    decisions, candidates = {}, []
    for i,snap in snapshots.items():
        choices=[snap.guarded if guarding else Signal(snap.baseline,'baseline')]
        if mode in ('aliases','phase5'):
            choices.append(snap.alias)
        if mode in ('burst','phase5'):
            choices.append(snap.burst)
        decisions[i]=max(choices,key=lambda e:e.score)
        for sig in choices[1:]:
            if len(sig.prior)>=2:
                candidates.append((i,sig))
    candidates.sort(key=lambda t:(-t[1].score,-len(t[1].prior),order_key(lookup[t[0]])))
    for i,sig in candidates:
        members=(i,*sig.prior)
        existing = [groups[m] for m in members if m in groups]
        if existing:
            if len(set(existing))!=1 or len(existing)<2:
                continue
            label=existing[0]
        else:
            label=('A' if sig.reason=='alias_group' else 'B')+i
        for m in members:
            groups.setdefault(m,label)
    return decisions,groups
