import asyncio
import json

import pytest

import app
import batch_source


def test_complete_source():
    data = app.batch()
    assert data['mode'] == 'recorded'
    assert len(data['cells']) == 8
    assert {(c['scs'], c['kind']) for c in data['cells']} == {
        (s, k) for s in (15, 30, 60, 120) for k in (1, 2)}
    for c in data['cells']:
        assert str(c['value']) == data['rows'][c['row'] - 2][c['col']]


def test_reject_damaged_source():
    records = json.loads(batch_source.ARCHIVE.read_text())
    with pytest.raises(ValueError):
        batch_source.verified(records[:-1])
    records[0]['table_hash'] = 'bad'
    with pytest.raises(ValueError):
        batch_source.verified(records)


def test_live_and_recorded(monkeypatch):
    async def online():
        return json.loads(batch_source.ARCHIVE.read_text())

    async def down():
        raise TimeoutError()

    monkeypatch.setattr(batch_source, 'fetch', online)
    assert asyncio.run(app.current_batch()) == dict(app.batch(), mode='live')
    monkeypatch.setattr(batch_source, 'fetch', down)
    assert asyncio.run(app.current_batch()) == app.batch()


def test_complete_reader():
    report = app.metrics_v1()
    assert (report['n'], report['valid_gold']) == (523, 519)
    assert len(report['cases']) == 523
