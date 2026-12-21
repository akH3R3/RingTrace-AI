"""Phase 2. Causal risk snapshots and a separate retrospective review partition."""
from collections import defaultdict, deque
from dataclasses import dataclass
from difflib import SequenceMatcher
from itertools import groupby
from unicodedata import category

from .applications import Application

HOUR = 3600
DAY = 24 * HOUR
LIMIT = 24


def compact(name):
    # Preserve combining marks in Indian scripts. Bound fuzzy matching cost.
    return ''.join(c for c in name if c.isalnum() or category(c).startswith('M'))


def initials_match(a, b):
    left, right = ([compact(t) for t in app.name.split()] for app in (a, b))
    if len(left) != 2 or len(right) != 2:
        return False
    return any(left[i] == right[i] and len(left[i]) >= 4
               and min(len(left[1-i]), len(right[1-i])) == 1
               and left[1-i][:1] == right[1-i][:1] for i in (0, 1))


def near_profile(a, b):
    if abs((a.dob - b.dob).days) > 1:
        return False
    if a.device_id == b.device_id and initials_match(a, b):
        return True
    x, y = sorted((compact(a.name), compact(b.name)))
    if min(len(x), len(y)) < 5 or max(len(x), len(y)) > 80:
        return False
    return SequenceMatcher(None, x, y, autojunk=False).ratio() >= .82


@dataclass(frozen=True, slots=True)
class Link:
    prior_id: str
    seconds: float
    reasons: tuple[str, ...]
    weight: int
    anchor: str = ''


@dataclass(frozen=True, slots=True)
class Decision:
    fraud_score: float
    cluster_risk: float
    links: tuple[Link, ...]
    support: tuple[str, ...]
    reason: str


def compare(a: Application, b: Application, busy: bool) -> Link | None:
    gap = (a.ts - b.ts).total_seconds()
    payout = a.payout_account_hash == b.payout_account_hash
    sim = a.sim_hash == b.sim_hash
    device = a.device_id == b.device_id
    shared = tuple(k for k, same in [('payout', payout), ('sim', sim), ('device', device)] if same)
    if a.identity == b.identity or (len(shared) == 3 and near_profile(a, b)):
        return Link(b.application_id, gap, shared + ('repeat_profile',), 0) if shared else None
    burst = gap <= HOUR
    eligible = device or sim or (burst and a.amount == b.amount and a.channel == b.channel)
    close = eligible and gap <= DAY and near_profile(a, b)
    reasons = list(shared)
    if close:
        reasons.append('similar_name_near_dob')
    if burst:
        reasons.append('within_hour')
    if device and not sim:
        reasons.append('sim_changed')
    if sim and not device:
        reasons.append('device_changed')
    if device and busy:
        reasons.append('frequent_device')
    if payout:
        weight, anchor = 65 + 10 * (gap <= DAY) + 5 * burst, 'payout'
    elif sim and gap <= 7 * DAY and (not device or close):
        weight, anchor = 54 + 8 * (gap <= DAY) + 6 * burst, 'sim'
    elif device and gap <= DAY and close and not sim:
        weight, anchor = 66 + 6 * burst, 'device'
    elif device and burst and not sim and not busy and a.channel != b.channel:
        reasons.append('channel_changed')
        weight, anchor = 46, 'device'
    elif device or sim:
        # Weak sharing is retained for audit but cannot seed a review group.
        weight, anchor = 0, ''
        reasons.append('shared_only')
    elif burst and close and a.amount == b.amount and a.channel == b.channel:
        reasons.extend(('all_tokens_changed', 'same_amount_channel'))
        weight, anchor = 42, 'profile'
    else:
        return None
    return Link(b.application_id, gap, tuple(reasons), weight, anchor)


