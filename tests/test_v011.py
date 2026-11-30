from test_v04 import env
from test_v05 import setup,mock,body
from app import assist
from test_v02 import it

def test_questions():
    assert len(assist.questions({})['questions'])==5

def test_questions_complete():
    assert len(assist.questions({'destination':'Paris','start':'2027-01-01','end':'2027-01-02','occasions':[{}]})['questions'])==2

def test_shopping_budget():
    rows=[it('s','shoes'),it('b','bottom')];p=[{'index':1,'price_cents':1000,'item':it('t')},{'index':2,'price_cents':2000,'item':it('t2')}];r=assist.compare(rows,p,1000);assert r['rankings'][0]['products']==[1] and r['rankings'][0]['new_looks']==1

def test_gallery_saved(setup,monkeypatch):
    c,tid=setup;calls=mock(monkeypatch);assert c.post('/api/image-preview/'+tid,json=body()).status_code==200
    r=c.get('/api/gallery/'+tid).json();assert len(r['images'])==1
    assert c.get('/api/gallery/'+tid+'/'+r['images'][0]['key']).headers['content-type']=='image/png';assert len(calls)==1

def test_missing_gallery_image(setup):
    c,tid=setup;assert c.get('/api/gallery/'+tid+'/absent').status_code==404

def test_gallery_deleted(setup,monkeypatch):
    c,tid=setup;mock(monkeypatch);c.post('/api/image-preview/'+tid,json=body());c.post('/api/privacy/clear-ai-cache',json={'ids':[]});assert not c.get('/api/gallery/'+tid).json()['images']
