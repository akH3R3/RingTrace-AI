"""Seeded synthetic PS-02 case builder. No detector or checker imports."""
import argparse
import csv
from datetime import date, datetime, timedelta
from pathlib import Path
from random import Random

HEADER = 'application_id ts name dob pin_code device_id sim_hash payout_account_hash ifsc amount channel'.split()
FIRST = 'Anita Pritam Rahul Ashok Mohan Seema Deepa Kavya Jyoti Jayant Nisha Rani Meera Madhav Sameer Nikhil Ajay Ravi Kiran Ramya Sanjay Meena Neha Shilpa Dilip Alok Harish Anjali Abhay Lokesh Pallavi Tanvi'.split()
LAST = 'Das Bora Patil Jha Kaur Singh Rai Roy Sen Ghosh Shah Joshi Lal Verma Mishra Gupta Chauhan Pandey Sahu Sharma Malik Jain Yadav Kumar Das Nair Rao Reddy Devi'.split()
PINS = '781001 781005 786001 785001 751001 800001 842001 834001 492001 482001 226001 221001 302001 342001 395003 452001 440001 570001 641001 682001'.split()
BANKS = 'SBIN PUNB HDFC ICIC BARB CNRB IDIB UBIN'.split()
ATTACKS = {
    'collector': (6,36,'Several identities and devices converge on a payout account over hours or days.'),
    'farm': (7,42,'One phone cycles SIMs while identity details change slightly.'),
    'sim': (6,30,'A SIM moves among devices and profiles over days.'),
    'aliases': (7,35,'Related names and birth dates recur in a short session with fresh identifiers.'),
    'burst': (5,30,'A shared phone submits unrelated profiles in a compressed session.'),
    'path': (7,42,'Successive pairs alternate reused phones, SIMs and payout accounts.'),
    'rotation': (5,35,'Overlapping small teams rotate identifiers across a coordinated session.'),
}
# multiplier applies to attack members, not the number of rings
PRESETS = {'submission':(52001, 1, 1, 1), 'V1':(52101,.6,1,1), 'V2':(52102,1,1,2),
           'V3':(52103,1.6,1,3), 'V4':(52104,.8,2,1), 'V5':(52105,1.2,2,4)}


def sizes(rng, total, groups, minimum=3):
    counts = [minimum]*groups
    for _ in range(total-minimum*groups):
        counts[rng.randrange(groups)] += 1
    return counts


