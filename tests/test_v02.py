from test_core import parse_with_quote
import base64,io,json,os,sqlite3,threading
from datetime import date,timedelta
from concurrent.futures import ThreadPoolExecutor
import pytest
from fastapi.testclient import TestClient
from app import engine,ai,storage,weather
from app.main import app
from app.schemas import Item,Trip,Bag,WeatherQuery
@pytest.fixture(autouse=True)
def env(tmp_path,monkeypatch):
    for key,val in {'DATA_DIR':str(tmp_path),'DEMO_PASSWORD':'test-password-long-123','PUBLIC_ORIGIN':'https://example.test','AI_ENABLED':'0','AI_MONTH_LIMIT':'100','AI_DAY_LIMIT':'100','AI_TEXT_DAY_LIMIT':'100','AI_TEXT_MONTH_LIMIT':'100','AI_IMAGE_DAY_LIMIT':'100','AI_IMAGE_MONTH_LIMIT':'100','AI_AUDIO_DAY_LIMIT':'100','AI_AUDIO_MONTH_LIMIT':'100','AI_MODELS_JSON':'[]','WEATHER_ENABLED':'0'}.items():monkeypatch.setenv(key,val)
    for k in ('AI_TEXT_MODEL','AI_TEXT_RESERVE','AI_USER_MONTH_LIMIT','AI_TASK_MONTH_CALLS_TRIP_PARSE'):monkeypatch.delenv(k,raising=False)
    weather.cache.clear()
def client(user='demo',pw='test-password-long-123'):
    return TestClient(app,headers={'Origin':'https://example.test','Authorization':'Basic '+base64.b64encode(f'{user}:{pw}'.encode()).decode()})
def it(id,cat='top',g=100,**kwargs):return {'id':id,'name':id,'category':cat,'grams':g,'formal':True,'source':'measured',**kwargs}
def bag(id='h',limit=1000,tare=0,kind='hand',**kw):return {'id':id,'limit':limit,'tare':tare,'kind':kind,**kw}
def occ(name='City',**kw):return {'name':name,'dress':'casual',**kw}
def sample():return [it('t'),it('b','bottom'),it('s','shoes')]
@pytest.mark.parametrize('weights,capacities,expected',[( [6,5,3,2,2,2],[10,10],0),([8,8,4],[10,10],1),([1,1,1],[3],0),([11],[10],1),([10,10],[10,10],0),([3,3,3],[6,2],1),([2,4,6],[6,6],0),([1,2],[1,1],1)])
def test_exact_packing(weights,capacities,expected):
    items=[it(str(k),g=g) for k,g in enumerate(weights)];r=engine.packing(items,[bag(str(k),c) for k,c in enumerate(capacities)],[i['id'] for i in items]);assert len(r['unplaced'])==expected;assert r['solver_status']=='optimal';assert all(x>=0 for x in r['remaining'].values());assert len(r['assigned'])+len(r['unplaced'])==len(items)
def test_required_priority():assert engine.packing([it('a',g=9),it('b',g=4),it('c',g=4)],[bag(limit=9)],['b','c'],['a'])['assigned']=={'a':'h'}
def test_volume():
    r=engine.packing([it('a',volume_ml=200),it('b',volume_ml=200)],[bag(volume_ml=300)],['a','b']);assert len(r['unplaced'])==1 and r['volume_checked']
def test_unknown_volume():assert not engine.packing([it('a')],[bag(volume_ml=300)],['a'])['volume_checked']
def test_tare():assert engine.packing([it('a',g=90)],[bag(limit=100,tare=20)],['a'])['unplaced']==['a']
def test_return_limit():assert engine.packing([it('a',g=90)],[bag(limit=100,return_limit=80)],['a'],return_flight=True)['unplaced']==['a']
def test_worn():assert engine.packing([it('a')],[],['a'],worn=['a'])['worn']==['a']
def test_unknown_id():assert engine.packing([],[],['unknown'])['unplaced']==['unknown']
def test_no_bags():assert engine.packing([it('a')],[],['a'])['unplaced']==['a']
def test_unique():assert engine.packing([it('a')],[bag()],['a','a'])['remaining']['h']==900
@pytest.mark.parametrize('temp,rain,outer,expected',[(20,False,False,False),(8,False,False,True),(8,False,True,False),(20,True,False,True),(20,True,True,False)])
def test_weather_outfits(temp,rain,outer,expected):
    items=sample()+([it('j','outer',rainproof=True)] if outer else []);assert engine.plan(items,[occ(temperature=temp,rain=rain)])[0]['gap']==expected
