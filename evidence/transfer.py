"""Frozen cross-domain ambiguity detection. Predictions and label joins run separately."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
import random

HERE = Path(__file__).resolve().parent
DATA = HERE / "human"
SRC = HERE.parent / "spectra-v2"
PIN = "9a4d41b6a7462c460bd8cd9534657ef7c128ab7fd6a0b8a030b0a1ff39db2792"
STATUSES = ("ambiguous", "single", "unsupported", "unresolved")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def predict():
    if digest(SRC/"ambiguity_selector.py") != PIN:
        raise ValueError("The frozen selector changed")
    sys.path.insert(0,str(SRC))
    from ambiguity_selector import select
    tables = json.loads((DATA/"tables.json").read_text())
    questions = list(map(json.loads,(DATA/"questions.jsonl").read_text().splitlines()))
    if len(questions)!=774 or len({q['id'] for q in questions})!=774:
        raise ValueError("Incomplete evaluation pool")
    for q in questions:
        if set(q) != {'id','question','table'}:
            raise ValueError("Unexpected inference fields")
        table = tables[q['table']]
        cells = []
        for r,row in enumerate(table['rows'],1):
            if len(row)!=len(table['headers']):
                raise ValueError('Ragged source table')
            for c,value in enumerate(row[1:],1):
                if value.strip():
                    cells.append(dict(row=r,col=c,value=value,row_label=row[0],
                                      column_label=table['headers'][c]))
        pred = select(q['question'],cells)
        yield dict(id=q['id'],**pred)


def rate(num,den):
    return round(num/den,6) if den else None


def score(path):
    labels = json.loads((DATA/"labels.json").read_text())
    rows = list(map(json.loads,path.read_text().splitlines()))
    if (len(rows)!=774 or len(labels)!=774 or set(labels)!={str(x['id']) for x in rows}
        or any(x['status'] not in STATUSES for x in rows)):
        raise ValueError('Invalid or incomplete predictions')
    sys.path.insert(0,str(HERE.parent/'ambiguity'))
    from score_step3 import validate, wilson
    _,errors = validate(path,set(labels))
    if errors:
        raise ValueError(errors[:5])
    questions = {q['id']:q['table'] for q in map(json.loads,(DATA/'questions.jsonl').read_text().splitlines())}
    strata = {name:[0,0,0,0] for name in sorted(set(questions.values()))}
    groups = {}
    positives,controls=Counter(),Counter()
    for pred in rows:
        label = labels[str(pred['id'])]
        if type(label['ambiguous']) is not bool:
            raise ValueError('Invalid annotation')
        counts=strata[questions[pred['id']]]
        offset=0 if label['ambiguous'] else 2
        counts[offset]+=1
        counts[offset+1]+=int(pred['status']=='ambiguous')
        groups.setdefault(label['type'],Counter())[pred['status']]+=1
        (positives if label['ambiguous'] else controls)[pred['status']]+=1
    p,n=sum(positives.values()),sum(controls.values())
    assert (p,n)==(300,474)
    tp,fp=positives['ambiguous'],controls['ambiguous']
    rng=random.Random(20261215)
    bootstrap=[[],[]]
    for _ in range(5000):
        sample=rng.choices(list(strata.values()),k=len(strata))
        a,b,c,d=map(sum,zip(*sample))
        if a: bootstrap[0].append(b/a)
        if c: bootstrap[1].append(d/c)
    def interval(values):
        values=sorted(values)
        return [round(values[int((len(values)-1)*q)],6) for q in (.025,.975)]
    recall_ci,fp_ci=wilson(tp,p),wilson(fp,n)
    return dict(recall_wilson95=recall_ci,false_flag_wilson95=fp_ci,
        transfer=recall_ci[0]>fp_ci[1],
        recall_cluster95=interval(bootstrap[0]),false_flag_cluster95=interval(bootstrap[1]),
        positive_coverage=rate(tp+positives['single'],p),control_coverage=rate(fp+controls['single'],n),
        controls_by_table={k:dict(n=c,flagged=d,false_flag_rate=rate(d,c)) for k,(_,_,c,d) in strata.items()},
        n=p+n,positive_status=positives,control_status=controls,
        precision=rate(tp,tp+fp), recall=rate(tp,p), false_flag_rate=rate(fp,n),
        f1=rate(2*tp,p+tp+fp),coverage=rate(tp+fp+positives['single']+controls['single'],p+n),
        by_type={k:dict(n=sum(v.values()),status=v,flag_rate=rate(v['ambiguous'],sum(v.values())),wilson95=wilson(v['ambiguous'],sum(v.values())))
                 for k,v in sorted(groups.items())},
        hashes={x.name:digest(x) for x in [SRC/'ambiguity_selector.py',HERE/'PROTOCOL.md',
        DATA/'tables.json',DATA/'questions.jsonl',DATA/'labels.json',path,Path(__file__)]})


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=['predict','score'])
    parser.add_argument('path',type=Path)
    args=parser.parse_args()
    if args.action=='predict':
        records=list(predict())
        with args.path.open('x') as handle:
            for row in records:
                print(json.dumps(row,sort_keys=True),file=handle)
    else:
        print(json.dumps(score(args.path),indent=2,sort_keys=True))
