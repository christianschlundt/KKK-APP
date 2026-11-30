import base64,io,json,wave
import pytest
from PIL import Image
from fastapi.testclient import TestClient
from app import ai,storage,multimodal,sessions,recovery
from app.main import app

@pytest.fixture(autouse=True)
def env(tmp_path,monkeypatch):
    settings={'DATA_DIR':str(tmp_path),'DEMO_PASSWORD':'test-password-long-123','PUBLIC_ORIGIN':'https://example.test','AI_ENABLED':'1','MEDIA_AI_ENABLED':'1','ROUTELLM_API_KEY':'fake-key','AI_MONTH_LIMIT':'100','AI_DAY_LIMIT':'100','AI_TEXT_DAY_LIMIT':'100','AI_TEXT_MONTH_LIMIT':'100','AI_IMAGE_DAY_LIMIT':'100','AI_IMAGE_MONTH_LIMIT':'100','AI_AUDIO_DAY_LIMIT':'100','AI_AUDIO_MONTH_LIMIT':'100','AI_MODELS_JSON':json.dumps([{'id':'expensive','tasks':['vision','transcribe'],'approved':True,'input_units_per_million':1000,'output_units_per_million':1000,'media_reserve_units':{'vision':12,'transcribe':9}},{'id':'cheap','tasks':['vision','transcribe'],'approved':True,'input_units_per_million':100,'output_units_per_million':100,'media_reserve_units':{'vision':5,'transcribe':3}}]),'SESSIONS_ENABLED':'1','RECOVERY_ENABLED':'1'}
    for k,v in settings.items():monkeypatch.setenv(k,v)
    for k in ('AI_USER_MONTH_LIMIT','AI_TASK_MONTH_CALLS_VISION','AI_TASK_MONTH_CALLS_TRANSCRIBE'):monkeypatch.delenv(k,raising=False)
def client(user='demo',pw='test-password-long-123'):
    return TestClient(app,base_url='https://example.test',headers={'Origin':'https://example.test','Authorization':'Basic '+base64.b64encode(f'{user}:{pw}'.encode()).decode()})
def browser():return TestClient(app,base_url='https://example.test',headers={'Origin':'https://example.test'})
def image():
    out=io.BytesIO();Image.new('RGB',(16,16),'blue').save(out,'PNG');return base64.b64encode(out.getvalue()).decode()
def audio(rate=16000,channels=1,width=2):
    out=io.BytesIO()
    with wave.open(out,'wb') as f:f.setparams((channels,width,rate,0,'NONE','not compressed'));f.writeframes(bytes(100*channels*width))
    return base64.b64encode(out.getvalue()).decode()
DRAFT={'items':[{'name':'Hemd','category':'top','color':'blau','pattern':'plain','style':'business'},{'name':'Hose','category':'bottom','color':'weiß','pattern':'plain','style':'casual'}]}
def mock(monkeypatch,answer=DRAFT,hook=None):
    calls=[]
    def urlopen(req,timeout):
        calls.append(json.loads(req.data));
        if hook:hook()
        return io.BytesIO(json.dumps({'choices':[{'message':{'content':json.dumps(answer)}}],'usage':{'prompt_tokens':20,'completion_tokens':30}}).encode())
    monkeypatch.setattr(multimodal.urllib.request,'urlopen',urlopen);return calls
def payload(task='vision',**kw):return {'base64':image() if task=='vision' else audio(),'confirmed':True,'model':'cheap','units':5 if task=='vision' else 3,**kw}
def test_quote_no_call(monkeypatch):
    calls=mock(monkeypatch);assert client().get('/api/ai/media-quote/vision').json()['reserved_units']==5;assert not calls;assert ai.usage()['calls']==0
def test_vision_cache(monkeypatch):
    calls=mock(monkeypatch);c=client();r=c.post('/api/ai/vision',json=payload());assert r.status_code==200,r.text;assert len(r.json()['draft']['items'])==2;assert calls[0]['model']=='cheap';assert calls[0]['messages'][1]['content'][1]['image_url']['url'].startswith('data:image/jpeg;base64,');assert c.post('/api/ai/vision',json=payload()).json()['cached'];assert len(calls)==1;assert ai.usage()['reserved_units']==5;assert not c.get('/api/state').json()['items']