class Detector:
    def __init__(self):
        self.index = defaultdict(lambda: deque(maxlen=LIMIT))
        self.last_time = None
        self.seen = set()

    def add(self, app):
        for key in (*app.entities, ('dob', app.dob.toordinal())):
            self.index[key].append(app)
        self.seen.add(app.application_id)

    pair = staticmethod(compare)

    def allow_device(self, app, votes, candidates):
        return True

    def inspect(self, app):
        candidates = {}
        ordinal = app.dob.toordinal()
        keys = (*app.entities, *(('dob', ordinal + d) for d in (-1, 0, 1)))
        for key in keys:
            for other in self.index.get(key, ()):
                candidates[other.application_id] = other
        busy = len(self.index.get(('device', app.device_id), ())) >= 12
        links = []
        for other in candidates.values():
            edge = self.pair(app, other, busy)
            if edge is not None:
                links.append(edge)
        links.sort(key=lambda e: (-e.weight, e.seconds, e.prior_id))
        # A repeated borrower can contribute only one vote per anchor.
        buckets = defaultdict(dict)
        for edge in links:
            if edge.anchor:
                buckets[edge.anchor].setdefault(candidates[edge.prior_id].identity, edge)
        best, support, reason = 0, (), ''
        for kind, by_profile in buckets.items():
            votes = list(by_profile.values())
            if len(votes) < 2:
                continue
            if kind == 'device':
                sims = {candidates[e.prior_id].sim_hash for e in votes}
                if len(sims | {app.sim_hash}) < 3 or not self.allow_device(app, votes, candidates):
                    continue
            risk = min(99, (votes[0].weight + votes[1].weight) // 2
                       + 10 + 3 * min(3, len(votes) - 2))
            if risk > best:
                best, support, reason = risk, tuple(e.prior_id for e in votes), kind
        # A rotating triangle can have no single three-way token. Require
        # two distinct kinds plus a third independent side closing the cycle.
        sides = defaultdict(list)
        for edge in links:
            if edge.seconds > DAY or 'repeat_profile' in edge.reasons:
                continue
            other = candidates[edge.prior_id]
            for kind in ('device', 'sim', 'payout'):
                if kind in edge.reasons:
                    sides[kind].append(other)
        for k1, k2, third in [('sim', 'payout', 'device'), ('device', 'sim', 'payout'),
                              ('device', 'payout', 'sim')]:
            if not sides[k1] or not sides[k2] or best >= 84:
                continue
            for left in sides[k1]:
                value = dict(left.entities)[third]
                if value == dict(app.entities)[third]:
                    continue
                for right in sides[k2]:
                    if left.identity != right.identity and value == dict(right.entities)[third]:
                        best = 84
                        support = (left.application_id, right.application_id)
                        reason = 'closed_rotation'
                        break
                if best == 84:
                    break
        top = links[0].weight if links else 0
        return Decision(max(top, best) / 100, best / 100, tuple(links), support, reason)

    def ingest(self, batch):
        """One complete timestamp per call. No member can see its peers."""
        if not batch:
            return {}
        ts = batch[0].ts
        ids = {a.application_id for a in batch}
        if len(ids) != len(batch) or not self.seen.isdisjoint(ids):
            raise ValueError('duplicate application_id')
        if any(a.ts != ts for a in batch) or (self.last_time is not None and ts <= self.last_time):
            raise ValueError('expected one increasing timestamp')
        batch = sorted(batch, key=lambda a: a.application_id)
        decisions = {a.application_id: self.inspect(a) for a in batch}
        for a in batch:
            self.add(a)
        self.last_time = ts
        return decisions


def review(proposals):
    """Strongest supported groups first. Never join two existing groups."""
    groups = {}
    for aid, event in sorted(proposals.items(), key=lambda item: (-item[1].cluster_risk, item[0])):
        if not event.support:
            continue
        members = (aid, *event.support)
        free = [i for i in members if i not in groups]
        assigned = [groups[i] for i in members if i in groups]
        if len(assigned) >= 2 and len(set(assigned)) == 1:
            label = assigned[0]
        elif len(free) >= 3 and aid in free:
            label = 'G' + free[0]
        else:
            continue
        groups.update((i, label) for i in free)
    return groups


def analyze(apps, detector=None):
    if detector is None:
        detector = Detector()
    history, proposals = {}, {}
    ordered = sorted(apps, key=lambda a: (a.ts, a.application_id))
    if len({a.application_id for a in ordered}) != len(ordered):
        raise ValueError('duplicate application_id')
    for _, rows in groupby(ordered, key=lambda a: a.ts):
        batch = list(rows)
        if len(batch) == 1:
            events = detector.ingest(batch)
            history.update(events)
            proposals.update(events)
        else:
            # A deterministic within-timestamp ordering is for review only.
            history.update((a.application_id, detector.inspect(a)) for a in batch)
            for a in batch:
                proposals[a.application_id] = detector.inspect(a)
                detector.add(a)
            detector.last_time = batch[0].ts
    return history, review(proposals), proposals


def predict(apps):
    history, groups, _ = analyze(apps)
    return history, groups


def explain(event):
    """Plain-language summary using only the decision-time snapshot."""
    if event.reason == 'closed_rotation':
        return 'Three profiles form a triangle. Each pair shares a different device, SIM or payout identifier.'
    if event.support:
        cause = {
            'payout': 'share the payout account',
            'sim': 'reuse the SIM with changed devices or similar identity details',
            'device': 'share the device across multiple SIMs with similar identities or rapid channel changes',
            'profile': 'have similar names, close birth dates and matching amounts and channels within an hour',
        }[event.reason]
        return f'This application and {len(event.support)} earlier profiles {cause}.'
    if event.fraud_score:
        link = event.links[0]
        detail = {
            'payout': 'a shared payout account',
            'sim': 'SIM reuse with a changed device or similar identity details',
            'device': 'device reuse with a changed SIM and identity or channel evidence',
            'profile': 'a similar profile and matching amount and channel despite changed identifiers',
        }[link.anchor]
        return f'Application {link.prior_id} shows {detail}. No supported group yet.'
    if event.links:
        return 'Prior sharing or a repeat profile was observed without enough evidence to raise the score.'
    return 'No qualifying earlier link was observed.'