def test_temperature_range():assert engine.plan([it('t',min_temp=25),*sample()[1:]],[occ(temperature=15)])[0]['gap']
def test_preference():assert 'favorite' in engine.plan(sample()+[it('favorite',preference=5)],[occ()])[0]['ids']
def test_style():assert engine.plan([it('t',style='sport'),*sample()[1:]],[occ(style='business')])[0]['gap']
def test_formal():assert engine.plan([it('t',formal=False),*sample()[1:]],[{'name':'Dinner','dress':'formal'}])[0]['gap']
def test_wears():assert engine.plan([it('t',wears=1),*sample()[1:]],[occ(day=0),occ(day=1)])[1]['gap']
def test_laundry():assert not engine.plan([it('t',wears=1),*sample()[1:]],[occ(day=0),occ(day=1)],[1])[1]['gap']
def test_reuse():assert engine.plan(sample(),[occ(day=0),occ(day=1)])[0]['ids']==engine.plan(sample(),[occ(day=0),occ(day=1)])[1]['ids']
def test_rescue_later():assert [x['gap'] for x in engine.rescue(sample(),[occ(day=0),occ(day=2)],{'t','b','s'},unavailable={'t':2})]==[True,False]
def test_rescue_actual():assert engine.rescue(sample(),[occ()],{'t','b'})[0]['gap']
def test_omit():assert engine.omit(sample(),engine.plan(sample(),[occ()]),'t')['saved_grams']==100
def test_kombi_joint():assert engine.kombi([it('s','shoes')])[0]['new_combinations']>=1
@pytest.mark.parametrize('extra,remaining,relief,over',[(0,100,0,0),(300,100,200,0),(500,100,350,50),(200,300,0,0)])
def test_souvenir(extra,remaining,relief,over):
    r=engine.souvenir([it('t',g=150),it('j','outer',200)],{'t':'h','j':'h'},'h',extra,remaining);assert r['relief_grams']==relief and r['overweight_grams']==over
@pytest.mark.parametrize('data',[{'limit':100,'tare':101},{'limit':100,'tare':90,'return_limit':80},{'limit':0,'tare':0}])
def test_bag_validation(data):
    with pytest.raises(ValueError):Bag(id='h',kind='hand',**data)
def test_invalid_temp():
    with pytest.raises(ValueError):Item(name='x',category='top',grams=100,source='estimate',min_temp=20,max_temp=10)
def test_owner_isolation():
    storage.create_account('alice','alice-password-12345');a=client('alice','alice-password-12345');d=client();assert a.post('/api/items',json={'name':'A','category':'top','grams':100,'source':'estimate'}).status_code==200;assert not d.get('/api/state').json()['items'];assert a.get('/api/state').json()['items'][0]['name']=='A';assert a.post('/api/usage/limits',json={'month':1,'day':1}).status_code==403;assert a.post('/api/models/refresh',json={'ids':[]}).status_code==403
@pytest.mark.parametrize('u,p',[('demo','wrong'),('unknown','test-password-long-123'),('alice','wrong')])
def test_auth(u,p):assert client(u,p).get('/api/state').status_code==401
def test_migration():
    path=storage.path();c=sqlite3.connect(path);c.execute('CREATE TABLE state(id INTEGER PRIMARY KEY,body TEXT)');c.execute('INSERT INTO state VALUES(1,?)',(json.dumps({'items':[it('x')],'trips':[]}),));c.commit();c.close()
    with storage.db() as c:assert storage.read(c)['items'][0]['id']=='x';assert not c.execute("SELECT 1 FROM sqlite_master WHERE name='state'").fetchone()
def test_storage_fk():
    with storage.db() as c:
        with pytest.raises(sqlite3.IntegrityError):c.execute('INSERT INTO inventory VALUES(?,?,?)',('absent','id','{}'))