def test_audio(monkeypatch):
    calls=mock(monkeypatch,{'text':'Paris im Mai'});r=client().post('/api/ai/transcribe',json=payload('transcribe'));assert r.status_code==200,r.text;assert r.json()['draft']['text']=='Paris im Mai';assert calls[0]['messages'][1]['content'][1]['input_audio']['format']=='wav';assert ai.usage()['reserved_units']==3
@pytest.mark.parametrize('rate,channels,width',[(44100,1,2),(16000,2,2),(16000,1,1)])
def test_bad_audio(rate,channels,width):
    with pytest.raises(ai.BudgetError):multimodal.clean_wav(audio(rate,channels,width))
@pytest.mark.parametrize('change',[{'confirmed':False},{'units':4},{'model':'expensive'},{'base64':'bad!'}])
def test_vision_reject(monkeypatch,change):
    calls=mock(monkeypatch);assert client().post('/api/ai/vision',json=payload(**change)).status_code==409;assert not calls;assert ai.usage()['calls']==0
@pytest.mark.parametrize('key',['AI_ENABLED','MEDIA_AI_ENABLED'])
def test_disabled(monkeypatch,key):
    monkeypatch.setenv(key,'0');calls=mock(monkeypatch);assert client().post('/api/ai/vision',json=payload()).status_code==409;assert not calls
@pytest.mark.parametrize('key,value',[('AI_DAY_LIMIT','4'),('AI_MONTH_LIMIT','4'),('AI_USER_MONTH_LIMIT','4'),('AI_TASK_MONTH_CALLS_VISION','0')])
def test_budget(monkeypatch,key,value):
    monkeypatch.setenv(key,value);calls=mock(monkeypatch);assert client().post('/api/ai/vision',json=payload()).status_code==409;assert not calls
@pytest.mark.parametrize('answer',[{'items':[{'name':'x','category':'x'}]},{'items':[],'grams':2}])
def test_bad_response(monkeypatch,answer):
    calls=mock(monkeypatch,answer);assert client().post('/api/ai/vision',json=payload()).status_code==409;assert len(calls)==1;assert ai.usage()['reserved_units']==5

def test_clear_during_call(monkeypatch):
    def clear():
        with storage.db() as c:c.execute('UPDATE accounts SET generation=generation+1 WHERE id=?',(storage.owner.get(),));c.execute('DELETE FROM ai_cache WHERE owner=?',(storage.owner.get(),))
    mock(monkeypatch,hook=clear);assert client().post('/api/ai/vision',json=payload()).status_code==409
    with storage.db() as c:assert c.execute('SELECT COUNT(*) FROM ai_cache').fetchone()[0]==0

def test_cache_clear(monkeypatch):
    calls=mock(monkeypatch);c=client();assert c.post('/api/ai/vision',json=payload()).status_code==200;assert c.post('/api/privacy/clear-ai-cache',json={'ids':[]}).status_code==200;assert not c.get('/api/privacy/copy').json()['ai_cache'];assert c.post('/api/ai/vision',json=payload()).status_code==200;assert len(calls)==2

def test_cache_isolation(monkeypatch):
    calls=mock(monkeypatch);storage.create_account('alice','alice-password-12345');assert client().post('/api/ai/vision',json=payload()).status_code==200;assert client('alice','alice-password-12345').post('/api/ai/vision',json=payload()).status_code==200;assert len(calls)==2

def test_registry_requires_media_ceiling(monkeypatch):
    monkeypatch.setenv('AI_MODELS_JSON',json.dumps([{'id':'cheap','tasks':['vision'],'approved':True,'input_units_per_million':1,'output_units_per_million':1}]));assert client().get('/api/ai/media-quote/vision').status_code==409

def test_session():
    c=browser();assert c.get('/').url.path=='/login';r=c.post('/api/login',json={'username':'demo','password':'test-password-long-123'});assert r.status_code==200;assert 'HttpOnly' in r.headers['set-cookie'] and 'Secure' in r.headers['set-cookie'] and 'SameSite=strict' in r.headers['set-cookie'];assert c.get('/api/state').status_code==200;assert c.post('/api/logout',json={'ids':[]}).status_code==200;assert c.get('/api/state').status_code==401

