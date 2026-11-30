import pytest,time
from app import email_verify,enrollment,storage,throttle
from test_v04 import env,client,browser

@pytest.fixture
def mail(monkeypatch):
    monkeypatch.setenv('INVITES_ENABLED','1');monkeypatch.setenv('EMAIL_VERIFY_ENABLED','1')
    sent=[];monkeypatch.setattr(email_verify,'send_confirmation',lambda email,code:sent.append((email,code)))
    return sent

def test_email_activation(mail):
    token=email_verify.issue('alice','alice@example.com');c=browser();assert c.post('/api/email-start',json={'token':token}).status_code==200
    assert len(mail)==1 and mail[0][0]=='alice@example.com'
    assert c.post('/api/login',json={'username':'alice','password':'long-enough-password'}).status_code==401
    assert c.post('/api/email-activate',json={'token':token,'code':mail[0][1],'password':'long-enough-password'}).json()['email_verified']
    assert c.post('/api/login',json={'username':'alice','password':'long-enough-password'}).status_code==200
    assert c.get('/api/privacy/copy').json()['verified_email']['email']=='alice@example.com'
    assert c.post('/api/email-activate',json={'token':token,'code':mail[0][1],'password':'long-enough-password'}).status_code==400
    assert c.post('/api/privacy/delete-account',json={'confirmation':'KONTO LÖSCHEN'}).status_code==200
    with storage.db() as conn:assert conn.execute('SELECT count(*) FROM verified_emails').fetchone()[0]==0

def test_no_bypass(mail):
    token=email_verify.issue('alice','alice@example.com');c=browser();assert c.post('/api/join',json={'token':token,'password':'long-enough-password'}).status_code==403
    with pytest.raises(enrollment.EnrollmentError):enrollment.activate(token,'long-enough-password')
    assert c.post('/api/email-activate',json={'token':token,'code':'x'*43,'password':'long-enough-password'}).status_code==400
    assert not mail

def test_resend_limit(mail):
    token=email_verify.issue('alice','alice@example.com');c=browser();assert c.post('/api/email-start',json={'token':token}).status_code==200;assert c.post('/api/email-start',json={'token':token}).status_code==400;assert len(mail)==1

def test_expired_code(mail):
    token=email_verify.issue('alice','alice@example.com');email_verify.start(token)
    with storage.db() as conn:conn.execute('UPDATE invite_mail SET expires=0')
    with pytest.raises(email_verify.EmailError):email_verify.activate(token,mail[0][1],'long-enough-password')

def test_no_mail_when_disabled(mail,monkeypatch):
    token=email_verify.issue('alice','alice@example.com');monkeypatch.setenv('EMAIL_VERIFY_ENABLED','0')
    with pytest.raises(email_verify.EmailError):email_verify.start(token)
    assert not mail

@pytest.mark.parametrize('address',['bad','user@example.com\nBcc: other@example.com','a..b@example.com','u@localhost'])
def test_email_validation(mail,address):
    with pytest.raises(email_verify.EmailError):email_verify.issue('alice',address)

def test_invite_cascade(mail):
    token=email_verify.issue('alice','alice@example.com');email_verify.start(token);email_verify.issue('alice','new@example.com')
    with storage.db() as conn:assert conn.execute('SELECT email FROM invite_mail').fetchall()[0][0]=='new@example.com';assert conn.execute('SELECT count(*) FROM invite_mail').fetchone()[0]==1

def test_rate_public(monkeypatch):
    monkeypatch.setenv('PUBLIC_AUTH_LIMIT','2');c=browser()
    for _ in range(2):assert c.post('/api/login',json={'username':'demo','password':'wrong'}).status_code==401
    r=c.post('/api/login',json={'username':'demo','password':'wrong'});assert r.status_code==429 and r.headers['Retry-After']=='300'

def test_rate_basic(monkeypatch):
    monkeypatch.setenv('BASIC_FAILURE_LIMIT','2');c=client(pw='wrong')
    for _ in range(2):assert c.get('/api/state').status_code==401
    assert c.get('/api/state').status_code==429

def test_session_only(monkeypatch):
    monkeypatch.setenv('SESSION_ONLY','1');assert client().get('/api/state').status_code==401
    c=browser();assert c.post('/api/login',json={'username':'demo','password':'test-password-long-123'}).status_code==200;assert c.get('/api/state').status_code==200
    assert c.post('/api/logout',json={'ids':[]}).status_code==200;assert c.get('/api/state').status_code==401

def test_rate_expiry(monkeypatch):
    t=[100.];monkeypatch.setattr(throttle.time,'monotonic',lambda:t[0]);assert throttle.allow('peer','test',1);assert not throttle.allow('peer','test',1);t[0]+=301;assert throttle.allow('peer','test',1)

def test_mail_failure_cooldown(mail,monkeypatch):
    def fail(email,code):raise email_verify.EmailError('SMTP fehlgeschlagen')
    monkeypatch.setattr(email_verify,'send_confirmation',fail);token=email_verify.issue('alice','alice@example.com')
    with pytest.raises(email_verify.EmailError,match='SMTP'):email_verify.start(token)
    with pytest.raises(email_verify.EmailError,match='Versandlimit'):email_verify.start(token)
