import pytest,base64
from fastapi.testclient import TestClient
from app.main import app
from app import engine,ai
from concurrent.futures import ThreadPoolExecutor

@pytest.fixture(autouse=True)
def env(tmp_path,monkeypatch):
    for key,val in {'DATA_DIR':str(tmp_path),'DEMO_PASSWORD':'test-password-long-123','PUBLIC_ORIGIN':'https://example.test','AI_ENABLED':'0','AI_MONTH_LIMIT':'10','AI_DAY_LIMIT':'10','AI_TEXT_DAY_LIMIT':'10','AI_TEXT_MONTH_LIMIT':'10','AI_IMAGE_DAY_LIMIT':'10','AI_IMAGE_MONTH_LIMIT':'10','AI_AUDIO_DAY_LIMIT':'10','AI_AUDIO_MONTH_LIMIT':'10'}.items():monkeypatch.setenv(key,val)

@pytest.fixture
def client():
    return TestClient(app,headers={'Origin':'https://example.test','Authorization':'Basic '+base64.b64encode(b'demo:test-password-long-123').decode()})

def sample():return [{'id':'a','category':'top','grams':200,'formal':True},{'id':'b','category':'bottom','grams':500,'formal':True},{'id':'c','category':'shoes','grams':600,'formal':True},{'id':'d','category':'outer','grams':400,'formal':False}]
def test_plan_and_pack():
    items=sample(); occ=[{'name':'Dinner','dress':'formal'},{'name':'City','dress':'casual'}];p=engine.plan(items,occ)
    assert p[0]['ids']==p[1]['ids'];assert len(set(p[0]['ids']))==3
    r=engine.packing(items,[{'id':'h','kind':'hand','limit':1500,'tare':300}],p[0]['ids']*2)
    assert r['unplaced'];assert r['remaining']['h']>=0;assert not r['volume_checked']
def test_rescue_and_souvenir():
    assert engine.rescue(sample(),[{'name':'Dinner','dress':'formal'}],{'a','b','c'},['b'])[0]['gap']
    assert engine.souvenir(sample(),{'d':'h'},'h',5000,200)['overweight_grams']==4400
    assert engine.omit(sample(),[{'occasion':'City','ids':['a']}],'a')['saved_grams']==200

def test_budget_parallel():
    def go(i):
        try: ai.reserve('trip_parse',6,str(i));return True
        except ai.BudgetError:return False
    with ThreadPoolExecutor(max_workers=2) as pool: assert sum(pool.map(go,[1,2]))==1
    assert ai.usage()['reserved_units']==6

def test_ai_disabled():
    with pytest.raises(ai.BudgetError):ai.parse_trip('Paris',True)
    assert ai.usage()['calls']==0

def test_auth_and_origin(client):
    assert TestClient(app).get('/').status_code==401
    assert client.get('/').status_code==200
    assert client.post('/api/reset',json={'ids':[]},headers={'Origin':'https://bad.test'}).status_code==403

def test_full_flow(client):
    assert client.post('/api/items',json={'name':'Bad','category':'top','grams':-1,'source':'estimate'}).status_code==422
    for name,cat,g in [('Hemd','top',200),('Hose','bottom',500),('Schuhe','shoes',600)]:
        assert client.post('/api/items',json={'name':name,'category':cat,'grams':g,'source':'estimate','formal':True}).status_code==200
    t=client.post('/api/trips',json={'destination':'Paris','start':'2027-01-01','end':'2027-01-03','occasions':[{'name':'Dinner','dress':'formal'}],'bags':[{'id':'h','kind':'hand','limit':3000,'tare':500}]}).json()
    assert not t['approved']; ident=t['id']; assert 'packing' not in t
    t=client.post(f'/api/trips/{ident}/approve',json={'ids':[]}).json();assert t['packing']['remaining']['h']==1200
    assert client.post(f'/api/trips/{ident}/actual',json={'ids':list(t['packing']['assigned'])}).status_code==200
    assert len(client.get('/api/export').json()['application_data']['items'])==3
    assert client.post('/api/reset',json={'ids':[]}).status_code==200
    assert client.get('/api/state').json()['items']==[]

def parse_with_quote(text):
    quote = ai.trip_quote(text)
    return ai.parse_trip(text, True, quote['model'], quote['reserved_units'], quote['quote_token'])


def test_ai_cache_and_budget(monkeypatch):
    import io,json
    for k,v in {'AI_ENABLED':'1','AI_TEXT_MODEL':'mock-model','ROUTELLM_API_KEY':'fake-key','AI_TEXT_RESERVE':'6'}.items():monkeypatch.setenv(k,v)
    calls=[]
    def mock(req,timeout):
        calls.append(req); return io.BytesIO(json.dumps({'choices':[{'message':{'content':json.dumps({'destination':'Paris','start':None,'end':None,'occasions':[],'missing':['dates']})}}]}).encode())
    monkeypatch.setattr(ai.urllib.request,'urlopen',mock)
    assert parse_with_quote('Paris')['cached'] is False
    assert parse_with_quote('Paris')['cached'] is True
    with pytest.raises(ai.BudgetError):parse_with_quote('Rom')
    assert len(calls)==1 and ai.usage()['reserved_units']==6

def test_budget_survives_reset(client):
    ai.reserve('trip_parse',6,'unique')
    client.post('/api/reset',json={'ids':[]})
    assert ai.usage()['reserved_units']==6
