"""Check the proposed fix in GitLab !3096 with the original static audit."""
import sys, io, zipfile, itertools, re, json
from collections import Counter
import verify as v

head='77814d152171c4f9d36f1cbccb696c38ae2061df'
digest='f4098747957a3d14da3cea7edfdad4e8b70e02cdb88bbff1e2f2290402a423ed'
def compare(src, tables, split):
    if split:
        assert 'freqBand == "S" ? sqrtC_NTN_Urban_NLOS_S : sqrtC_NTN_Urban_NLOS_Ka' in src
    out={}
    for band in ('S','Ka'):
        text=src.replace('sqrtC_NTN_Urban_NLOS_'+band+'{','sqrtC_NTN_Urban_NLOS{') if split else src
        urban,sub,lsp,cutoff,_=v.ns3_parse(text)
        assert cutoff=='13'
        for t,(scenario,b) in v.TABLES.items():
            if b!=band:continue
            tab=tables[t]
            corr,params=Counter(),Counter()
            for j,e in enumerate(v.ELEV):
                C=v.corr_of(urban[e] if scenario=='Urban NLOS' else sub)
                for p in itertools.combinations(range(7),2):
                    pair=frozenset(v.ORDER[i] for i in p)
                    corr[v.cmp(C[p],tab[1][pair][j])[0]]+=1
                name='NTNUrbanNLOS' if scenario=='Urban NLOS' else 'NTNSuburbanNLOS'
                for i,k in enumerate(v.LSP_KEYS):
                    s=tab[2][k][j]
                    if re.fullmatch(r'-?\d+(\.\d+)?',s):
                        params[v.cmp(lsp[name,band][e][i],s)[0]]+=1
            out[t]=dict(correlations=corr,parameters=params)
    return out

if __name__=='__main__':
    spec,base,mr=sys.argv[1:]
    doc=zipfile.ZipFile(io.BytesIO(v.load(spec,'spec_zip'))).read(v.PINS['spec_doc'][0])
    assert v.sha(doc)==v.PINS['spec_doc'][1]
    text=v.word_text(doc)
    tables={t:v.parse_table(text,t) for t in v.TABLES}
    patch=open(mr,'rb').read()
    assert v.sha(patch)==digest
    print(json.dumps(dict(commit=head,baseline=compare(v.load(base,'ns3').decode(),tables,False),
        proposed=compare(patch.decode(),tables,True)),indent=2))
