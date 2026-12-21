"""Bounded sparse review and causal logistic ranking. No training at inference."""
from collections import defaultdict
from math import exp
from .stable import analyze, order_key

FEATURES = ('payout', 'sim', 'device', 'near_name', 'burst', 'repeat', 'channel_change',
            'busy_phone', 'two_kinds', 'multi_profile', 'alias', 'recent_path')
MODES = ('phase3', 'graph', 'logistic', 'hybrid')
WINDOW = 6 * 3600
KINDS = {'device', 'sim', 'payout'}


def sparse_review(apps, assigned):
    """Inspect only small isolated paths. Never extend or merge established rings."""
    lookup = {a.application_id: a for a in apps}
    buckets = defaultdict(list)
    for a in apps:
        for key in a.entities:
            buckets[key].append(a.application_id)
    blocked = set(assigned)
    graph = defaultdict(dict)
    for (kind,_), ids in buckets.items():
        if len(ids) > 2:
            blocked.update(ids)
        if len(ids) != 2:
            continue
        i,j = ids
        if lookup[i].identity == lookup[j].identity or j in graph[i]:
            blocked.update(ids)
        graph[i][j] = graph[j][i] = kind
    seen, found = set(), {}
    for root in graph:
        if root in seen:
            continue
        todo, members = [root], set()
        while todo:
            i = todo.pop()
            if i not in members:
                members.add(i)
                todo.extend(graph[i])
        seen.update(members)
        if not 4 <= len(members) <= 12 or members & blocked:
            continue
        if sorted(len(graph[i]) for i in members) != [1,1]+[2]*(len(members)-2):
            continue
        if not {'payout','sim'} <= {k for i in members for k in graph[i].values()}:
            continue
        rows = sorted((lookup[i] for i in members), key=order_key)
        if len({a.identity for a in rows}) != len(rows):
            continue
        if (rows[-1].ts - rows[0].ts).total_seconds() > WINDOW:
            continue
        label = 'P'+rows[0].application_id
        for row in rows:
            found[row.application_id] = label
    return found


def features(event, history):
    # Only follow strictly older links. Tied rows are absent from event.links.
    reasons = set()
    kinds = set()
    path = False
    for edge in event.links:
        reasons.update(edge.reasons)
        if 'repeat_profile' in edge.reasons:
            continue
        shared = KINDS.intersection(edge.reasons)
        kinds.update(shared)
        if not shared or edge.seconds > WINDOW or path:
            continue
        for prior in history[edge.prior_id].links:
            if prior.seconds + edge.seconds > WINDOW or 'repeat_profile' in prior.reasons:
                continue
            joined = shared | KINDS.intersection(prior.reasons)
            if len(shared) == 1 and len(joined) >= 2 and 'device' not in joined:
                path = True
                break
    flags = ('payout' in kinds, 'sim' in kinds, 'device' in kinds,
             'similar_name_near_dob' in reasons, 'within_hour' in reasons,
             'repeat_profile' in reasons, 'channel_changed' in reasons,
             'frequent_device' in reasons, len(kinds) >= 2, bool(event.support),
             'all_tokens_changed' in reasons, path)
    return tuple(map(int, flags))


def prepare(apps):
    history, groups, _ = analyze(apps)
    vectors = {aid: features(event, history) for aid,event in history.items()}
    return history, groups, sparse_review(apps, groups), vectors


def sigmoid(z):
    return 1 / (1 + exp(-max(-40, min(40, z))))


def rank(event, vector, model):
    risk = event.fraud_score
    graph = max(risk, .72 if vector[-1] else 0)
    linear = model['intercept'] + sum(x*w for x,w in zip(vector,model['weights'],strict=True))
    learned = sigmoid(linear)
    scores = (risk, graph, learned, .7*graph + .3*learned)
    return dict(zip(MODES, (round(v, 6) for v in scores)))
