import base64,io,json,os
import pytest
from PIL import Image
from fastapi.testclient import TestClient
from app import ai,storage,privacy,enrollment,engine
from app.main import app
@pytest.fixture(autouse=True)
def env(tmp_path,monkeypatch):
    for k,v in {'DATA_DIR':str(tmp_path),'DEMO_PASSWORD':'test-password-long-123','PUBLIC_ORIGIN':'https://example.test','AI_ENABLED':'0','AI_MONTH_LIMIT':'100','AI_DAY_LIMIT':'100','AI_TEXT_DAY_LIMIT':'100','AI_TEXT_MONTH_LIMIT':'100','AI_IMAGE_DAY_LIMIT':'100','AI_IMAGE_MONTH_LIMIT':'100','AI_AUDIO_DAY_LIMIT':'100','AI_AUDIO_MONTH_LIMIT':'100','AI_MODELS_JSON':'[]','INVITES_ENABLED':'0'}.items():monkeypatch.setenv(k,v)
    for k in ('AI_USER_MONTH_LIMIT','AI_TASK_MONTH_CALLS_TRIP_PARSE'):monkeypatch.delenv(k,raising=False)
def client(user='demo',pw='test-password-long-123'):
    return TestClient(app,headers={'Origin':'https://example.test','Authorization':'Basic '+base64.b64encode(f'{user}:{pw}'.encode()).decode()})
def image(fmt='JPEG',size=(1600,1300)):
    b=io.BytesIO();im=Image.new('RGB',size,'blue');ex=Image.Exif();ex[270]='secret metadata';im.save(b,format=fmt,exif=ex);return base64.b64encode(b.getvalue()).decode()
def item(c):return c.post('/api/items',json={'name':'Hemd','category':'top','grams':200,'source':'measured'}).json()['id']
@pytest.mark.parametrize('fmt',['JPEG','PNG','WEBP'])
def test_image_clean(fmt):
    with Image.open(io.BytesIO(privacy.clean_photo(image(fmt)))) as im:assert im.format=='JPEG' and max(im.size)<=1280 and not im.getexif()
@pytest.mark.parametrize('raw',['invalid!','YWJj','',base64.b64encode(b'<svg></svg>').decode()])
def test_invalid_image(raw):
    with pytest.raises(privacy.PrivacyError):privacy.clean_photo(raw)
def test_photo_lifecycle():
    c=client();i=item(c);raw=image();r=c.post('/api/photos',json={'item':i,'base64':raw});assert r.status_code==200;pid=r.json()['id'];assert c.post('/api/photos',json={'item':i,'base64':raw}).json()['cached'];assert c.get('/api/photos/'+pid).headers['content-type']=='image/jpeg';assert len(c.get('/api/photos').json())==1;d=c.get('/api/privacy/copy').json();assert d['photos'][0]['id']==pid;assert base64.b64decode(d['photos'][0]['base64'])==c.get('/api/photos/'+pid).content;assert c.post('/api/photos/'+pid+'/delete',json={'ids':[]}).status_code==200;assert c.get('/api/photos/'+pid).status_code==404
def test_photo_isolation():
    c=client();i=item(c);pid=c.post('/api/photos',json={'item':i,'base64':image()}).json()['id'];storage.create_account('alice','alice-password-12345');a=client('alice','alice-password-12345');assert a.get('/api/photos/'+pid).status_code==404;assert a.post('/api/photos/'+pid+'/delete',json={'ids':[]}).status_code==404;assert a.post('/api/photos',json={'item':i,'base64':image()}).status_code==400;assert not a.get('/api/privacy/copy').json()['photos']
def test_reset_photos():
    c=client();i=item(c);c.post('/api/photos',json={'item':i,'base64':image()});c.post('/api/reset',json={'ids':[]});assert not c.get('/api/photos').json()
def test_quota_reset(monkeypatch):
    monkeypatch.setenv('AI_USER_MONTH_LIMIT','6');ai.reserve('trip_parse',6,'x');client().post('/api/reset',json={'ids':[]});assert ai.usage()['own_units']==6
    with pytest.raises(ai.BudgetError):ai.reserve('trip_parse',1,'y')
def test_delete_account():
    u=storage.create_account('alice','alice-password-12345');a=client('alice','alice-password-12345');i=item(a);a.post('/api/photos',json={'item':i,'base64':image()});tok=storage.owner.set(u)
    try:ai.reserve('trip_parse',1,'x')
    finally:storage.owner.reset(tok)
    assert a.post('/api/privacy/delete-account',json={'confirmation':'KONTO LÖSCHEN'}).status_code==200;assert a.get('/api/state').status_code==401
    with storage.db() as c:assert c.execute('SELECT COUNT(*) FROM photos').fetchone()[0]==0;assert c.execute('SELECT quota_owner FROM ai_ledger').fetchone()[0] is None
    assert ai.usage()['reserved_units']==1
def test_delete_demo_block():assert client().post('/api/privacy/delete-account',json={'confirmation':'KONTO LÖSCHEN'}).status_code==403
def test_delete_requires_confirmation():assert client().post('/api/privacy/delete-account',json={'confirmation':'x'}).status_code==400
def test_invite(monkeypatch):
    monkeypatch.setenv('INVITES_ENABLED','1');token=enrollment.issue('alice');c=TestClient(app,headers={'Origin':'https://example.test'});assert c.get('/join').status_code==200;assert c.post('/api/join',json={'token':token,'password':'alice-password-12345'}).status_code==200;assert c.post('/api/join',json={'token':token,'password':'alice-password-12345'}).status_code==400;assert client('alice','alice-password-12345').get('/api/state').status_code==200
