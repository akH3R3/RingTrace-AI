"""Post-freeze ordering correction. Preserve the evaluated rules and scores."""
from dataclasses import replace

from .refined import analyze as frozen


def order_key(a):
    # Ties use observed fields only. An ID is a last resort for exact clones.
    return (a.ts, a.name, a.dob, a.amount, a.channel, a.pin_code, a.ifsc,
            a.device_id, a.sim_hash, a.payout_account_hash, a.application_id)


def analyze(apps, variant='combined'):
    """Use chronological ordinals internally, restore external IDs everywhere."""
    ordered = sorted(apps, key=order_key)
    original = {f'{i:012}': a.application_id for i, a in enumerate(ordered)}
    if len(set(original.values())) != len(ordered):
        raise ValueError('duplicate application_id')
    internal = [replace(a, application_id=k) for k,a in zip(original, ordered)]
    history, groups, proposals = frozen(internal, variant)

    def restore(event):
        return replace(event, support=tuple(original[i] for i in event.support),
                       links=tuple(replace(e, prior_id=original[e.prior_id]) for e in event.links))

    decisions = {original[k]: restore(v) for k,v in history.items()}
    restored = {original[k]: decisions[original[k]] if history[k] is v else restore(v)
                for k,v in proposals.items()}
    return decisions, {original[k]: 'G'+original[g[1:]] for k,g in groups.items()}, restored