def test_session_expiry():
    c=browser();assert c.post('/api/login',json={'username':'demo','password':'test-password-long-123'}).status_code==200
    with storage.db() as db:db.execute('UPDATE sessions SET expires=0')
    assert c.get('/api/state').status_code==401

def test_session_origin():
    c=browser();assert c.post('/api/login',json={'username':'demo','password':'test-password-long-123'},headers={'Origin':'https://wrong.test'}).status_code==403;assert c.post('/api/login',json={'username':'demo','password':'test-password-long-123'}).status_code==200;assert c.post('/api/reset',json={'ids':[]},headers={'Origin':'https://wrong.test'}).status_code==403

def test_session_account_delete():
    storage.create_account('alice','alice-password-12345');c=browser();assert c.post('/api/login',json={'username':'alice','password':'alice-password-12345'}).status_code==200;assert c.post('/api/privacy/delete-account',json={'confirmation':'KONTO LÖSCHEN'}).status_code==200;assert c.get('/api/state').status_code==401

def test_recovery():
    storage.create_account('alice','alice-password-12345');c=browser();assert c.post('/api/login',json={'username':'alice','password':'alice-password-12345'}).status_code==200;token=recovery.issue('alice');assert c.post('/api/recover',json={'token':token,'password':'new-password-12345'}).status_code==200;assert c.get('/api/state').status_code==401;assert c.post('/api/recover',json={'token':token,'password':'another-password-12345'}).status_code==400;assert client('alice','alice-password-12345').get('/api/state').status_code==401;assert client('alice','new-password-12345').get('/api/state').status_code==200

def test_recovery_expiry():
    storage.create_account('alice','alice-password-12345');token=recovery.issue('alice');
    with storage.db() as db:db.execute('UPDATE recovery SET expires=0')
    assert browser().post('/api/recover',json={'token':token,'password':'new-password-12345'}).status_code==400

def test_import():
    c=client();r=c.post('/api/import/utensils',json={'text':'Schnorchel; 250\nBrille; 100\nSchnorchel; 250'});assert r.status_code==200,r.text;assert len(r.json()['added'])==2 and r.json()['duplicates']==1;assert len(c.get('/api/state').json()['items'])==2;assert c.post('/api/import/utensils',json={'text':'Schnorchel; 250'}).json()['duplicates']==1
@pytest.mark.parametrize('bad',['Name','Name;0','Name;-1','Name;1.5','Name;50001','Name;abc'])
def test_import_atomic(bad):
    c=client();assert c.post('/api/import/utensils',json={'text':'Gut; 20\n'+bad}).status_code==400;assert not c.get('/api/state').json()['items']
def test_stations():
    c=client();body={'destination':'Paris/Lyon','start':'2027-01-01','end':'2027-01-05','occasions':[{'name':'Museum','day':2}],'bags':[{'id':'h','kind':'hand','limit':1000,'tare':100}],'stations':[{'name':'Paris','first_day':0,'last_day':2},{'name':'Lyon','first_day':3,'last_day':4}]};r=c.post('/api/trips',json=body);assert r.status_code==200,r.text;assert c.get('/api/state').json()['trips'][0]['stations']==body['stations'];body['stations'][1]['last_day']=6;assert c.post('/api/trips',json=body).status_code==422

def test_auto_model_rejected(monkeypatch):
    monkeypatch.setenv('AI_MODELS_JSON',json.dumps([{'id':'auto','tasks':['vision','trip_parse'],'approved':True,'input_units_per_million':1,'output_units_per_million':1,'media_reserve_units':{'vision':1}}]));monkeypatch.setenv('AI_TEXT_MODEL','auto');monkeypatch.setenv('AI_TEXT_RESERVE','1')
    with pytest.raises(ai.BudgetError):ai.select_model('trip_parse',10,10)
    with pytest.raises(ai.BudgetError):multimodal.media_model('vision')