def test_invite_disabled():assert TestClient(app).get('/join').status_code==401
def test_invite_wrong_origin(monkeypatch):
    monkeypatch.setenv('INVITES_ENABLED','1');token=enrollment.issue('alice');assert TestClient(app).post('/api/join',json={'token':token,'password':'alice-password-12345'}).status_code==403
@pytest.mark.parametrize('name',['demo','a b','', 'x'*81])
def test_invalid_invite(name):
    with pytest.raises(enrollment.EnrollmentError):enrollment.issue(name)
def test_expired_invite():
    t=enrollment.issue('alice');
    with storage.db() as c:c.execute('UPDATE invitations SET expires=0')
    with pytest.raises(enrollment.EnrollmentError):enrollment.activate(t,'alice-password-12345')
def test_edit_delete_item():
    c=client();i=item(c);c.post('/api/photos',json={'item':i,'base64':image()});r=c.post('/api/items/'+i+'/edit',json={'name':'Hose','category':'bottom','grams':250,'source':'measured'});assert r.json()['name']=='Hose';assert c.post('/api/items/'+i+'/delete',json={'ids':[]}).status_code==200;assert not c.get('/api/state').json()['items'];assert not c.get('/api/photos').json()
def test_packing_aware():
    def i(id,cat,g,p=0):return {'id':id,'category':cat,'grams':g,'preference':p,'formal':True}
    items=[i('heavy','top',500,5),i('light','top',100),i('b','bottom',100),i('s','shoes',100)];bags=[{'id':'h','kind':'hand','limit':300,'tare':0}];occ=[{'name':'City','dress':'casual'}];r=engine.plan_with_bags(items,occ,bags);assert r['improved'];assert not r['packing_preview']['unplaced'];assert 'light' in r['outfits'][0]['ids']
def test_validation_no_password_echo(monkeypatch):
    monkeypatch.setenv('INVITES_ENABLED','1');r=TestClient(app,headers={'Origin':'https://example.test'}).post('/api/join',json={'token':'x'*40,'password':'secret-short'});assert r.status_code==422 and 'secret-short' not in r.text and 'x'*40 not in r.text

def test_photo_reset_during_processing(monkeypatch):
    c=client();i=item(c);original=privacy.clean_photo
    def delayed(raw):
        data=original(raw)
        with storage.db() as conn:conn.execute('BEGIN IMMEDIATE');storage.reset(conn)
        return data
    monkeypatch.setattr(privacy,'clean_photo',delayed);assert c.post('/api/photos',json={'item':i,'base64':image()}).status_code==400;assert not c.get('/api/photos').json()


def test_privacy_notice_matches_copy_for_own_account(monkeypatch):
    monkeypatch.delenv('PRIVACY_INFO_JSON', raising=False)
    demo = client()
    ident = item(demo)
    photo = demo.post('/api/photos', json={'item': ident, 'base64': image()}).json()['id']
    ai.reserve('trip_parse', 1, 'synthetic-account-usage')
    storage.create_account('alice', 'alice-password-12345')
    other = client('alice', 'alice-password-12345')

    demo_notice = demo.get('/api/privacy/information').json()
    assert demo_notice['controller'] is None and demo_notice['status'].startswith('Entwurf')
    assert demo_notice['account_scope']['clothing_photos'] == 1
    assert demo_notice['account_scope']['ai_reservations'] == 1
    assert 'Kleidungsfotos' in demo_notice['categories']
    copied = demo.get('/api/privacy/copy').json()
    assert copied['information'] == demo_notice and copied['photos'][0]['id'] == photo

    isolated = other.get('/api/privacy/information').json()
    assert isolated['account_scope']['inventory_items'] == 0
    assert isolated['account_scope']['clothing_photos'] == 0
    assert isolated['account_scope']['ai_reservations'] == 0
    assert isolated['categories'] == ['Kontokennung']
    assert other.get('/api/privacy/copy').json()['photos'] == []

    dump = demo.get('/api/privacy/information')
    assert dump.headers['cache-control'] == 'no-store'


def test_operator_privacy_information_requires_valid_fields(monkeypatch):
    c = client()
    settings = {
        'controller': {'name': ' Beispielbetrieb ', 'contact': 'datenschutz@example.test'},
        'purposes': [{'purpose': 'Reiseplanung', 'legal_basis': 'Testangabe'}],
        'recipients': [{'name': 'Testhosting', 'purpose': 'Betrieb', 'processing_location': 'Testregion'}],
        'retention': 'Beispiel für eine dokumentierte Löschfrist',
        'data_sources': 'Eingaben des Kontos',
        'transfer_safeguards': 'Beispiel für Angaben zu Transfers',
    }
    monkeypatch.setenv('PRIVACY_INFO_JSON', json.dumps(settings))
    valid = c.get('/api/privacy/information').json()
    assert valid['controller']['name'] == 'Beispielbetrieb'
    assert valid['operator_information']['recipients'][0]['name'] == 'Testhosting'
    assert not valid['missing']
    assert c.get('/api/privacy/copy').json()['information'] == valid

    settings['controller']['contact'] = '   '
    settings['unexpected'] = 'synthetic-secondary-field'
    monkeypatch.setenv('PRIVACY_INFO_JSON', json.dumps(settings))
    invalid = c.get('/api/privacy/information')
    assert invalid.json()['operator_information'] is None
    assert invalid.json()['missing']
    assert 'synthetic-secondary-field' not in invalid.text