def test_generation():
    with storage.db() as c:old=storage.generation(c);storage.reset(c);assert storage.generation(c)==old+1
    with pytest.raises(ai.BudgetError):ai.reserve('trip_parse',1,'x',old)
def test_reset_during_ai(monkeypatch):
    for k,v in {'AI_ENABLED':'1','AI_TEXT_MODEL':'mock','AI_TEXT_RESERVE':'10','ROUTELLM_API_KEY':'fake'}.items():monkeypatch.setenv(k,v)
    def respond(req,timeout):
        with storage.db() as c:c.execute('BEGIN IMMEDIATE');storage.reset(c)
        return io.BytesIO(json.dumps({'choices':[{'message':{'content':'{"destination":"Paris"}'}}]}).encode())
    monkeypatch.setattr(ai.urllib.request,'urlopen',respond)
    with pytest.raises(ai.BudgetError,match='Löschung'):parse_with_quote('Paris')
    with storage.db() as c:assert not c.execute('SELECT * FROM ai_cache').fetchall();assert c.execute('SELECT owner FROM ai_ledger').fetchone()[0] is None
    assert ai.usage()['reserved_units']==10
@pytest.mark.parametrize('month,day,code',[(50,10,200),(101,10,409),(50,51,409),(0,0,200)])
def test_limit_api(month,day,code):assert client().post('/api/usage/limits',json={'month':month,'day':day}).status_code==code
def test_limit_enforced():
    ai.update_limits(5,5);ai.reserve('trip_parse',5,'k');
    with pytest.raises(ai.BudgetError):ai.reserve('trip_parse',1,'k2')
def test_model_register(monkeypatch):
    rows=[{'id':i,'tasks':['trip_parse'],'approved':a,'input_units_per_million':p,'output_units_per_million':p} for i,a,p in [('exp',True,10000),('cheap',True,1000),('not-approved',False,1)]];monkeypatch.setenv('AI_MODELS_JSON',json.dumps(rows));assert ai.select_model('trip_parse',1000,1000)==('cheap',2)
def test_no_model():
    with pytest.raises(ai.BudgetError):ai.select_model('trip_parse',1000,1000)
def test_bad_registry(monkeypatch):
    monkeypatch.setenv('AI_MODELS_JSON','[{"id":"x"}]');
    with pytest.raises(ai.BudgetError):ai.registry()
def test_task_quota(monkeypatch):
    monkeypatch.setenv('AI_TASK_MONTH_CALLS_TRIP_PARSE','1');ai.reserve('trip_parse',1,'a');
    with pytest.raises(ai.BudgetError):ai.reserve('trip_parse',1,'b')
def test_weather_cached(monkeypatch):
    monkeypatch.setenv('WEATHER_ENABLED','1');today=date.today();q=WeatherQuery(latitude=10,longitude=20,start=today,end=today,confirmed=True);calls=[]
    def mock(url,timeout):calls.append(url);return io.BytesIO(json.dumps({'daily':{'time':[str(today)],'temperature_2m_min':[10],'temperature_2m_max':[20],'precipitation_probability_max':[30]}}).encode())
    monkeypatch.setattr(weather,'urlopen',mock);assert not weather.forecast(q)['cached'];assert weather.forecast(q)['cached'];assert len(calls)==1
@pytest.mark.parametrize('confirmed,offset',[(False,0),(True,20),(True,-1)])
def test_weather_reject(monkeypatch,confirmed,offset):
    monkeypatch.setenv('WEATHER_ENABLED','1');d=date.today()+timedelta(days=offset)
    with pytest.raises(weather.WeatherError):weather.forecast(WeatherQuery(latitude=0,longitude=0,start=d,end=d,confirmed=confirmed))
@pytest.mark.parametrize('task,consent,confirmed,code',[('vision',False,True,200),('transcribe',False,True,200),('avatar',False,True,409),('gallery',True,True,200),('vision',False,False,409)])
def test_media_contract(task,consent,confirmed,code):
    r=client().post('/api/ai/media/prepare',json={'task':task,'consent':consent,'confirmed':confirmed});assert r.status_code==code
    if code==200:assert r.json()['billable_calls']==0 and r.json()['status']=='not_connected'
