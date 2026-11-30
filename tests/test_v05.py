import base64,io,json
import pytest
from PIL import Image
from app import ai,image_ai,storage
from test_v04 import env,client,image

@pytest.fixture
def setup(monkeypatch):
    monkeypatch.setenv('IMAGE_AI_ENABLED','1');monkeypatch.setenv('AI_MODELS_JSON',json.dumps([{'id':'approved-image','tasks':['avatar','gallery'],'approved':True,'input_units_per_million':1,'output_units_per_million':1,'media_reserve_units':{'avatar':7,'gallery':9}}]))
    c=client()
    for name,category in [('Hemd','top'),('Hose','bottom'),('Schuhe','shoes')]:assert c.post('/api/items',json={'name':name,'category':category,'grams':200,'source':'measured'}).status_code==200
    r=c.post('/api/trips',json={'destination':'Paris','start':'2027-01-01','end':'2027-01-02','occasions':[{'name':'Stadt'}],'bags':[{'id':'h','kind':'hand','limit':5000,'tare':1000}]});assert r.status_code==200,r.text
    tid=r.json()['id'];assert c.post(f'/api/trips/{tid}/approve',json={'ids':[]}).status_code==200
    return c,tid

def mock(monkeypatch,url=None,hook=None):
    calls=[]
    def request(req,timeout):
        calls.append(json.loads(req.data))
        if hook:hook()
        return io.BytesIO(json.dumps({'choices':[{'message':{'images':[{'type':'image_url','image_url':{'url':url or 'data:image/png;base64,'+image()}}]}}]}).encode())
    monkeypatch.setattr(image_ai.urllib.request,'urlopen',request);return calls

def body(**changes):return {'task':'avatar','outfit_number':1,'base64':image(),'confirmed':True,'own_photo':True,'model':'approved-image','units':7,**changes}

def test_preview_and_cache(setup,monkeypatch):
    c,tid=setup;calls=mock(monkeypatch);url='/api/image-preview/'+tid
    r=c.post(url,json=body());assert r.status_code==200,r.text;v=r.json();assert not v['cached'];assert v['reserved_units']==7
    with Image.open(io.BytesIO(base64.b64decode(v['image_base64']))) as im:assert im.info['Description']==image_ai.LABEL;assert im.height>16
    assert c.post(url,json=body()).json()['cached'];assert len(calls)==1;assert calls[0]['image_config']['num_images']==1;assert calls[0]['modalities']==['image'];assert ai.usage()['reserved_units']==7
    assert 'image_base64' in c.get('/api/privacy/copy').text
@pytest.mark.parametrize('changes',[{'own_photo':False},{'confirmed':False},{'units':6},{'model':'auto'},{'outfit_number':2},{'base64':'bad'}])
def test_invalid(setup,monkeypatch,changes):
    c,tid=setup;calls=mock(monkeypatch);assert c.post('/api/image-preview/'+tid,json=body(**changes)).status_code==409;assert not calls
@pytest.mark.parametrize('key',['IMAGE_AI_ENABLED','MEDIA_AI_ENABLED','AI_ENABLED'])
def test_disabled(setup,monkeypatch,key):
    c,tid=setup;monkeypatch.setenv(key,'0');calls=mock(monkeypatch);assert c.post('/api/image-preview/'+tid,json=body()).status_code==409;assert not calls

def test_gallery(setup,monkeypatch):
    c,tid=setup;calls=mock(monkeypatch);assert c.post('/api/image-preview/'+tid,json=body(task='gallery',units=9)).status_code==200;assert 'Paris' in calls[0]['messages'][0]['content'][0]['text']
def test_reject_remote_host(setup,monkeypatch):
    c,tid=setup;mock(monkeypatch,'https://evil.invalid/image.png');assert c.post('/api/image-preview/'+tid,json=body()).status_code==409;assert ai.usage()['reserved_units']==7

def test_delete_mid_call(setup,monkeypatch):
    c,tid=setup
    def hook():
        with storage.db() as conn:conn.execute('BEGIN IMMEDIATE');storage.reset(conn)
    mock(monkeypatch,hook=hook);assert c.post('/api/image-preview/'+tid,json=body()).status_code==409
    with storage.db() as conn:assert conn.execute('SELECT COUNT(*) FROM ai_cache').fetchone()[0]==0

def test_delete_trip_clears_preview(setup,monkeypatch):
    c,tid=setup;mock(monkeypatch);assert c.post('/api/image-preview/'+tid,json=body()).status_code==200;assert c.post('/api/trips/'+tid+'/delete',json={'ids':[]}).status_code==200;assert 'image_base64' not in c.get('/api/privacy/copy').text