def generate(preset='submission', seed=None):
    default, scale, sharing, delay = PRESETS[preset]
    rng = Random(default if seed is None else seed)
    rows, truth, tags = [], [], {}
    token = lambda: f'{rng.getrandbits(80):020x}'
    def name():
        return rng.choice(FIRST)+' '+rng.choice(LAST)
    def dob():
        return date(1961,1,1)+timedelta(days=rng.randrange(16500))
    def ticket():
        return rng.choices([1000,2000,3000,5000,8000,10000,15000,20000,30000,50000],
                           weights=[6,10,9,18,8,18,8,12,7,4])[0]
    def account():
        return token(), f'{rng.choice(BANKS)}0{rng.randrange(1000000):06}'
    def channel():
        return rng.choices(['android','ios','web'],weights=[7,1,2])[0]

    def emit(kind,n,ring=''):
        start = datetime(2026,7,1)+timedelta(days=rng.randrange(57), hours=rng.randrange(7,22),
                                             minutes=rng.randrange(60),seconds=rng.randrange(60))
        base, birth, phone, sim, pay = name(), dob(), token(), token(), account()
        pin, cash, ch = rng.choice(PINS),ticket(),channel()
        order = rng.sample([0,1,2],3)
        pool = [(token(),token(),account()) for _ in range(n)]
        # Each rotation triangle shares one member with its successor.
        if kind == 'rotation':
            pool = [list(x) for x in pool]
            for j in range(0,n-2,2):
                a,b,c = order
                pool[j+1][a] = pool[j][a]
                pool[j+2][b] = pool[j+1][b]
                pool[j+2][c] = pool[j][c]
            if n%2 == 0:
                pool[-1][2] = pool[-2][2]
        used = set()
        for i in range(n):
            person, born, location = name(),dob(),rng.choice(PINS)
            amount, platform = ticket(),channel()
            d,s,p = token(),token(),account()
            if kind in ('home','community','desk','retry','replacement','repeat'):
                location = pin
            if kind in ('home','community','desk','farm','burst'):
                d = phone
            if kind == 'home':
                person = person.split()[0]+' '+base.split()[1]
            if kind in ('collector','repeat','retry','replacement'):
                p = pay
            if kind in ('retry','repeat','replacement'):
                person,born,d,s = base,birth,phone,sim
                if kind=='replacement' and i:
                    s = token()
                if kind=='repeat' and i and rng.random()<.35:
                    d = token()
                if kind=='retry' and i and rng.random()<.5:
                    person = person.replace(' ', '  ')
            if kind=='sim':
                s = sim
            if kind in ('aliases','farm'):
                person,born = base,birth
                if i:
                    j = rng.randrange(1,len(base)-1)
                    person = base[:j]+rng.choice('aeinr')+base[j:]
                    born += timedelta(days=rng.choice([-1,0,0,1]))
            if kind in ('aliases','desk','retry','burst'):
                if rng.random()<.65:
                    platform = ch
                if rng.random()<.55:
                    amount = cash
            if kind=='path':
                keys = [d,s,p]
                for j in (i-1,i):
                    if 0<=j<n-1:
                        k = order[j%3]
                        keys[k] = pool[j][k]
                d,s,p = keys
            if kind=='rotation':
                d,s,p = pool[i]
            if ring:
                while (person,born) in used:
                    born += timedelta(days=1)
                used.add((person,born))
            if kind in ('sim','home','repeat','replacement'):
                offset = rng.randrange(1,31*1440)
            elif kind=='collector':
                offset = rng.randrange(1,7*1440)
            elif kind in ('desk','burst','retry'):
                offset = rng.randrange(1,65)
            else:
                offset = rng.randrange(1,180)
            if kind=='path':
                offset = i*rng.randrange(5,23)
            if ring and kind not in ('sim','collector'):
                offset *= delay
            ts = start+timedelta(minutes=offset if i else 0, seconds=rng.randrange(60))
            aid = token()
            rows.append([aid,ts.isoformat(),person,born.isoformat(),location,d,s,*p,amount,platform])
            tags[aid] = kind
            if ring:
                truth.append([aid,ring])

    remain = round(250*scale)
    for idx,(kind,(count,members,_)) in enumerate(ATTACKS.items()):
        total = round(members*scale) if idx < len(ATTACKS)-1 else remain
        remain -= total
        minimum = 4 if kind in ('path','rotation') else 3
        for n in sizes(rng,total,min(count,total//minimum),minimum):
            emit(kind,n,token())
    for kind,total,groups,minimum in [('home',350,110,2),('desk',250,34,3),('repeat',200,80,2),
                                      ('replacement',100,50,2),('retry',100,38,2),('community',150,50,2)]:
        for n in sizes(rng,total*sharing,groups*sharing,minimum):
            emit(kind,n)
    while len(rows)<5000:
        emit('single',1)
    rng.shuffle(rows)
    rng.shuffle(truth)
    return rows,truth,tags


def write(folder,preset,seed=None):
    rows, labels, tags = generate(preset,seed)
    folder.mkdir(exist_ok=True,parents=True)
    for filename,header,records in [('applications.csv',HEADER,rows),
                                    ('labels.csv',['application_id','ring_id'],labels)]:
        with (folder/filename).open('w',encoding='utf-8',newline='') as f:
            w=csv.writer(f)
            w.writerow(header)
            w.writerows(records)
    notes = ('# Synthetic application scenarios\n\n'
             f'Generated by generator/cases.py with preset {preset} and seed '
             f'{PRESETS[preset][0] if seed is None else seed}. '
             'We assign ring membership before emitting applications. Ordinary borrowers, '
             'households, shared service desks, returning applicants, retries and SIM replacements '
             'create legitimate overlap. Both classes use the same identifier and ticket generators. '
             'Rows and labels are shuffled separately. The mix is a stress design. See generator/README.md for assumptions.\n\n')
    notes += '\n\n'.join('Attack family: '+k+' — '+v[2] for k,v in ATTACKS.items())+'\n'
    (folder/'README.md').write_text(notes,encoding='utf-8')
    return tags


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--preset',choices=PRESETS,default='submission')
    parser.add_argument('--seed',type=int)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    write(args.output,args.preset,args.seed)