def test_offline_assets():
    c=client();assert 'Offline-Packliste' in c.get('/static/ui.js').text;assert c.get('/static/logo.png').status_code==200

def test_relational_trip_and_owner_isolation():
    storage.create_account('bob','bob-password-123456');a=client('bob','bob-password-123456');d=client();ids=[]
    for i in sample():
        body={k:v for k,v in i.items() if k!='id'};r=a.post('/api/items',json=body);assert r.status_code==200;ids.append(r.json()['id'])
    body={'destination':'Paris','start':'2027-01-01','end':'2027-01-04','occasions':[occ('day0',day=0),occ('day2',day=2)],'bags':[bag(limit=1000)],'required':[ids[0]],'worn':[ids[2]]}
    r=a.post('/api/trips',json=body);assert r.status_code==200;t=r.json();ident=t['id'];assert d.get(f'/api/trips/{ident}/hand-preview').status_code==404
    assert a.get(f'/api/trips/{ident}/hand-preview').json()['packing']['worn']==[ids[2]]
    assert a.post(f'/api/trips/{ident}/approve',json={'ids':[]}).status_code==200
    assert a.post(f'/api/trips/{ident}/actual',json={'ids':ids[:2]}).status_code==200
    r=a.post(f'/api/trips/{ident}/simulate',json={'mode':'odyssey','duration':'48h'});assert len(r.json()['outfits'])==1
    assert a.post(f'/api/trips/{ident}/simulate',json={'mode':'odyssey','duration':'all'}).status_code==200
    with storage.db() as c:
        assert c.execute('SELECT COUNT(*) FROM outfit_items').fetchone()[0]==6;assert c.execute('SELECT COUNT(*) FROM assignments').fetchone()[0]==2;assert c.execute('PRAGMA foreign_key_check').fetchall()==[]
    assert d.get('/api/export').json()['application_data']['trips']==[]
    assert a.post('/api/reset',json={'ids':[]}).status_code==200;assert not a.get('/api/state').json()['trips']

def test_model_catalog_mock(monkeypatch):
    monkeypatch.setenv('AI_CATALOG_ENABLED', '1')
    monkeypatch.setenv('ABACUS_API_KEY','fake');monkeypatch.setattr(ai.urllib.request,'urlopen',lambda req,timeout:io.BytesIO(b'{"data":[{"id":"fake"}]}'));r=client().post('/api/models/refresh',json={'ids':[]});assert r.status_code==200 and r.json()['catalog']['data'][0]['id']=='fake'

def test_model_catalog_disabled_even_with_platform_key(monkeypatch):
    monkeypatch.delenv('AI_CATALOG_ENABLED', raising=False)
    monkeypatch.setenv('ABACUS_API_KEY', 'synthetic-platform-key')
    calls = []
    monkeypatch.setattr(ai.urllib.request, 'urlopen', lambda *args, **kwargs: calls.append(args))
    response = client().post('/api/models/refresh', json={'ids': []})
    assert response.status_code == 409
    assert not calls


def test_token_usage_mock(monkeypatch):
    for k,v in {'AI_ENABLED':'1','AI_TEXT_MODEL':'mock','AI_TEXT_RESERVE':'10','ROUTELLM_API_KEY':'fake'}.items():monkeypatch.setenv(k,v)
    monkeypatch.setattr(ai.urllib.request,'urlopen',lambda req,timeout:io.BytesIO(json.dumps({'choices':[{'message':{'content':'{"destination":"Paris"}'}}],'usage':{'prompt_tokens':21,'completion_tokens':9}}).encode()))
    parse_with_quote('Paris');assert ai.usage()['tasks'][0]['input_tokens']==21;assert ai.usage()['tasks'][0]['output_tokens']==9

def test_weather_failure(monkeypatch):
    monkeypatch.setenv('WEATHER_ENABLED','1');monkeypatch.setattr(weather,'urlopen',lambda *a,**k:(_ for _ in ()).throw(OSError('fake network')));d=date.today()
    with pytest.raises(weather.WeatherError,match='Keine Werte erfunden'):weather.forecast(WeatherQuery(latitude=1,longitude=2,start=d,end=d,confirmed=True))

