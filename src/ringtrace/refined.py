"""Phase 3 rule variants. No labels, family metadata or file-specific cutoffs."""
from dataclasses import replace
from . import detector as base

VARIANTS = {
    'phase2': (),
    'guard': ('guard',),
    'aliases': ('aliases',),
    'slow': ('slow',),
    'guard_aliases': ('guard', 'aliases'),
    'guard_slow': ('guard', 'slow'),
    'combined': ('guard', 'aliases', 'slow'),
}


class Refined(base.Detector):
    def __init__(self, variant='combined'):
        super().__init__()
        self.rules = VARIANTS[variant]

    def pair(self, a, b, busy):
        edge = base.compare(a, b, busy)
        gap = (a.ts - b.ts).total_seconds()
        if edge is not None:
            if 'guard' in self.rules and 'channel_changed' in edge.reasons:
                return replace(edge, weight=18, reasons=edge.reasons + ('weak_channel_signal',))
            if ('slow' in self.rules and 'shared_only' in edge.reasons
                    and 'sim' in edge.reasons and 'device_changed' in edge.reasons
                    and 7 * base.DAY < gap <= 30 * base.DAY):
                return replace(edge, weight=36, anchor='sim',
                               reasons=('sim', 'device_changed', 'delayed_reuse'))
            return edge
        if ('aliases' in self.rules and gap <= 2 * base.HOUR and a.identity != b.identity
                and (a.amount == b.amount or a.channel == b.channel) and base.near_profile(a, b)):
            match = 'same_amount' if a.amount == b.amount else 'same_channel'
            return base.Link(b.application_id, gap,
                             ('similar_name_near_dob', 'all_tokens_changed', match, 'within_two_hours'),
                             32, 'profile')
        return None

    def allow_device(self, app, votes, candidates):
        if 'guard' not in self.rules:
            return True
        if sum('similar_name_near_dob' in v.reasons for v in votes) >= 2:
            return True
        # A single channel switch at a shared desk is weak evidence.
        channels = {candidates[v.prior_id].channel for v in votes} | {app.channel}
        return len(channels) >= 3


def analyze(apps, variant='combined'):
    return base.analyze(apps, Refined(variant))


def explain(event):
    if event.reason == 'profile':
        return (f'{len(event.support)} earlier profiles have similar names and close birth dates. '
                'Identifiers changed while amount or channel matched within two hours.')
    if not event.support and event.links:
        first = event.links[0]
        if first.anchor == 'profile':
            return f'{first.prior_id} has a similar profile and matching amount or channel. No group confirmed.'
        if 'weak_channel_signal' in first.reasons:
            return 'SIM and channel changed on a shared device. Shared access remains plausible.'
    return base.explain(event)
