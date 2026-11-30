import json,pytest
from test_v04 import env,client
from app import ai,sessions,storage,recovery

def model(**kw):return {'id':'text-model','tasks':['trip_parse'],'approved':True,'input_units_per_million':1000,'output_units_per_million':1000,**kw}
@pytest.mark.parametrize('rows',[[model(),model()],[model(id=' whitespace')],[model(tasks=['bad'])],[model(input_units_per_million=10**100)],[model(output_units_per_million=True)]])
def test_invalid_registry(monkeypatch,rows):
    monkeypatch.setenv('AI_MODELS_JSON',json.dumps(rows))
    with pytest.raises(ai.BudgetError):ai.registry()

def text_approval(browser, text='Paris'):
    quote = browser.post('/api/text-quote', json={'text': text}).json()
    return {
        'text': text, 'confirmed': True, 'model': quote['model'],
        'units': quote['reserved_units'], 'quote_token': quote['quote_token'],
    }

def test_quote_mismatch_no_reservation(monkeypatch):
    monkeypatch.setenv('AI_MODELS_JSON', json.dumps([model()]))
    monkeypatch.setenv('REQUIRE_TEXT_QUOTE', '0')
    c = client()
    approval = text_approval(c)
    assert approval['model'] == 'text-model'
    for body in ({**approval, 'model': 'wrong'}, {**approval, 'units': approval['units'] + 1},
                 {**approval, 'quote_token': None}, {**approval, 'text': 'Lyon'}):
        assert c.post('/api/ai/parse-trip', json=body).status_code == 409
    assert ai.usage()['calls'] == 0


def test_text_quote_cannot_cross_account_or_reset(monkeypatch):
    monkeypatch.setenv('AI_MODELS_JSON', json.dumps([model()]))
    c = client()
    approval = text_approval(c)
    storage.create_account('alice', 'long-enough-password')
    other = client('alice', 'long-enough-password')
    assert other.post('/api/ai/parse-trip', json=approval).status_code == 409
    assert c.post('/api/reset', json={'ids': []}).status_code == 200
    assert c.post('/api/ai/parse-trip', json=approval).status_code == 409
    assert ai.usage()['calls'] == 0


def test_expired_text_quote_does_not_reserve(monkeypatch):
    monkeypatch.setenv('AI_MODELS_JSON', json.dumps([model()]))
    monkeypatch.setattr(ai, 'time', lambda: 1000)
    c = client()
    approval = text_approval(c)
    monkeypatch.setattr(ai, 'time', lambda: 1000 + ai.QUOTE_TTL_SECONDS)
    response = c.post('/api/ai/parse-trip', json=approval)
    assert response.status_code == 409 and 'abgelaufen' in response.json()['detail']
    assert ai.usage()['calls'] == 0


def test_failed_provider_call_cannot_reuse_text_approval(monkeypatch):
    monkeypatch.setenv('AI_MODELS_JSON', json.dumps([model()]))
    calls = []

    def provider(req, timeout):
        calls.append(req)
        raise OSError('synthetic failure')

    monkeypatch.setattr(ai.urllib.request, 'urlopen', provider)
    c = client()
    approval = text_approval(c)
    assert c.post('/api/ai/parse-trip', json=approval).status_code == 409
    replay = c.post('/api/ai/parse-trip', json=approval)
    assert replay.status_code == 409 and 'bereits verwendet' in replay.json()['detail']
    assert ai.usage()['calls'] == 1 and len(calls) == 1
    next_approval = text_approval(c)
    assert next_approval['quote_token'] != approval['quote_token']
    assert c.post('/api/ai/parse-trip', json=next_approval).status_code == 409
    assert ai.usage()['calls'] == 2 and len(calls) == 2


def test_session_race(monkeypatch):
    u=storage.create_account('alice','old-password-long');token=recovery.issue('alice');original=sessions.password_hash
    def race(password,salt):
        value=original(password,salt);recovery.redeem(token,'new-password-long');return value
    monkeypatch.setattr(sessions,'password_hash',race);assert sessions.create('alice','old-password-long') is None
    with storage.db() as c:assert c.execute('SELECT COUNT(*) FROM sessions WHERE owner=?',(u,)).fetchone()[0]==0

def test_media_type_exact():
    r=client().post('/api/reset',content='{"ids":[]}',headers={'Content-Type':'application/jsonx'});assert r.status_code==403