def test_storyboard():
    from app.media import gallery_plan
    t={'destination':'Paris','outfits':[{'occasion':'City','ids':['a'],'gap':False},{'occasion':'Dinner','ids':[],'gap':True}]};r=gallery_plan(t,10);assert r['billable_calls']==0 and len(r['scenes'])==10;assert all(s['outfit_number']==1 for s in r['scenes'])

def test_gallery_without_outfit():
    from app.media import gallery_plan
    with pytest.raises(ai.BudgetError):gallery_plan({'destination':'Paris','outfits':[]},10)

def test_v01_migration_complete_trip():
    items=sample();p=engine.plan(items,[occ()]);packing=engine.packing(items,[bag()],p[0]['ids']);trip={'id':'old-trip','destination':'Paris','start':'2027-01-01','end':'2027-01-02','items_snapshot':items,'bags':[bag()],'occasions':[occ()],'outfits':p,'approved':True,'required':[],'actual':['t'],'packing':packing};path=storage.path();c=sqlite3.connect(path);c.execute('CREATE TABLE state(id INTEGER PRIMARY KEY,body TEXT)');c.execute('INSERT INTO state VALUES(1,?)',(json.dumps({'items':items,'trips':[trip]}),));c.commit();c.close()
    with storage.db() as c:
        t=storage.read(c)['trips'][0];assert t['packing']['assigned']==packing['assigned'];assert t['outfits']==p;assert t['actual']==['t'];assert c.execute('PRAGMA foreign_key_check').fetchall()==[]
    with storage.db() as c:assert storage.read(c)['trips'][0]['id']=='old-trip'

def test_gallery_api_and_omit():
    c=client();ids=[]
    for i in sample():ids.append(c.post('/api/items',json={k:v for k,v in i.items() if k!='id'}).json()['id'])
    t=c.post('/api/trips',json={'destination':'Paris','start':'2027-01-01','end':'2027-01-02','occasions':[occ()],'bags':[bag()]}).json();base=f"/api/trips/{t['id']}";assert c.post(base+'/gallery-preview',json={'task':'gallery','confirmed':True,'count':10}).status_code==400
    c.post(base+'/approve',json={'ids':[]});r=c.post(base+'/gallery-preview',json={'task':'gallery','confirmed':True,'count':10});assert r.status_code==200 and len(r.json()['scenes'])==10
    assert c.post(base+'/gallery-preview',json={'task':'gallery','confirmed':True,'reference_ids':['x'],'count':10}).status_code==409
    r=c.post(base+'/simulate',json={'mode':'omit','item':ids[0]});assert r.status_code==200;assert r.json()['net_planned_savings_grams']==300 and r.json()['alternatives'][0]['gap']


def test_measured_part_uses_fitting_rotated_bag():
    item = it('shirt', dimensions_cm=[30, 22, 4])
    bags = [
        bag('narrow', dimensions_cm=[50, 20, 10]),
        bag('rotated', dimensions_cm=[10, 35, 25]),
    ]
    packed = engine.packing([item], bags, ['shirt'])
    assert packed['assigned'] == {'shirt': 'rotated'}
    assert packed['dimensions_unchecked'] == []
    assert packed['dimensions_too_large'] == []


def test_oversized_item_and_missing_dimensions():
    item = it('garment', dimensions_cm=[60, 20, 3])
    narrow = bag('narrow', dimensions_cm=[50, 30, 10])
    packed = engine.packing([item], [narrow], ['garment'], required=['garment'])
    assert packed['unplaced'] == packed['dimensions_too_large'] == ['garment']
    assert not packed['assigned']

    unknown = bag('unmeasured')
    packed = engine.packing([item], [narrow, unknown], ['garment'])
    assert packed['assigned'] == {'garment': 'unmeasured'}
    assert packed['dimensions_unchecked'] == ['garment']
    assert packed['dimensions_too_large'] == []


@pytest.mark.parametrize('dimensions', [[12, 4], [12, 4, 0], [301, 4, 5], [12, 4, True]])
def test_invalid_dimensions_rejected_by_item_api(dimensions):
    payload = {'name': 'Messstück', 'category': 'other', 'grams': 40,
               'source': 'measured', 'dimensions_cm': dimensions}
    assert client().post('/api/items', json=payload).status_code == 422


