"""Reconstruct only the 77 reviewed CR0008 coordinates from the pinned C++ source."""
from pathlib import Path
import hashlib, csv, re, sys, urllib.request

BASE = Path(__file__).resolve().parent
SHA = '68e235f90c87feb62dca9b96a944f0fd18c35b6fa1a27514d8671a07112d4de6'
URL = 'https://raw.githubusercontent.com/nsnam/ns-3-dev-git/49012d33cb62eb546bcd5eecbf0746dbd3ef187c/src/spectrum/model/three-gpp-channel-model.cc'
ORDER = 'SF K DS ASD ASA ZSD ZSA'.split()


def audit(blob):
    if hashlib.sha256(blob).hexdigest() != SHA:
        raise ValueError("ns-3 source hash mismatch")
    block = blob.decode().split('sqrtC_NTN_Urban_NLOS{', 1)[1].split(';', 1)[0]
    nums = [float(n) for n in re.findall(r'-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?',block)]
    assert len(nums) == 450
    factors = {int(nums[i]):nums[i+1:i+50] for i in range(0,450,50)}
    assert sorted(factors) == list(range(10,91,10))
    seen = set()
    hits = [0,0]
    with (BASE/'38811/changes.csv').open() as f:
        for cell in csv.DictReader(f):
            assert cell['verified']=='true' and cell['table']=='Table 6.7.2-4a'
            angle = int(cell['col_path'].split()[-1].rstrip('°'))
            a,b = (ORDER.index(x) for x in cell['row_path'].split(' > ')[-1].split(' vs '))
            seen.add((angle,min(a,b),max(a,b)))
            m = factors[angle]
            value = sum(m[7*a+k]*m[7*b+k] for k in range(7))
            for j,field in enumerate(('old','new')):
                hits[j] += abs(value-float(cell[field])) <= 0.005001
    assert len(seen)==77
    return hits


if __name__ == '__main__':
    path = Path(sys.argv[1]) if len(sys.argv)>1 else BASE.parent/'ns3-audit/src/three-gpp-channel-model.cc'
    blob = path.read_bytes() if path.exists() else urllib.request.urlopen(URL,timeout=30).read()
    old,new = audit(blob)
    print(f'77 changed S-band coordinates. Matches at v15.3.0: {old}, v15.4.0: {new}.')
