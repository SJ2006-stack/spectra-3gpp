"""Attach source identifiers to saved responses, without combining benchmark versions."""
import json
from corpus import ROOT,sha
from evaluate import summarize


def enrich(report,folder):
    rows={(r['id'],r['arm']):r for r in map(json.loads,(folder/'answers.jsonl').read_text().splitlines())}
    cfg=json.loads((folder/'answers-config.json').read_text())
    fingerprint=sha(json.dumps(cfg,sort_keys=True))
    for case in report['cases']:
        responders={}
        for arm,value in case['answers'].items():
            row=rows[case['id'],arm]
            if row['fingerprint']!=fingerprint or cfg['model']!=row['model'] or row['answer']!=value:
                raise ValueError('Mismatched archive')
            responders[arm]=dict(model=row['model'],citations=[row['ids'][index] for index in row['citations']])
        case['responders']=responders
    return report


def generate_v1():
    folder=ROOT.parent/'spectra'/'results'
    def run(name):
        return summarize(list(map(json.loads,(folder/f'{name}.jsonl').read_text().splitlines())),
                         'test',523,retrieval=name=='retrieval')
    answers=enrich(run('answers'),folder)
    old=json.loads((folder/'metrics.json').read_text())
    for arm,score in answers['arms'].items():
        assert score['accuracy']==old['arms'][arm]['accuracy']
    retrieval=run('retrieval')
    answers.update(retrieval=dict(n=523,arms=retrieval['arms']),partial=False,split='V1 · full test')
    (ROOT/'frozen/v1-display.json').write_text(json.dumps(answers,ensure_ascii=False)+'\n')


if __name__=='__main__':
    generate_v1()