def test_return_preview_prefers_existing_placement_when_it_fits():
    items = [it('a', g=200), it('b', g=100)]
    bags = [bag('h', limit=400, return_limit=300), bag('c', limit=400, return_limit=300, kind='checked')]
    assigned = {'a': 'c', 'b': 'h'}
    result = engine.packing(items, bags, ['a', 'b'], return_flight=True,
                            preferred_assignment=assigned)
    assert result['assigned'] == assigned
    assert not result['unplaced']


def test_parallel_image_tasks_share_one_atomic_budget(monkeypatch):
    from concurrent.futures import ThreadPoolExecutor

    monkeypatch.setenv('AI_IMAGE_DAY_LIMIT', '6')
    monkeypatch.setenv('AI_IMAGE_MONTH_LIMIT', '12')

    def reserve(task):
        try:
            ai.reserve(task, 6, task)
        except ai.BudgetError:
            return False
        return True

    with ThreadPoolExecutor(max_workers=3) as pool:
        assert sum(pool.map(reserve, ('vision', 'gallery', 'avatar'))) == 1
    assert reserve('transcribe')
    assert reserve('trip_parse')
    usage = ai.usage()
    assert usage['reserved_units'] == 18
    assert usage['modalities']['image'] == {
        'reserved_units': 6, 'today_units': 6, 'monthly_limit': 12, 'daily_limit': 6,
    }
    assert usage['modalities']['text']['today_units'] == usage['modalities']['audio']['today_units'] == 6


def test_monthly_modality_budget_survives_change_of_day(monkeypatch):
    monkeypatch.setenv('AI_IMAGE_DAY_LIMIT', '6')
    monkeypatch.setenv('AI_IMAGE_MONTH_LIMIT', '6')
    monkeypatch.setattr(ai, 'period', lambda: ('2027-02', '2027-02-01'))
    ai.reserve('vision', 6, 'first-day')
    monkeypatch.setattr(ai, 'period', lambda: ('2027-02', '2027-02-02'))
    with pytest.raises(ai.BudgetError, match='KI-Modalität'):
        ai.reserve('avatar', 1, 'next-day')
    usage = ai.usage()['modalities']['image']
    assert usage['today_units'] == 0 and usage['reserved_units'] == 6


def test_missing_modality_limit_blocks_before_provider(monkeypatch):
    monkeypatch.delenv('AI_TEXT_MONTH_LIMIT')
    monkeypatch.setenv('AI_ENABLED', '1')
    monkeypatch.setenv('AI_TEXT_MODEL', 'mock-model')
    monkeypatch.setenv('AI_TEXT_RESERVE', '6')
    monkeypatch.setenv('ROUTELLM_API_KEY', 'synthetic-key')
    calls = []
    monkeypatch.setattr(ai.urllib.request, 'urlopen', lambda *args, **kwargs: calls.append(args))

    c = client()
    quote = c.post('/api/text-quote', json={'text': 'Testreise'}).json()
    response = c.post('/api/ai/parse-trip', json={
        'text': 'Testreise', 'confirmed': True, 'model': 'mock-model', 'units': 6,
        'quote_token': quote['quote_token'],
    })
    assert response.status_code == 409
    assert 'KI-Modalität' in response.json()['detail']
    assert not calls
    assert ai.usage()['calls'] == 0
    with pytest.raises(ai.BudgetError, match='ohne Budgetgruppe'):
        ai.reserve('unbekannt', 1, 'blocked')


def test_modality_totals_hide_other_accounts():
    account = storage.create_account('alice', 'long-enough-password')
    ai.reserve('gallery', 5, 'operator-image')
    token = storage.owner.set(account)
    try:
        ai.reserve('transcribe', 3, 'alice-audio')
    finally:
        storage.owner.reset(token)

    own = client('alice', 'long-enough-password').get('/api/usage').json()
    assert own['modality_scope'] == 'account'
    assert own['modalities']['image']['reserved_units'] == 0
    assert own['modalities']['audio']['reserved_units'] == 3
    admin = client().get('/api/usage').json()
    assert admin['modality_scope'] == 'instance'
    assert admin['modalities']['image']['reserved_units'] == 5
    assert admin['modalities']['audio']['reserved_units'] == 3
