import json
import pytest
from review_desk import FILE,review


def test_scenarios():
    items=review()['items']
    assert [i['status'] for i in items]==['conflict','match','ambiguous']
    assert items[0]['observed']=='300 kHz'
    assert items[2]['observed']=='120 kHz or 300 kHz'


def test_false_cell_fails_closed():
    records=json.loads(FILE.read_text())
    records[0]['hit']['value']='120'
    with pytest.raises(ValueError):
        review(records)
