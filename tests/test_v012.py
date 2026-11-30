from test_v04 import env,client,browser
from test_v05 import setup,mock,body
from app import consent,email_verify,recovery,storage

def test_consent_flow(monkeypatch):
    monkeypatch.setenv('COMPANION_CONSENT_ENABLED','1');c=client();r=c.post('/api/consent',json={'alias':'Gast'}).json();assert c.post('/api/consent/decision',json={'code':r['code'],'action':'accept','share':True}).json()['status']=='accepted';assert c.get('/api/consent').json()[0]['share']==1
    assert c.post('/api/consent/decision',json={'code':r['code'],'action':'revoke'}).json()['status']=='revoked';assert c.get('/api/consent').json()[0]['share']==0
    assert c.post('/api/consent/decision',json={'code':r['code'],'action':'accept'}).status_code==400
    assert 'digest' not in c.get('/api/privacy/copy').json()['companion_consent'][0]
    c.post('/api/reset',json={'ids':[]});assert not c.get('/api/consent').json()

def test_consent_disabled():assert client().post('/api/consent',json={'alias':'Gast'}).status_code==404

def test_email_recovery(monkeypatch):
    sent=[];monkeypatch.setattr(email_verify,'send_code',lambda addr,code,rec:sent.append((addr,code,rec)))
    with storage.db() as c:c.execute('INSERT INTO accounts VALUES(?,?,?,0)',('abc','alice',storage.password_hash('old-password-long')));c.execute('INSERT INTO verified_emails VALUES(?,?,?)',('abc','alice@example.com',1))
    assert recovery.request_email('missing')==recovery.request_email('alice');assert len(sent)==1 and sent[0][2]
    recovery.request_email('alice');assert len(sent)==1
    recovery.redeem(sent[0][1],'new-password-long');assert storage.authenticate('alice','new-password-long')=='abc'

def test_provenance_gate(setup,monkeypatch):
    c,tid=setup;calls=mock(monkeypatch);monkeypatch.setenv('REQUIRE_SIGNED_PROVENANCE','1');assert c.post('/api/image-preview/'+tid,json=body()).status_code==409;assert not calls
