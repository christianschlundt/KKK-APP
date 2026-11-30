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

def prepare_recovery_email(monkeypatch):
    monkeypatch.setenv('RECOVERY_EMAIL_ENABLED', '1')
    sent = []
    monkeypatch.setattr(email_verify, 'send_code', lambda addr, code, rec: sent.append((addr, code, rec)))
    user = storage.create_account('alice', 'old-password-long')
    with storage.db() as c:
        c.execute('INSERT INTO verified_emails VALUES (?,?,?)', (user, 'alice@example.test', 1))
    return user, sent

def test_email_recovery(monkeypatch):
    user, sent = prepare_recovery_email(monkeypatch)
    tasks = []

    def schedule(handler, *args):
        tasks.append((handler, args))

    assert recovery.request_email('missing', schedule) == recovery.request_email('alice', schedule)
    recovery.request_email('alice', schedule)
    assert len(tasks) == 1 and not sent
    handler, args = tasks[0]
    handler(*args)
    assert len(sent) == 1 and sent[0][2]
    recovery.redeem(sent[0][1], 'new-password-long')
    assert storage.authenticate('alice', 'new-password-long') == user

def test_recovery_endpoint_retains_generic_response(monkeypatch):
    _, sent = prepare_recovery_email(monkeypatch)
    c = browser()
    known = c.post('/api/recover-email', json={'username': 'alice'})
    unknown = c.post('/api/recover-email', json={'username': 'missing'})
    assert known.status_code == unknown.status_code == 200
    assert known.json() == unknown.json()
    assert len(sent) == 1

def test_recovery_email_is_dropped_after_revocation(monkeypatch):
    user, sent = prepare_recovery_email(monkeypatch)
    tasks = []
    recovery.request_email('alice', lambda handler, *args: tasks.append((handler, args)))
    assert len(tasks) == 1
    with storage.db() as c:
        c.execute('DELETE FROM accounts WHERE id=?', (user,))
    handler, args = tasks[0]
    handler(*args)
    assert not sent

def test_provenance_gate(setup,monkeypatch):
    c,tid=setup;calls=mock(monkeypatch);monkeypatch.setenv('REQUIRE_SIGNED_PROVENANCE','1');assert c.post('/api/image-preview/'+tid,json=body()).status_code==409;assert not calls
