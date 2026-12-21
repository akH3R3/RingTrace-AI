"""Phase 5C offline PS-02 detector. CSV for scoring, optional JSONL for analysts."""
import argparse
import csv
import json
from pathlib import Path

from src.ringtrace.advanced import CUTOFF, solve
from src.ringtrace.applications import read_applications
from src.ringtrace.refined import explain
from src.ringtrace.sustained import prepare

DESCRIPTIONS = {
    'alias_group':'Similar profiles with nearby birth dates used different phones, SIMs and payouts within six hours. An amount or channel also matched.',
    'alias_pair':'One similar profile changed all three identifiers. An amount or channel matched.',
    'rapid_ticket_run':'At least four profiles changed SIM and payout on one device in 15 minutes. All three channels and a repeated amount appeared.',
    'diverse_device_run':'One phone saw distinct profiles, SIMs and payouts across several declared PIN prefixes, with repeated tickets or channel changes.',
    'stable_retry':'Stable identifiers and similar personal details suggest a repeat attempt.',
    'isolated_sim_transfer':'Only a delayed SIM match connects these records. A transfer is plausible.',
    'device_only':'A shared phone and channel changes alone provide weak evidence.',
    'sustained_turnover': (
    'At least four profiles switched SIMs and payouts on one phone within fifteen minutes with gaps of five minutes or less. '
    'An amount repeated or the channel changed. Shared assistance remains possible.'),
}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--input',required=True,type=Path)
    parser.add_argument('--output',required=True,type=Path)
    parser.add_argument('--evidence',type=Path)
    args=parser.parse_args()
    paths=[p.resolve() for p in (args.input,args.output,args.evidence) if p]
    if len(paths)!=len(set(paths)):
        parser.error('input, output and evidence paths must differ')
    prepared=prepare(read_applications(args.input))
    scores,groups=solve(prepared)
    with args.output.open('w',newline='',encoding='utf-8') as stream:
        writer=csv.writer(stream)
        writer.writerow(['application_id','fraud_score','ring_id'])
        for i in sorted(scores):
            writer.writerow([i,f'{scores[i].score:.6f}',groups.get(i,'')])
    if args.evidence:
        snapshots,history,_,_,apps=prepared
        with args.evidence.open('w',encoding='utf-8') as stream:
            for i,signal in scores.items():
                event=history[i]
                desc=DESCRIPTIONS.get(signal.reason) or explain(event)
                if signal.reason=='baseline' and snapshots[i].baseline>event.fraud_score:
                    desc='A recent path linked earlier SIM and payout reuse.'
                prior=signal.prior or tuple(e.prior_id for e in event.links)
                score=round(signal.score,6)
                group=groups.get(i,'')
                origin={'A':'identity variation','B':'rapid turnover','P':'sparse path',
                        'G':'shared evidence'}.get(group[:1],'')
                record=dict(application_id=i,ts=apps[i].ts.isoformat(),score=score,
                            alert=score>CUTOFF,threshold=CUTOFF,reason=signal.reason,
                            explanation=desc,prior_ids=prior,review_ring=group,
                            review_origin=origin,phase4_score=snapshots[i].baseline)
                print(json.dumps(record),file=stream)


if __name__=='__main__':
    main()
