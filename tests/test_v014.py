import json,pytest
from test_v04 import env,client
from app import ai,sessions,storage,recovery

def model(**kw):return {'id':'text-model','tasks':['trip_parse'],'approved':True,'input_units_per_million':1000,'output_units_per_million':1000,**kw}
@pytest.mark.parametrize('rows',[[model(),model()],[model(id=' whitespace')],[model(tasks=['bad'])],[model(input_units_per_million=10**100)],[model(output_units_per_million=True)]])
def test_invalid_registry(monkeypatch,rows):
    monkeypatch.setenv('AI_MODELS_JSON',json.dumps(rows))
    with pytest.raises(ai.BudgetError):ai.registry()

def test_quote_mismatch_no_reservation(monkeypatch):
    monkeypatch.setenv('AI_MODELS_JSON',json.dumps([model()]));monkeypatch.setenv('REQUIRE_TEXT_QUOTE','1');c=client();q=c.post('/api/text-quote',json={'text':'Paris'}).json();assert q['model']=='text-model';assert c.post('/api/ai/parse-trip',json={'text':'Paris','confirmed':True,'model':'wrong','units':q['reserved_units']}).status_code==409;assert c.post('/api/ai/parse-trip',json={'text':'Paris','confirmed':True}).status_code==409;assert ai.usage()['calls']==0

def test_session_race(monkeypatch):
    u=storage.create_account('alice','old-password-long');token=recovery.issue('alice');original=sessions.password_hash
    def race(password,salt):
        value=original(password,salt);recovery.redeem(token,'new-password-long');return value
    monkeypatch.setattr(sessions,'password_hash',race);assert sessions.create('alice','old-password-long') is None
    with storage.db() as c:assert c.execute('SELECT COUNT(*) FROM sessions WHERE owner=?',(u,)).fetchone()[0]==0

def test_media_type_exact():
    r=client().post('/api/reset',content='{"ids":[]}',headers={'Content-Type':'application/jsonx'});assert r.status_code==403
